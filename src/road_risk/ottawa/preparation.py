"""Reconstruct the five Ottawa snapshots from verified raw inputs, without notebooks.

All output is isolated under .runtime/preparation/. Original snapshots are never
destinations. Calendar/history/traffic/weather/nonlinear computations reuse APP-02.
"""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from .bootstrap_storage import atomic_bytes, atomic_json, csv_bytes, inspect_snapshot, read_generated, runtime_path, schema_columns
from .configuration import ContractError, ResearchContext, sha256
from .data import KEYS, validate_dataset, validate_ids
from .features import calendar_features, historical_features, nonlinear_features, traffic_features, weather_features

GENERATION_VERSION = 1


def normalize_ids(values: pd.Series) -> pd.Series:
    """The research rule: trim, accept 1–7 decimal digits, zero-fill to seven."""
    text = values.astype("string").str.strip()
    return text.where(text.str.fullmatch(r"[0-9]{1,7}", na=False)).str.zfill(7)


def road_keys(values: pd.Series, separator: str) -> pd.Series:
    """Notebook 18 exact street-pair matching, excluding ambiguous descriptions."""
    names = values.astype("string").str.strip().str.upper().str.replace(r"\s+", " ", regex=True)
    valid = names.str.count(separator).eq(1) & ~names.str.contains(r"[/]|\b\d+\s+[NSEW]\s+OF\b", na=False)
    streets = names.where(valid).str.split(separator, n=1, expand=True, regex=False)
    if streets.shape[1] < 2:
        return pd.Series(pd.NA, index=values.index, dtype="string")
    first, second = streets[0].str.strip(), streets[1].str.strip()
    valid = valid & first.ne("") & second.ne("") & first.ne(second)
    ordered = first.le(second)
    return (first.where(ordered, second)+" | "+second.where(ordered, first)).where(valid)


