"""Prepared dataset loading and validation; no downloads or dataset writes."""

from collections.abc import Collection, Sequence
from numbers import Integral

import numpy as np
import pandas as pd
from pandas.api.types import is_datetime64_any_dtype, is_numeric_dtype

from .configuration import ContractError, ResearchContext, verify_hash

KEYS = ["intersection_id", "prediction_date", "target_date"]
PREDICTIONS = ["raw_logit", "raw_probability", "calibrated_probability"]


def require_columns(table: pd.DataFrame, columns: Sequence[str]) -> None:
    missing = set(columns) - set(table.columns)
    if missing or table.columns.duplicated().any():
        raise ContractError(f"Missing columns {sorted(missing)} or duplicate column names")


def validate_ids(ids: pd.Series) -> None:
    if ids.isna().any() or not ids.map(lambda value: isinstance(value, str)).all() or not ids.str.fullmatch(r"[0-9]{7}", na=False).all():
        raise ContractError("intersection_id must contain seven-digit strings with leading zeros")


def validate_dates(dates: pd.Series, name: str) -> None:
    if not is_datetime64_any_dtype(dates.dtype) or dates.isna().any():
        raise ContractError(f"{name} must contain valid parsed calendar dates")
    if dates.dt.tz is not None or not dates.eq(dates.dt.normalize()).all():
        raise ContractError(f"{name} must contain timezone-free midnight dates")


def validate_dataset(
    table: pd.DataFrame, features: Sequence[str] = (), *,
    cohort: Collection[str] | None = None, require_target: bool = False,
    require_metadata: bool = True, complete_days: bool = False,
) -> None:
    """Validate without mutation. NaN features are allowed; infinity is not.

    Bare feature tables are accepted with require_metadata=False. If any metadata
    column is supplied, all three key/date columns must be supplied together.
    """
    if table.empty:
        raise ContractError("Dataset is empty")
    require_columns(table, features)
    for feature in features:
        if not is_numeric_dtype(table[feature].dtype):
            raise ContractError(f"Feature {feature} must be numerical (NaN is allowed)")
        if np.isinf(table[feature].to_numpy(dtype=float, na_value=np.nan)).any():
            raise ContractError(f"Infinite feature values: {feature}")
        present = table[feature].dropna()
        bounds = {"day_of_week": (0, 6), "month": (1, 12), "is_weekend": (0, 1), "is_freezing": (0, 1), "weather_missing": (0, 1), "truck_percentage": (0, 100)}
        if feature in bounds and not present.between(*bounds[feature]).all():
            raise ContractError(f"Feature outside its valid range: {feature}")
        discrete = feature.startswith("collisions_") or feature in {"historical_collision_count", "day_of_week", "month", "is_weekend", "is_freezing", "weather_missing", "traffic_measurement_age"}
        nonnegative = discrete or feature in {"aadt", "truck_percentage", "pedestrian_volume", "bicycle_volume", "precipitation_lag_2d", "snowfall_lag_2d", "log_aadt", "log_historical_collision_count"}
        if (nonnegative and present.lt(0).any()) or (discrete and not present.mod(1).eq(0).all()):
            raise ContractError(f"Invalid count/calendar/measurement feature: {feature}")
    if require_target:
        require_columns(table, ["target"])
    if "target" in table and (not is_numeric_dtype(table["target"].dtype) or not table["target"].isin([0, 1]).all()):
        raise ContractError("target must be binary 0/1 without missing values")
    if require_metadata or any(key in table for key in KEYS):
        require_columns(table, KEYS)
        validate_ids(table["intersection_id"])
        for name in KEYS[1:]:
            validate_dates(table[name], name)
        if not (table["target_date"] - table["prediction_date"]).eq(pd.Timedelta(days=1)).all():
            raise ContractError("target_date must be prediction_date plus one calendar day")
        if table.duplicated(KEYS[:2]).any():
            raise ContractError("Duplicate intersection-day observations")
        if cohort is not None and not table["intersection_id"].isin(cohort).all():
            raise ContractError("Intersection outside the fixed historical cohort")
        if complete_days:
            if cohort is None:
                raise ContractError("Complete-day validation requires explicit cohort IDs")
            sizes = table.groupby("prediction_date").size()
            if not sizes.eq(len(cohort)).all():
                raise ContractError(f"Incomplete daily batch; expected {len(cohort)} unique intersections")


