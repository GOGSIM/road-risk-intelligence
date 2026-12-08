"""Frozen inference only: never fits, writes or uses target values."""

import numpy as np
import pandas as pd

from .configuration import ContractError, OfficialModel
from .data import KEYS, daily_batch, load_cohort, validate_dataset


def calibrate(raw_logit: np.ndarray, calibration: dict) -> np.ndarray:
    """Notebook 29 sigmoid using the exact frozen slope and intercept."""
    values = np.asarray(raw_logit, dtype=float)
    if not np.isfinite(values).all():
        raise ContractError("Raw logits must be finite")
    if calibration.get("method") != "sigmoid" or calibration.get("input") != "raw_logit":
        raise ContractError("Expected sigmoid calibration of raw logits")
    slope, intercept = calibration["slope"], calibration["intercept"]
    if not np.isfinite([slope, intercept]).all() or slope <= 0:
        raise ContractError("Invalid sigmoid parameters")
    # Preserve the research expression (including floating-point rounding).
    with np.errstate(over="ignore"):
        return 1 / (1 + np.exp(-(slope * values + intercept)))


def predict(model: OfficialModel, table: pd.DataFrame) -> pd.DataFrame:
    """Single/batch inference; metadata is optional, target is ignored.

    Output retains input index and row order. No target column is returned.
    Use data.daily_batch first when a complete official day is required.
    """
    features = model.context.features
    # Drop target from validation too: observed outcomes cannot affect inference.
    inputs = table.drop(columns="target", errors="ignore")
    validate_dataset(inputs, features, require_metadata=False)
    ordered = inputs.loc[:, list(features)]
    raw_logit = model.pipeline.decision_function(ordered)
    raw_probability = model.pipeline.predict_proba(ordered)[:, 1]
    probability = calibrate(raw_logit, model.calibration)
    if not np.isfinite(raw_probability).all() or not np.isfinite(probability).all():
        raise ContractError("Model returned invalid probabilities")
    result = table[[key for key in KEYS if key in table]].copy()
    result["raw_logit"] = raw_logit
    result["raw_probability"] = raw_probability
    result["calibrated_probability"] = probability
    return result


def predict_day(model: OfficialModel, dataset: pd.DataFrame, date: str | pd.Timestamp, *, date_kind: str = "prediction", cohort_directory=None) -> pd.DataFrame:
    """Official daily inference: select and validate all registered cohort members.

    Unlike generic predict, this explicit data-backed operation reads the small
    registered cohort snapshot and rejects an incomplete/foreign daily batch.
    cohort_directory can select an original-hash generated cohort (APP-04);
    it never changes the registered cohort identity or skips validation.
    """
    cohort = load_cohort(model.context, directory=cohort_directory)
    day = daily_batch(dataset, date, cohort=cohort, date_kind=date_kind)
    return predict(model, day)