def reconstruct_cohort(registry: pd.DataFrame, traffic_tables: list[pd.DataFrame], *, cutoff: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Match traffic before cutoff, average same-day measurements, choose latest.

    No collision records participate in cohort selection. Ambiguous registry
    street pairs are excluded exactly as notebook 18, never resolved fuzzily.
    """
    intersections = registry.copy()
    intersections["intersection_id"] = normalize_ids(intersections["GEO_ID"])
    validate_ids(intersections["intersection_id"])
    if intersections["intersection_id"].duplicated().any():
        raise ContractError("Registry IDs are not unique")
    intersections["canonical_key"] = road_keys(intersections["LOCATION_DESCRIPTION"], ",")
    unique = intersections.loc[intersections["canonical_key"].notna() & ~intersections["canonical_key"].duplicated(keep=False), ["canonical_key", "intersection_id"]]
    traffic = pd.concat(traffic_tables, ignore_index=True)
    traffic["canonical_key"] = road_keys(traffic["Intersecti"], "@")
    matched = traffic.merge(unique, on="canonical_key", how="inner", validate="many_to_one")
    matched["measurement_date"] = pd.to_datetime(matched["Data_Colle"], format="mixed", dayfirst=True, errors="coerce")
    if matched["measurement_date"].isna().any():
        raise ContractError("Invalid historical traffic measurement dates")
    historical = matched.loc[matched["measurement_date"].lt(cutoff)].copy()
    cohort = historical[["intersection_id"]].drop_duplicates().sort_values("intersection_id").reset_index(drop=True)
    truck = historical["F__Trucks"].combine_first(historical["F__Truck"]).str.strip().str.removesuffix("%").str.strip()
    values = historical[["intersection_id", "measurement_date"]].copy()
    values["aadt"] = historical["All_Motori"]
    values["truck_percentage"] = truck
    values["pedestrian_volume"] = historical["Pedestrian"]
    values["bicycle_volume"] = historical["Bicycles_N"].combine_first(historical["Cyclist_No"])
    columns = ["aadt", "truck_percentage", "pedestrian_volume", "bicycle_volume"]
    for column in columns:
        values[column] = pd.to_numeric(values[column], errors="raise").astype("float64")
    snapshot = values.groupby(["intersection_id", "measurement_date"], as_index=False)[columns].mean().sort_values(["intersection_id", "measurement_date"]).drop_duplicates("intersection_id", keep="last").reset_index(drop=True)
    return cohort, snapshot


def eligible_events(raw_tables: dict[int, pd.DataFrame], cohort: tuple[str, ...]) -> pd.DataFrame:
    """Reported eligible collisions, annual IDs and exact next-day target semantics."""
    frames = []
    rename = {"Anom_ID": "collision_id", "Geo_ID": "geo_id", "Accident_Date": "event_date", "Accident_Location": "location_type"}
    for year, table in raw_tables.items():
        frame = table[list(rename)].rename(columns=rename).assign(source_year=year)
        frame["event_date"] = pd.to_datetime(frame["event_date"], format="mixed", yearfirst=True, errors="coerce").dt.normalize()
        if frame["event_date"].isna().any() or not frame["event_date"].dt.year.eq(year).all():
            raise ContractError(f"Invalid collision dates/year: {year}")
        frame["intersection_id"] = normalize_ids(frame["geo_id"])
        frames.append(frame.loc[frame["location_type"].isin(["02 - Intersection related", "03 - At intersection"]) & frame["intersection_id"].isin(cohort)])
    result = pd.concat(frames, ignore_index=True).sort_values(["intersection_id", "event_date"]).reset_index(drop=True)
    if result["collision_id"].isna().any() or result.duplicated(["source_year", "collision_id"]).any():
        raise ContractError("Missing/duplicate eligible annual collision IDs")
    return result


def weather_inputs(tables: list[pd.DataFrame]) -> pd.DataFrame:
    weather = pd.concat(tables, ignore_index=True)
    if not weather["Climate ID"].eq("6106001").all():
        raise ContractError("Weather station mismatch: expected OTTAWA INTL A / Climate ID 6106001")
    weather["weather_date"] = pd.to_datetime(weather["Date/Time"], format="%Y-%m-%d", errors="raise")
    if weather["weather_date"].duplicated().any():
        raise ContractError("Duplicate station dates")
    return weather.rename(columns={"Mean Temp (°C)": "temperature_lag_2d", "Total Precip (mm)": "precipitation_lag_2d", "Total Snow (cm)": "snowfall_lag_2d"})


def observation_grid(cohort: tuple[str, ...], start: str, end: str) -> pd.DataFrame:
    """Inclusive prediction-date boundaries, preserving the original boundary gap."""
    grid = pd.MultiIndex.from_product([cohort, pd.date_range(start, end)], names=KEYS[:2]).to_frame(index=False)
    grid["intersection_id"] = grid["intersection_id"].astype("string")
    grid["target_date"] = grid["prediction_date"] + pd.Timedelta(days=1)
    return grid


def attach_targets(grid: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    positives = events[["intersection_id", "event_date"]].drop_duplicates().rename(columns={"event_date": "target_date"}).assign(target=1)
    result = grid.merge(positives, on=["intersection_id", "target_date"], how="left", sort=False, validate="one_to_one")
    result["target"] = result["target"].fillna(0).astype("int8")
    return result


def build_feature_table(grid: pd.DataFrame, events: pd.DataFrame, traffic: pd.DataFrame, weather: pd.DataFrame, *, cutoff: pd.Timestamp, development: bool) -> pd.DataFrame:
    result = attach_targets(grid, events)
    for computed in [calendar_features(result), historical_features(result, events), traffic_features(result, traffic, frozen_before=cutoff), weather_features(result, weather)]:
        for name in computed:
            result[name] = computed[name].to_numpy()
    if development:
        result["traffic_measurement_age"] = result["traffic_measurement_age"].astype("int64")
        result["weather_missing"] = result["weather_missing"].astype("int8")
        result["traffic_missing"] = result["aadt"].isna().astype("int8")
    else:
        logs = nonlinear_features(result)
        for name in logs:
            result[name] = logs[name].to_numpy()
    order = ["prediction_date", "intersection_id"] if development else ["intersection_id", "prediction_date"]
    return result.sort_values(order).reset_index(drop=True)


def extended_development(base: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """The eight existing notebook 22 features, including unused official inputs."""
    result = base.copy()
    result["days_since_last_collision"] = np.nan
    for name in ["collisions_14d", "collisions_180d", "collisions_same_weekday_90d"]:
        result[name] = 0
    history = {key: np.sort(frame["event_date"].to_numpy(dtype="datetime64[D]")) for key, frame in events.groupby("intersection_id")}
    for key, indices in result.groupby("intersection_id").indices.items():
        dates = result.iloc[indices]["prediction_date"].to_numpy(dtype="datetime64[D]")
        past = history.get(key, np.array([], dtype="datetime64[D]"))
        right = np.searchsorted(past, dates, side="left")
        recency = np.full(len(indices), np.nan)
        mask = right > 0
        recency[mask] = (dates[mask]-past[right[mask]-1]).astype("timedelta64[D]").astype(float)
        result.loc[result.index[indices], "days_since_last_collision"] = recency
        for window in (14, 180):
            result.loc[result.index[indices], f"collisions_{window}d"] = right-np.searchsorted(past, dates-np.timedelta64(window, "D"), side="left")
        weekdays = pd.DatetimeIndex(past).dayofweek.to_numpy()
        target_weekdays = result.iloc[indices]["target_date"].dt.dayofweek.to_numpy()
        same = np.zeros(len(indices), dtype=int)
        for weekday in range(7):
            mask = target_weekdays == weekday
            filtered = past[weekdays == weekday]
            same[mask] = np.searchsorted(filtered, dates[mask], side="left")-np.searchsorted(filtered, dates[mask]-np.timedelta64(90, "D"), side="left")
        result.loc[result.index[indices], "collisions_same_weekday_90d"] = same
    result["collision_rate_trend"] = result["collisions_30d"]/30 - (result["collisions_365d"]-result["collisions_30d"])/335
    result["truck_volume"] = result["aadt"]*result["truck_percentage"]/100
    for name, values in nonlinear_features(result).items():
        result[name] = values
    return result


def build_datasets(context: ResearchContext, *, progress: Callable[[str], None] | None = None) -> dict:
    """Rebuild only from registered raw bytes; cache repeat runs by input identity."""
    emit = progress or (lambda message: None)
    sources = context.manifest["raw_data"]
    signature = hashlib.sha256(json.dumps({r["source_id"]: r["sha256"] for r in sources}, sort_keys=True).encode()).hexdigest()
    from . import features as feature_module
    from . import bootstrap_storage as storage_module
    recipe = hashlib.sha256((sha256(Path(__file__))+sha256(Path(feature_module.__file__))+sha256(Path(storage_module.__file__))).encode()).hexdigest()
    folder = runtime_path(context, "preparation/generated/ottawa")
    manifest_path = folder / "generated_manifest.json"
    for record in sources:
        status = inspect_snapshot(context, record)
        if status["status"] != "READY":
            raise ContractError(f"Raw input not ready: {record['source_id']} ({status['status']})")
    if manifest_path.is_file():
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected_names = {Path(r["local_path"]).name for r in context.manifest["processed_data"]}
        names = [r.get("filename") for r in existing.get("datasets", [])]
        if len(names) != len(expected_names) or set(names) != expected_names:
            raise ContractError("Existing generated manifest contains unexpected dataset names")
        if existing.get("generation_version") == GENERATION_VERSION and existing.get("recipe_sha256") == recipe and existing.get("raw_signature") == signature and all((folder/r["filename"]).is_file() and sha256(folder/r["filename"]) == r["sha256"] for r in existing.get("datasets", [])):
            emit("Reuse verified generated datasets (raw inputs unchanged)")
            return {**existing, "reused": True}
    raw = {r["source_id"]: pd.read_csv(context.path(r["local_path"]), dtype="string") for r in sources}
    cutoff = pd.Timestamp(year=context.config["training_year"], month=1, day=1)
    emit("Reconstruct historical cohort and traffic snapshot")
    cohort_table, traffic = reconstruct_cohort(raw["OTT-INTERSECTIONS"], [raw[f"OTT-TRAFFIC-{y}"] for y in (2015, 2016)], cutoff=cutoff)
    cohort = tuple(cohort_table["intersection_id"])
    if len(cohort) != context.cohort_size:
        raise ContractError(f"Reconstructed cohort has {len(cohort)} IDs; expected {context.cohort_size}")
    collisions = {int(r["coverage"]): raw[r["source_id"]] for r in context.manifest["sources"] if r["source_group"] == "Collision events"}
    events = eligible_events(collisions, cohort)
    weather = weather_inputs([raw[r["source_id"]] for r in sources if r["source_group"] == "Daily weather"])
    missing_days = pd.date_range(f'{context.config["training_year"]-1}-12-30', f'{context.config["stress_test_year"]}-12-28').difference(weather["weather_date"])
    if len(missing_days):
        raise ContractError("Required historical weather dates are absent; cannot silently change missing-day policy")
    folder.mkdir(parents=True, exist_ok=True)
    records = context.manifest["processed_data"]
    outputs = []
    def save(table, record):
        expected = schema_columns(context, record["local_path"])
        table = table[expected]
        if len(table) != record["rows"]:
            raise ContractError(f"Generated row count mismatch: {record['local_path']}")
        if "target" in table:
            validate_dataset(table, [f for f in context.features if f in table], cohort=cohort, require_target=True, complete_days=True)
        filename = Path(record["local_path"]).name
        path = folder / filename
        atomic_bytes(path, csv_bytes(table))
        outputs.append(dict(filename=filename, reference_path=record["local_path"], rows=len(table), columns=len(table.columns), sha256=sha256(path), expected_sha256=record["sha256"], byte_identity=sha256(path)==record["sha256"]))
        return read_generated(path) if "prediction_date" in table else table
    save(cohort_table, records[0])
    start = f'{context.config["training_year"]}-01-01'
    end = f'{context.config["development_validation_year"]}-12-30'
    emit("Build original development dataset")
    development = build_feature_table(observation_grid(cohort, start, end), events, traffic, weather, cutoff=cutoff, development=True)
    development = save(development, records[1])
    emit("Build all existing extended development features")
    extended = save(extended_development(development, events), records[2])
    # Notebook 25 restores traffic from the CSV-round-tripped development table.
    from .features import restore_traffic_snapshot
    traffic = restore_traffic_snapshot(extended, frozen_before=cutoff)
    for record, year in zip(records[3:], [context.config["independent_test_year"], context.config["stress_test_year"]]):
        emit(f"Build independent/stress dataset: {year}")
        grid = observation_grid(cohort, f"{year}-01-01", f"{year}-12-30")
        table = build_feature_table(grid, events, traffic, weather, cutoff=cutoff, development=False)
        save(table, record)
    result = dict(generation_version=GENERATION_VERSION, created_at=datetime.now(timezone.utc).isoformat(), recipe_sha256=recipe, raw_signature=signature, raw_inputs=[dict(source_id=r["source_id"], sha256=r["sha256"]) for r in sources], cohort_size=len(cohort), datasets=outputs, reused=False, status="GENERATED_UNVERIFIED", note="Construction succeeded; compare semantics and predictions before claiming equivalence")
    atomic_json(manifest_path, result)
    return result