def _read_table(path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(f"Required local snapshot missing: {path.name}")
    table = pd.read_csv(path, dtype={"intersection_id": "string"})
    for name in KEYS[1:]:
        if name in table:
            try:
                table[name] = pd.to_datetime(table[name], format="%Y-%m-%d", errors="raise")
            except (ValueError, TypeError) as exc:
                raise ContractError(f"Invalid {name} in {path.name}") from exc
    return table


def load_cohort(context: ResearchContext, *, directory=None) -> tuple[str, ...]:
    record = next(r for r in context.manifest["processed_data"] if r["dataset_role"] == "Fixed historical cohort")
    from pathlib import Path
    path = context.path(record["local_path"]) if directory is None else Path(directory) / Path(record["local_path"]).name
    verify_hash(path, record["sha256"])
    table = _read_table(path)
    require_columns(table, ["intersection_id"])
    validate_ids(table["intersection_id"])
    if len(table) != context.cohort_size or table["intersection_id"].duplicated().any():
        raise ContractError("Historical cohort size/uniqueness mismatch")
    return tuple(table["intersection_id"])


def load_dataset(context: ResearchContext, name: str, *, directory=None, cohort_directory=...) -> pd.DataFrame:
    """Load cohort/development/extended/test/stress by role alias or exact filename.

    Always checks the registered snapshot hash, schema, size and daily membership.
    """
    aliases = {
        "development": "Original development dataset", "extended": "Extended development dataset",
        "test": "Independent test dataset", "stress": "Temporal stress dataset",
    }
    records = [r for r in context.manifest["processed_data"] if r["dataset_role"] == aliases.get(name) or context.path(r["local_path"]).name == name]
    if len(records) != 1 or records[0]["dataset_role"] == "Fixed historical cohort":
        raise ContractError(f"Unknown prepared dataset: {name}; use load_cohort for cohort IDs")
    record = records[0]
    from pathlib import Path
    path = context.path(record["local_path"]) if directory is None else Path(directory) / Path(record["local_path"]).name
    verify_hash(path, record["sha256"])
    table = _read_table(path)
    schema = pd.read_csv(context.root / "reports/ottawa/provenance/dataset_schema_registry.csv")
    expected_columns = schema.loc[schema["local_path"].eq(record["local_path"]), "column_name"].tolist()
    if table.columns.tolist() != expected_columns or len(table) != record["rows"]:
        raise ContractError(f"Snapshot schema/row count mismatch: {path.name}")
    features = [f for f in context.features if f in expected_columns]
    validate_dataset(table, features, cohort=load_cohort(context, directory=directory if cohort_directory is ... else cohort_directory), require_target=True, complete_days=True)
    if "positive_observations" in record and int(table["target"].sum()) != int(record["positive_observations"]):
        raise ContractError("Snapshot positive observation count mismatch")
    return table


def load_reference(context: ResearchContext, year: int, *, cohort_directory=None) -> pd.DataFrame:
    """Read registered canonical predictions, preserving observation identity."""
    report = pd.read_csv(context.root / "reports/ottawa/final/model_artifact_verification.csv")
    matches = report.loc[report["year"].eq(year)]
    if len(matches) != 1:
        raise ContractError(f"No registered reference period: {year}")
    expected = matches.iloc[0]
    integrity = pd.read_csv(context.root / "reports/ottawa/provenance/integrity_verification.csv")
    rows = integrity.loc[integrity["component"].eq(f"Reference predictions {year}")]
    if len(rows) != 1 or rows.iloc[0]["expected_sha256"] != expected["reference_predictions_sha256"]:
        raise ContractError("Reference registries disagree")
    path = context.path(rows.iloc[0]["local_path"])
    verify_hash(path, expected["reference_predictions_sha256"])
    table = _read_table(path)
    validate_dataset(table, PREDICTIONS, cohort=load_cohort(context, directory=cohort_directory), require_target=True, complete_days=True)
    if len(table) != expected["observations"] or not table["prediction_date"].dt.year.eq(year).all():
        raise ContractError("Reference period/size mismatch")
    for column in PREDICTIONS[1:]:
        if not table[column].between(0, 1).all():
            raise ContractError(f"Invalid reference probability: {column}")
    return table


def daily_batch(table: pd.DataFrame, date: str | pd.Timestamp, *, cohort: Collection[str], date_kind: str = "prediction") -> pd.DataFrame:
    """Select an explicit prediction day or target day and require the full cohort."""
    if date_kind not in {"prediction", "target"}:
        raise ContractError("date_kind must be 'prediction' or 'target'")
    try:
        value = pd.Timestamp(date)
    except (ValueError, TypeError) as exc:
        raise ContractError("Invalid historical date") from exc
    validate_dates(pd.Series([value]), "requested date")
    require_columns(table, KEYS)
    result = table.loc[table[f"{date_kind}_date"].eq(value)].copy()
    validate_dataset(result, cohort=cohort, complete_days=True)
    return result


def available_dates(table: pd.DataFrame, *, date_kind: str = "prediction") -> pd.DatetimeIndex:
    """Return sorted dates actually present; never infer a continuous date range."""
    if date_kind not in {"prediction", "target"}:
        raise ContractError("date_kind must be 'prediction' or 'target'")
    validate_dataset(table)
    return pd.DatetimeIndex(table[f"{date_kind}_date"].unique()).sort_values()


def validate_k(k: int, size: int) -> None:
    if isinstance(k, bool) or not isinstance(k, Integral) or not 1 <= k <= size:
        raise ContractError(f"K must be an integer in [1, {size}]")
