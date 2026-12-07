"""Pure official feature computations extracted from notebooks 18, 22 and 25.

Inputs are normalized, eligible event/measurement tables, not source downloads.
All outputs preserve grid row order and index; input frames are never modified.
"""

import numpy as np
import pandas as pd

from .configuration import ContractError
from .data import require_columns, validate_dates, validate_ids

HISTORY_WINDOWS = (7, 30, 90, 365)
TRAFFIC_COLUMNS = ["aadt", "truck_percentage", "pedestrian_volume", "bicycle_volume"]
WEATHER_COLUMNS = ["temperature_lag_2d", "precipitation_lag_2d", "snowfall_lag_2d"]


def historical_features(grid: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Count event rows in [prediction-window, prediction), excluding today's events."""
    require_columns(grid, ["intersection_id", "prediction_date"])
    require_columns(events, ["intersection_id", "event_date"])
    validate_ids(grid["intersection_id"])
    validate_ids(events["intersection_id"])
    validate_dates(grid["prediction_date"], "prediction_date")
    validate_dates(events["event_date"], "event_date")
    history = {key: np.sort(group["event_date"].to_numpy(dtype="datetime64[D]")) for key, group in events.groupby("intersection_id")}
    values = np.zeros((len(grid), len(HISTORY_WINDOWS) + 1), dtype=np.int32)
    for key, indices in grid.groupby("intersection_id").indices.items():
        dates = grid.iloc[indices]["prediction_date"].to_numpy(dtype="datetime64[D]")
        past = history.get(key, np.array([], dtype="datetime64[D]"))
        right = np.searchsorted(past, dates, side="left")
        values[indices, 0] = right
        for column, window in enumerate(HISTORY_WINDOWS, 1):
            left = np.searchsorted(past, dates - np.timedelta64(window, "D"), side="left")
            values[indices, column] = right - left
    return pd.DataFrame(values, index=grid.index, columns=["historical_collision_count", *[f"collisions_{days}d" for days in HISTORY_WINDOWS]])


def calendar_features(grid: pd.DataFrame) -> pd.DataFrame:
    """Known calendar features describe the next-day target, not issue date."""
    require_columns(grid, ["target_date"])
    validate_dates(grid["target_date"], "target_date")
    weekday = grid["target_date"].dt.dayofweek
    return pd.DataFrame({"day_of_week": weekday, "month": grid["target_date"].dt.month, "is_weekend": weekday.isin([5, 6]).astype("int8")}, index=grid.index)


def nonlinear_features(table: pd.DataFrame) -> pd.DataFrame:
    """The two selected notebook 22 log1p transforms, with NaN preserved."""
    columns = ["aadt", "historical_collision_count"]
    require_columns(table, columns)
    values = table[columns].to_numpy(dtype=float, na_value=np.nan)
    if np.isinf(values).any() or np.any(values < 0):
        raise ContractError("log1p inputs must be nonnegative or missing")
    return pd.DataFrame(np.log1p(values), index=table.index, columns=["log_aadt", "log_historical_collision_count"])


def restore_traffic_snapshot(development: pd.DataFrame, *, frozen_before: pd.Timestamp) -> pd.DataFrame:
    """Recover the historical measurement snapshot exactly as notebook 25 does."""
    require_columns(development, ["intersection_id", "prediction_date", "traffic_measurement_age", *TRAFFIC_COLUMNS])
    snapshot = development[["intersection_id", "prediction_date", "traffic_measurement_age", *TRAFFIC_COLUMNS]].copy()
    snapshot["measurement_date"] = snapshot["prediction_date"] - pd.to_timedelta(snapshot["traffic_measurement_age"], unit="D")
    snapshot = snapshot[["intersection_id", "measurement_date", *TRAFFIC_COLUMNS]].drop_duplicates().reset_index(drop=True)
    _validate_traffic_snapshot(snapshot, frozen_before)
    return snapshot


def _validate_traffic_snapshot(snapshot: pd.DataFrame, frozen_before: pd.Timestamp) -> None:
    require_columns(snapshot, ["intersection_id", "measurement_date", *TRAFFIC_COLUMNS])
    validate_ids(snapshot["intersection_id"])
    validate_dates(snapshot["measurement_date"], "measurement_date")
    if snapshot["intersection_id"].duplicated().any() or not snapshot["measurement_date"].lt(pd.Timestamp(frozen_before)).all():
        raise ContractError("Traffic snapshot must have one pre-training measurement per intersection")


def traffic_features(grid: pd.DataFrame, snapshot: pd.DataFrame, *, frozen_before: pd.Timestamp) -> pd.DataFrame:
    """Attach fixed historical measurements and calculate age in calendar days."""
    _validate_traffic_snapshot(snapshot, frozen_before)
    require_columns(grid, ["intersection_id", "prediction_date"])
    validate_ids(grid["intersection_id"])
    validate_dates(grid["prediction_date"], "prediction_date")
    result = grid[["intersection_id", "prediction_date"]].merge(snapshot, on="intersection_id", how="left", sort=False, validate="many_to_one")
    if result["measurement_date"].isna().any():
        raise ContractError("Traffic snapshot missing a grid intersection")
    result["traffic_measurement_age"] = (result["prediction_date"] - result["measurement_date"]).dt.days
    if not result["traffic_measurement_age"].gt(0).all():
        raise ContractError("Traffic measurement must precede prediction date")
    return pd.DataFrame(result[[*TRAFFIC_COLUMNS, "traffic_measurement_age"]].to_numpy(), index=grid.index, columns=[*TRAFFIC_COLUMNS, "traffic_measurement_age"])


def weather_features(grid: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame:
    """Join observations at prediction_date minus two days, per notebook 25.

    weather contains weather_date and the three normalized WEATHER_COLUMNS.
    weather_missing is computed before joining. An entirely absent station day
    therefore yields NaN indicators too, matching the research's left join.
    """
    require_columns(weather, ["weather_date", *WEATHER_COLUMNS])
    require_columns(grid, ["prediction_date"])
    validate_dates(weather["weather_date"], "weather_date")
    validate_dates(grid["prediction_date"], "prediction_date")
    if weather["weather_date"].duplicated().any():
        raise ContractError("Weather dates must be unique")
    snapshot = weather[["weather_date", *WEATHER_COLUMNS]].copy()
    for column in WEATHER_COLUMNS:
        snapshot[column] = pd.to_numeric(snapshot[column], errors="raise").astype("float64")
    if np.isinf(snapshot[WEATHER_COLUMNS].to_numpy()).any():
        raise ContractError("Infinite weather measurement")
    snapshot["is_freezing"] = np.where(snapshot[WEATHER_COLUMNS[0]].isna(), np.nan, snapshot[WEATHER_COLUMNS[0]].le(0).astype(int))
    snapshot["weather_missing"] = snapshot[WEATHER_COLUMNS].isna().any(axis=1).astype("int8")
    snapshot["prediction_date"] = snapshot["weather_date"] + pd.Timedelta(days=2)
    result = grid[["prediction_date"]].merge(snapshot, on="prediction_date", how="left", sort=False, validate="many_to_one")
    columns = [*WEATHER_COLUMNS, "is_freezing", "weather_missing"]
    return pd.DataFrame(result[columns].to_numpy(), columns=columns, index=grid.index)
