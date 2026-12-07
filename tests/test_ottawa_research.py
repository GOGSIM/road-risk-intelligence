"""Real local-data integration checks. No detailed source rows are exported."""

import json

import numpy as np
import pandas as pd
import pytest

from road_risk.ottawa import daily_batch, load_cohort, load_dataset, predict, predict_day
from road_risk.ottawa.configuration import verify_hash
from road_risk.ottawa.features import calendar_features, historical_features, nonlinear_features, restore_traffic_snapshot, traffic_features, weather_features
from road_risk.ottawa.modeling import build_pipeline, split_development, temporal_cross_validate, train_custom
from road_risk.ottawa.ranking import rank_daily, select_top_k
from road_risk.ottawa.verification import verify_research

pytestmark = [pytest.mark.integration, pytest.mark.slow]


def _save_aggregate(context, name, record):
    path = context.root / ".runtime/verification" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def test_full_reference_equivalence_and_official_retraining(local_context):
    result = verify_research(local_context, progress=lambda message: print(message, flush=True))
    assert result["unique_reference_observations"] == 727938
    assert result["retrained_reference_observations"] == 727938
    _save_aggregate(local_context, "app02_research.json", result)


def test_saved_daily_ranking_example_and_all_dataset_loaders(local_context, official):
    context = local_context
    development = load_dataset(context, "development")
    extended = load_dataset(context, "extended")
    test = load_dataset(context, "test")
    stress = load_dataset(context, "stress")
    assert len(development) == len(extended) == 485514
    assert len(test) == 242424 and len(stress) == 243090
    cohort = load_cohort(context)
    assert len(cohort) == len(set(cohort)) == 666
    path = context.root / "reports/ottawa/final/model_daily_ranking_example.csv"
    if not path.is_file():
        pytest.skip("Missing local model_daily_ranking_example.csv")
    # Round-trip parsing preserves the exact saved percentile floats. The default
    # CSV parser moves some values by 1 ULP; ranks/IDs remain exact either way.
    example = pd.read_csv(path, dtype={"intersection_id": "string"}, parse_dates=["prediction_date", "target_date"], float_precision="round_trip")
    day = daily_batch(test, example["prediction_date"].iloc[0], cohort=cohort)
    predicted = predict(official, day.drop(columns="target"))
    pd.testing.assert_frame_equal(predicted, predict_day(official, test.drop(columns="target"), example["target_date"].iloc[0], date_kind="target"))
    from road_risk.ottawa.configuration import ContractError
    with pytest.raises(ContractError, match="Incomplete"):
        predict_day(official, day.iloc[:-1], example["prediction_date"].iloc[0])
    ranked = select_top_k(rank_daily(predicted, cohort=cohort), 20).reset_index(drop=True)
    for column in ["intersection_id", "daily_rank", "risk_percentile"]:
        np.testing.assert_array_equal(ranked[column], example[column])
    np.testing.assert_array_equal(ranked["selected_top_k"], example["selected_top_20"])


