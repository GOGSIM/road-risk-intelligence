from copy import deepcopy

import numpy as np
import pandas as pd
import pytest
from sklearn.base import clone

from road_risk.ottawa.configuration import ContractError
from road_risk.ottawa.modeling import build_pipeline, feature_selection, split_development, temporal_cross_validate, temporal_folds, train_custom


def synthetic_training(context):
    """Two invented IDs over real calendar dates; never a reference dataset."""
    dates = pd.date_range("2017-01-01", "2018-02-28")
    table = pd.DataFrame({"prediction_date": dates.repeat(2), "intersection_id": ["0000001", "0000002"]*len(dates)})
    table["target_date"] = table["prediction_date"] + pd.Timedelta(days=1)
    for feature in context.features:
        table[feature] = 0.
    table["day_of_week"] = table["target_date"].dt.dayofweek.astype(float)
    table["month"] = table["target_date"].dt.month.astype(float)
    table["aadt"] = np.tile([100., 500.], len(dates))
    table["traffic_measurement_age"] = 400.
    table["target"] = np.arange(len(table)) % 2
    return table


def test_official_temporal_boundaries(context):
    table = synthetic_training(context)
    split = split_development(table, context)
    assert split.training["prediction_date"].max() == pd.Timestamp("2017-12-30")
    assert split.training["target_date"].max() == pd.Timestamp("2017-12-31")
    assert split.boundary_gap["prediction_date"].eq(pd.Timestamp("2017-12-31")).all()
    assert split.development["prediction_date"].min() == pd.Timestamp("2018-01-01")
    folds = temporal_folds(split.training, context)
    assert len(folds) == 3
    assert [len(train) for train, _ in folds] == sorted(len(train) for train, _ in folds)
    for (train, validation), month in zip(folds, [7, 9, 11]):
        assert split.training.iloc[validation]["prediction_date"].min().month == month
        assert split.training.iloc[train]["target_date"].max() < split.training.iloc[validation]["prediction_date"].min()
    with pytest.raises(ContractError, match="holdouts"):
        future_dates = table["prediction_date"] + pd.DateOffset(years=2)
        split_development(table.assign(prediction_date=future_dates, target_date=future_dates+pd.Timedelta(days=1)), context)
    with pytest.raises(ContractError):
        temporal_folds(split.development, context)


def test_feature_group_dependencies(context):
    assert feature_selection(context) == context.features
    assert "log_aadt" not in feature_selection(context, ["Traffic"])
    assert "log_aadt" in feature_selection(context, ["Traffic", "Nonlinear Transformations"])
    assert "log_historical_collision_count" not in feature_selection(context, ["Traffic", "Nonlinear Transformations"])
    for groups in [[], ["Unknown"], ["Nonlinear Transformations"], ["Calendar", "Nonlinear Transformations"], ["Weather", "Weather"]]:
        with pytest.raises(ContractError):
            feature_selection(context, groups)


@pytest.mark.parametrize("family,parameters", [("unknown", {}), ("logistic_regression", {"C": -1}), ("logistic_regression", {"C": np.nan}), ("random_forest", {"n_estimators": True}), ("random_forest", {"n_jobs": -1}), ("decision_tree", {"max_depth": 0}), ("decision_tree", {"class_weight": "invalid"}), ("hist_gradient_boosting", {"max_leaf_nodes": 1}), ("hist_gradient_boosting", {"learning_rate": 2})])
def test_invalid_custom_parameters(context, family, parameters):
    with pytest.raises(ContractError):
        build_pipeline(context, family, context.features, parameters)


@pytest.mark.parametrize("family,parameters", [("logistic_regression", {}), ("decision_tree", {"min_samples_leaf": 1}), ("random_forest", {"n_estimators": 3, "min_samples_leaf": 1}), ("hist_gradient_boosting", {"max_iter": 3})])
def test_four_custom_families_fit_without_official_calibration(context, monkeypatch, family, parameters):
    from road_risk.ottawa import modeling
    monkeypatch.setattr(modeling, "load_cohort", lambda context: ("0000001", "0000002"))
    table = synthetic_training(context)
    original = table.copy(deep=True)
    result = train_custom(context, table, family, parameters=parameters)
    assert result.probability_kind == "raw"
    assert result.development_metrics["average_precision"] >= 0
    assert result.reproducibility["random_seed"] == context.config["random_state"]
    assert len(result.reproducibility["input_table_sha256"]) == 64
    assert not hasattr(result, "calibration")
    assert result.temporal_cv is None
    pd.testing.assert_frame_equal(table, original)
    fresh = clone(result.pipeline)
    assert not hasattr(fresh["preprocessor"], "transformers_")
    assert not hasattr(fresh["classifier"], "classes_")


def test_cv_fits_fresh_preprocessing_only_within_folds(context, monkeypatch):
    from road_risk.ottawa import modeling
    from sklearn.preprocessing import StandardScaler
    table = synthetic_training(context)
    training = split_development(table, context).training
    # A progressively changing numerical feature detects leakage through global fit.
    training["aadt"] = np.arange(len(training), dtype=float)
    folds = temporal_folds(training, context)
    expected = [training.iloc[index]["aadt"].to_numpy() for index, _ in folds]
    seen = []
    fit = StandardScaler.fit
    def spy(self, X, y=None, **kwargs):
        seen.append(np.asarray(X)[:, list(context.config["numerical_features"]).index("aadt")].copy())
        return fit(self, X, y, **kwargs)
    monkeypatch.setattr(StandardScaler, "fit", spy)
    pipeline = build_pipeline(context, "logistic_regression", context.features)
    result = temporal_cross_validate(pipeline, training, context.features, context)
    assert len(result) == len(seen) == 3
    for actual, wanted in zip(seen, expected):
        np.testing.assert_array_equal(actual, wanted)
    assert not hasattr(pipeline["preprocessor"], "transformers_")
