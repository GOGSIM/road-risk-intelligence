import pickle

import numpy as np
import pandas as pd
import pytest

from road_risk.ottawa.configuration import ContractError
from road_risk.ottawa.evaluation import curves, evaluate, evaluate_top_k, reliability_table
from road_risk.ottawa.features import calendar_features, historical_features, nonlinear_features, restore_traffic_snapshot, traffic_features, weather_features
from road_risk.ottawa.interpretation import coefficients, contributions, daily_invariance
from road_risk.ottawa.inference import predict
from road_risk.ottawa.ranking import rank_daily, select_top_k, top_k_subset


def test_history_window_boundaries_and_future_invariance():
    grid = pd.DataFrame({"intersection_id": ["0000001"], "prediction_date": pd.to_datetime(["2018-02-01"])}, index=[42])
    events = pd.DataFrame({"intersection_id": ["0000001"]*5, "event_date": pd.to_datetime(["2017-01-01", "2018-01-24", "2018-01-25", "2018-02-01", "2018-02-02"])})
    original = events.copy(deep=True)
    result = historical_features(grid, events)
    assert result.iloc[0].to_dict() == {"historical_collision_count": 3, "collisions_7d": 1, "collisions_30d": 2, "collisions_90d": 2, "collisions_365d": 2}
    assert result.index.tolist() == [42]
    pd.testing.assert_frame_equal(result, historical_features(grid, events.iloc[:3]))
    pd.testing.assert_frame_equal(events, original)


def test_calendar_target_day_and_log1p(synthetic):
    table = synthetic.iloc[:1].copy()
    table["prediction_date"] = pd.Timestamp("2018-01-31")
    table["target_date"] = pd.Timestamp("2018-02-01")
    calendar = calendar_features(table)
    assert calendar.iloc[0].to_dict() == {"day_of_week": 3, "month": 2, "is_weekend": 0}
    logs = nonlinear_features(table)
    assert logs["log_aadt"].iloc[0] == np.log1p(table["aadt"].iloc[0])
    assert logs["log_historical_collision_count"].iloc[0] == 0
    with pytest.raises(ContractError):
        nonlinear_features(table.assign(aadt=-1))


def test_weather_lag_missing_values_and_absent_station_day(synthetic):
    weather = pd.DataFrame({"weather_date": pd.to_datetime(["2017-12-30", "2017-12-31", "2018-01-02"]), "temperature_lag_2d": [-3., np.nan, 99.], "precipitation_lag_2d": [1., 2., 99.], "snowfall_lag_2d": [3., 4., 99.]})
    result = weather_features(synthetic, weather)
    assert result["temperature_lag_2d"].iloc[:2].eq(-3).all()
    assert result["temperature_lag_2d"].iloc[2:].isna().all()
    assert result["is_freezing"].iloc[:2].eq(1).all()
    assert result["weather_missing"].tolist() == [0, 0, 1, 1]
    absent = weather_features(synthetic, weather.iloc[2:])
    assert absent.isna().all().all()
    with pytest.raises(ContractError, match="unique"):
        weather_features(synthetic, pd.concat([weather, weather.iloc[:1]]))


def test_traffic_snapshot_recovery_and_future_rejection(synthetic):
    # Make the same historical measurement age advance with prediction date.
    table = synthetic.copy()
    table["traffic_measurement_age"] = [400., 400., 401., 401.]
    before = pd.Timestamp("2017-01-01")
    snapshot = restore_traffic_snapshot(table, frozen_before=before)
    assert len(snapshot) == 2
    actual = traffic_features(table, snapshot, frozen_before=before)
    np.testing.assert_array_equal(actual["traffic_measurement_age"], table["traffic_measurement_age"])
    snapshot["measurement_date"] = pd.Timestamp("2018-01-01")
    with pytest.raises(ContractError, match="pre-training"):
        traffic_features(table, snapshot, frozen_before=before)


def test_daily_ranking_ties_percentiles_and_top_k(synthetic):
    table = synthetic.assign(calibrated_probability=[.2, .2, .1, .9]).iloc[::-1]
    original = table.copy(deep=True)
    ranked = rank_daily(table)
    assert ranked["intersection_id"].tolist() == ["0000001", "0000002", "0000002", "0000001"]
    assert ranked["daily_rank"].tolist() == [1, 2, 1, 2]
    assert ranked["risk_percentile"].tolist() == [1., 0., 1., 0.]
    one = select_top_k(ranked, 1)
    two = select_top_k(ranked, 2)
    assert one["coverage"].eq(.5).all() and two["coverage"].eq(1).all()
    assert len(top_k_subset(ranked, 1)) == 2
    np.testing.assert_array_equal(one["score"], two["score"])
    pd.testing.assert_frame_equal(table, original)
    single = rank_daily(table.iloc[:1])
    assert single["risk_percentile"].iloc[0] == 1.


@pytest.mark.parametrize("k", [0, -1, 3, 1.5, True, "1"])
def test_invalid_k(synthetic, k):
    ranked = rank_daily(synthetic.assign(calibrated_probability=.2))
    with pytest.raises(ContractError):
        select_top_k(ranked, k)


