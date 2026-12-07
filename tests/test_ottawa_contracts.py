from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from road_risk.ottawa import configuration as cfg
from road_risk.ottawa.configuration import ContractError, EnvironmentMismatch, IntegrityError, load_context, load_official_model, validate_artifact, validate_context
from road_risk.ottawa.data import available_dates, daily_batch, validate_dataset
from road_risk.ottawa.inference import calibrate, predict


def test_context_contract(context):
    assert len(context.features) == context.metadata["feature_count"] == 20
    assert context.metadata["transformed_feature_count"] == 37
    assert context.feature_registry["feature_name"].tolist() == list(context.features)
    validate_context(context)


def test_invalid_context(context, tmp_path):
    (tmp_path / "configs/ottawa").mkdir(parents=True)
    (tmp_path / "configs/ottawa/frozen_model_config_v2.json").write_text("not JSON")
    with pytest.raises(ContractError, match="Cannot read"):
        load_context(tmp_path)
    altered = deepcopy(context.config)
    altered["features"] = list(reversed(altered["features"]))
    with pytest.raises(ContractError, match="feature"):
        validate_context(replace(context, config=altered))


def test_fingerprint_before_unpickling(context, tmp_path, monkeypatch):
    path = tmp_path / "artifacts/ottawa" / context.metadata["artifact_file"]
    path.parent.mkdir(parents=True)
    path.write_bytes(b"not a trusted pickle")
    load = Mock(side_effect=AssertionError("must not deserialize"))
    monkeypatch.setattr(cfg.joblib, "load", load)
    with pytest.raises(IntegrityError, match="SHA-256"):
        load_official_model(replace(context, root=tmp_path))
    load.assert_not_called()


def test_environment_before_unpickling(context, monkeypatch):
    monkeypatch.setattr(cfg.sklearn, "__version__", "unsupported")
    load = Mock(side_effect=AssertionError("must not deserialize"))
    monkeypatch.setattr(cfg.joblib, "load", load)
    with pytest.raises(EnvironmentMismatch, match="requires scikit-learn"):
        load_official_model(context)
    load.assert_not_called()


@pytest.mark.parametrize("value", [None, [], {"pipeline": None}, {"model_version": "another"}])
def test_unsupported_artifact(context, value):
    with pytest.raises(ContractError):
        validate_artifact(value, context)


def test_unsupported_pipeline_structure(context):
    content = deepcopy(context.metadata)
    content["pipeline"] = None
    with pytest.raises(ContractError, match="pipeline structure"):
        validate_artifact(content, context)


def test_path_escape(context):
    with pytest.raises(ContractError, match="escapes"):
        context.path("../outside.csv")


@pytest.mark.parametrize("fault", ["missing", "duplicate", "integer_id", "bad_date", "horizon", "outside", "infinity", "object_feature", "target", "negative_count", "fractional_calendar", "bad_month"])
def test_invalid_dataset(context, synthetic, fault):
    table = synthetic.copy()
    cohort = ["0000001", "0000002"]
    if fault == "missing": table = table.drop(columns=context.features[0])
    elif fault == "duplicate": table = pd.concat([table, table.iloc[:1]])
    elif fault == "integer_id": table["intersection_id"] = [1, 2, 1, 2]
    elif fault == "bad_date": table["prediction_date"] = "invalid"
    elif fault == "horizon": table["target_date"] += pd.Timedelta(days=1)
    elif fault == "outside": cohort = ["0000001"]
    elif fault == "infinity": table["aadt"] = np.inf
    elif fault == "object_feature": table["aadt"] = "100"
    elif fault == "target": table["target"] = 3
    elif fault == "negative_count": table["collisions_7d"] = -1.
    elif fault == "fractional_calendar": table["month"] = 1.5
    elif fault == "bad_month": table["month"] = 13.
    with pytest.raises(ContractError):
        validate_dataset(table, context.features, cohort=cohort, require_target=True)


def test_nan_features_are_imputed(context, official, synthetic):
    synthetic["temperature_lag_2d"] = np.nan
    synthetic["is_freezing"] = np.nan
    validate_dataset(synthetic, context.features)
    assert np.isfinite(predict(official, synthetic)["calibrated_probability"]).all()


def test_day_selection_and_available_dates(synthetic):
    cohort = ["0000001", "0000002"]
    by_prediction = daily_batch(synthetic, "2018-01-01", cohort=cohort)
    by_target = daily_batch(synthetic, "2018-01-02", cohort=cohort, date_kind="target")
    pd.testing.assert_frame_equal(by_prediction, by_target)
    assert len(available_dates(synthetic)) == 2
    with pytest.raises(ContractError, match="Incomplete"):
        daily_batch(synthetic.iloc[:1], "2018-01-01", cohort=cohort)
    with pytest.raises(ContractError):
        daily_batch(synthetic, "invalid", cohort=cohort)
    with pytest.raises(ContractError):
        daily_batch(synthetic, "2018-01-01", cohort=cohort, date_kind="ambiguous")


def test_feature_only_inference_and_order(official, synthetic, monkeypatch):
    monkeypatch.setattr(official.pipeline, "fit", Mock(side_effect=AssertionError("fit during inference")))
    original = synthetic.copy(deep=True)
    probabilities = predict(official, synthetic)
    without_target = predict(official, synthetic.drop(columns="target"))
    invalid_outcome = predict(official, synthetic.assign(target="ignored"))
    pd.testing.assert_frame_equal(probabilities, without_target)
    pd.testing.assert_frame_equal(probabilities, invalid_outcome)
    pd.testing.assert_frame_equal(synthetic, original)
    bare = synthetic[list(official.context.features)].iloc[::-1, ::-1]
    predicted = predict(official, bare)
    np.testing.assert_allclose(predicted["raw_logit"], probabilities["raw_logit"].iloc[::-1], rtol=1e-9, atol=1e-10)
    assert predicted.index.equals(bare.index)
    single = predict(official, synthetic.iloc[:1])
    np.testing.assert_allclose(single["raw_logit"], probabilities["raw_logit"].iloc[:1], rtol=1e-9, atol=1e-10)
    assert probabilities[["raw_probability", "calibrated_probability"]].ge(0).all().all()
    assert probabilities[["raw_probability", "calibrated_probability"]].le(1).all().all()


def test_sigmoid_exact_formula(official):
    logits = np.array([-1000., -3., 0., 4., 1000.])
    values = calibrate(logits, official.calibration)
    assert np.isfinite(values).all() and (values >= 0).all() and (values <= 1).all()
    middle = logits[1:4]
    expected = 1/(1+np.exp(-(official.calibration["slope"]*middle+official.calibration["intercept"])))
    np.testing.assert_array_equal(values[1:4], expected)