def test_real_feature_equivalence_including_future_records(local_context):
    context = local_context
    cohort = load_cohort(context)
    development = load_dataset(context, "extended")
    collision_tables, weather_tables = [], []
    for row in context.manifest["raw_data"]:
        path = context.path(row["local_path"])
        if row["source_group"] not in {"Collision events", "Daily weather"}:
            continue
        verify_hash(path, row["sha256"])
        if row["source_group"] == "Collision events":
            frame = pd.read_csv(path, dtype="string", usecols=["Anom_ID", "Geo_ID", "Accident_Date", "Accident_Location"])
            frame = frame.rename(columns={"Anom_ID": "collision_id", "Geo_ID": "geo_id", "Accident_Date": "event_date", "Accident_Location": "location_type"})
            frame["source_year"] = int(path.stem[-4:])
            collision_tables.append(frame)
        else:
            frame = pd.read_csv(path, dtype="string")
            assert frame["Climate ID"].eq("6106001").all()
            weather_tables.append(frame)
    events = pd.concat(collision_tables, ignore_index=True)
    events["event_date"] = pd.to_datetime(events["event_date"], format="mixed", yearfirst=True, errors="raise").dt.normalize()
    assert events["event_date"].dt.year.eq(events["source_year"]).all()
    ids = events["geo_id"].str.strip()
    events["intersection_id"] = ids.where(ids.str.fullmatch(r"[0-9]{1,7}", na=False)).str.zfill(7)
    events = events.loc[events["location_type"].isin(["02 - Intersection related", "03 - At intersection"]) & events["intersection_id"].isin(cohort)].copy()
    assert not events.duplicated(["source_year", "collision_id"]).any()
    weather = pd.concat(weather_tables, ignore_index=True)
    weather["weather_date"] = pd.to_datetime(weather["Date/Time"], format="%Y-%m-%d", errors="raise")
    weather = weather.rename(columns={"Mean Temp (°C)": "temperature_lag_2d", "Total Precip (mm)": "precipitation_lag_2d", "Total Snow (cm)": "snowfall_lag_2d"})
    frozen_before = pd.Timestamp(year=context.config["training_year"], month=1, day=1)
    traffic = restore_traffic_snapshot(development, frozen_before=frozen_before)
    assert len(traffic) == 666
    summaries = []
    for name in ["extended", "test", "stress"]:
        table = development if name == "extended" else load_dataset(context, name)
        actual = pd.concat([historical_features(table, events), calendar_features(table), traffic_features(table, traffic, frozen_before=frozen_before), weather_features(table, weather), nonlinear_features(table)], axis=1)
        assert set(actual.columns) == set(context.features)
        for column in context.features:
            np.testing.assert_allclose(actual[column], table[column], rtol=1e-12, atol=1e-12, equal_nan=True)
        summaries.append(dict(dataset=name, observations=len(table), feature_count=len(context.features), all_features_equal=True))
    _save_aggregate(context, "app02_features.json", dict(periods=summaries, all_eight_collision_years_available=True, future_events_excluded=True, frozen_traffic_rows=len(traffic), feature_tolerances=dict(rtol=1e-12, atol=1e-12)))


def test_real_temporal_cv_and_four_custom_families(local_context):
    context = local_context
    dataset = load_dataset(context, "extended")
    split = split_development(dataset, context)
    assert len(split.training) == 242424 and split.training["target"].sum() == 2470
    assert len(split.development) == 242424 and split.development["target"].sum() == 2354
    assert len(split.boundary_gap) == 666 and split.boundary_gap["target"].sum() == 1
    pipeline = build_pipeline(context, "logistic_regression", context.features)
    cv = temporal_cross_validate(pipeline, split.training, context.features, context)
    source = pd.read_csv(context.root / "reports/ottawa/logistic_extended_cv.csv")
    expected = source.loc[source["experiment"].eq(context.config["experiment"])].iloc[0]
    np.testing.assert_allclose(cv["test_ap"], expected[["fold_1_ap", "fold_2_ap", "fold_3_ap"]].to_numpy(dtype=float), rtol=1e-9, atol=1e-10)
    np.testing.assert_allclose(cv["test_roc_auc"].mean(), expected["mean_roc_auc"], rtol=1e-9, atol=1e-10)
    results = []
    # Bounded smoke settings exercise the supported families without any search.
    for family, parameters in [("logistic_regression", {}), ("decision_tree", {}), ("random_forest", {"n_estimators": 5, "max_depth": 3}), ("hist_gradient_boosting", {"max_iter": 5})]:
        print(f"Train development-only custom family: {family}", flush=True)
        trained = train_custom(context, dataset, family, parameters=parameters)
        assert trained.probability_kind == "raw" and trained.temporal_cv is None
        assert trained.reproducibility["training_observations"] == 242424
        assert trained.reproducibility["development_observations"] == 242424
        assert trained.features == context.features
        assert np.isfinite(list(trained.development_metrics.values())).all()
        results.append(dict(family=family, supplied_parameters=parameters, feature_count=len(trained.features), training_seconds=trained.training_seconds, probability_kind=trained.probability_kind, development_metrics=trained.development_metrics))
    _save_aggregate(context, "app02_training.json", dict(training_observations=len(split.training), training_positives=int(split.training["target"].sum()), development_observations=len(split.development), boundary_gap_observations=len(split.boundary_gap), cv_fold_average_precision=cv["test_ap"].tolist(), cv_mean_roc_auc=float(cv["test_roc_auc"].mean()), cv_reference_equal=True, custom_families=results, holdout_tuning=False))