def test_historical_counts_are_not_probabilities(synthetic):
    table = synthetic.assign(collisions_365d=[10., 3., 0., 3.])
    ranked = rank_daily(table, method="historical")
    assert ranked["score_kind"].eq("count").all()
    assert ranked["score"].max() == 10
    assert ranked["intersection_id"].tolist() == ["0000001", "0000002", "0000002", "0000001"]
    metrics = evaluate(table["target"], table["collisions_365d"])
    assert np.isnan(metrics["brier_score"]) and np.isnan(metrics["mean_probability"])
    with pytest.raises(ContractError):
        rank_daily(table.assign(calibrated_probability=10))


def test_micro_macro_recall_and_zero_positive_days():
    # Three synthetic days: 1/1, 0/2, 0/0 captured positives => micro 1/3, macro 1/2.
    dates = pd.Series(pd.to_datetime(["2018-01-01"]*2+["2018-01-02"]*2+["2018-01-03"]*2))
    table = pd.DataFrame({"intersection_id": ["0000001", "0000002"]*3, "prediction_date": dates, "target_date": dates+pd.Timedelta(days=1), "target": [1, 0, 1, 1, 0, 0], "calibrated_probability": [.9, .1, .1, .9, .9, .1]})
    # First day captures one; second captures one too. Use three IDs for a zero-capture day.
    table = pd.concat([table, table.iloc[[0, 2, 4]].assign(intersection_id="0000003", target=0, calibrated_probability=[0., 1., 0.])], ignore_index=True)
    metrics = evaluate_top_k(rank_daily(table), [1]).iloc[0]
    assert metrics["captured_positives"] == 1
    assert metrics["micro_recall_at_k"] == pytest.approx(1/3)
    assert metrics["macro_recall_at_k"] == .5
    assert metrics["precision_at_k"] == pytest.approx(1/3)
    assert metrics["missed_positives"] == 2
    assert metrics["coverage"] == pytest.approx(1/3)


def test_probability_metrics_and_undefined_values():
    result = evaluate([0, 1], [.2, .8], probabilities=[.2, .8])
    assert result["average_precision"] == 1.
    assert result["ap_lift"] == 2.
    assert result["roc_auc"] == 1.
    assert result["brier_score"] == pytest.approx(.04)
    assert result["log_loss"] == pytest.approx(-np.log(.8))
    assert result["calibration_bias"] == 0
    assert result["expected_to_observed_ratio"] == 1
    empty_positive = evaluate([0, 0], [.1, .2], probabilities=[.1, .2])
    for metric in ["average_precision", "ap_lift", "roc_auc", "log_loss", "expected_to_observed_ratio"]:
        assert np.isnan(empty_positive[metric])
    assert np.isfinite(empty_positive["brier_score"])
    with pytest.raises(ContractError):
        evaluate([0, 1], [1., 2.], probabilities=[1., 2.])
    with pytest.raises(ContractError):
        evaluate([0, 2], [.1, .2])


def test_curve_arrays_and_notebook_binning():
    table = pd.DataFrame({"target": [0, 0, 1, 1], "raw_logit": [-2., -1., 1., 2.], "raw_probability": [.1, .2, .8, .9], "calibrated_probability": [.01, .02, .08, .09]})
    result = curves(table["target"], table["raw_logit"], probabilities=table["calibrated_probability"], n_bins=2)
    pr = result["precision_recall"]
    assert len(pr["precision"]) == len(pr["thresholds"]) + 1
    assert len(result["roc"]["false_positive_rate"]) == len(result["roc"]["thresholds"])
    reliability = reliability_table(table, bin_column="raw_logit", n_bins=2)
    assert reliability["observations"].tolist() == [2, 2]
    assert reliability["observed_rate"].tolist() == [0., 1.]
    assert len(result["calibration"]["observed_rate"]) == 2
    assert curves([0, 0], [.1, .2], n_bins=2)["precision_recall"] is None
    assert reliability_table(table.assign(raw_logit=1.), bin_column="raw_logit", n_bins=2).empty


def test_coefficients_contributions_and_no_fitted_state_mutation(official, synthetic):
    before = pickle.dumps(official.pipeline)
    table = coefficients(official)
    assert len(table) == 37
    assert set(table["original_feature"]) == set(official.context.features)
    assert set(table["feature_group"]) == {"Calendar", "Collision History", "Traffic", "Weather"}
    explanation = contributions(official, synthetic)
    output = predict(official, synthetic)
    np.testing.assert_allclose(explanation["reconstructed_logit"], output["raw_logit"], rtol=1e-9, atol=1e-10)
    np.testing.assert_allclose(1/(1+np.exp(-explanation["calibrated_logit"])), output["calibrated_probability"], rtol=1e-9, atol=1e-10)
    assert pickle.dumps(official.pipeline) == before
    diagnosis = daily_invariance(official, synthetic)
    assert diagnosis["common_contributions_constant"]
    assert diagnosis["exact_order_position_mismatches"] == 0
    # Uniformly changing common weather shifts probabilities, preserves ordering.
    changed = synthetic.assign(temperature_lag_2d=20.)
    first = predict(official, synthetic)
    second = predict(official, changed)
    assert not np.array_equal(first["calibrated_probability"], second["calibrated_probability"])
    np.testing.assert_array_equal(rank_daily(first)["intersection_id"], rank_daily(second)["intersection_id"])
