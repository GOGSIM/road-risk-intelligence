"""Frozen LR coefficients and additive logit contributions from notebook 27."""

import numpy as np
import pandas as pd

from .configuration import ContractError, OfficialModel
from .data import KEYS, validate_dataset


def coefficients(model: OfficialModel) -> pd.DataFrame:
    """Map fitted transformed columns to registry features, never positional guesses."""
    pipeline = model.pipeline
    names = pipeline["preprocessor"].get_feature_names_out()
    weights = pipeline["classifier"].coef_.ravel()
    if len(names) != len(weights):
        raise ContractError("Transformed features/coefficients are misaligned")
    groups = model.context.feature_registry.set_index("feature_name")["feature_group"].to_dict()
    records = []
    for name, weight in zip(names, weights):
        transformer, encoded = name.split("__", 1)
        matches = [f for f in model.context.features if encoded == f or encoded.startswith(f + "_")]
        if not matches:
            raise ContractError(f"Unknown transformed feature: {name}")
        original = max(matches, key=len)
        calibrated = model.calibration["slope"] * weight
        records.append(dict(transformed_feature=name, original_feature=original, feature_group=groups[original], preprocessing_type=transformer, coefficient=float(weight), absolute_coefficient=float(abs(weight)), calibrated_coefficient=float(calibrated), raw_odds_ratio=float(np.exp(weight)), calibrated_odds_ratio=float(np.exp(calibrated))))
    return pd.DataFrame(records)


def contributions(model: OfficialModel, table: pd.DataFrame) -> pd.DataFrame:
    """Decompose the raw logit; calibration remains a separate transformation."""
    inputs = table.drop(columns="target", errors="ignore")
    validate_dataset(inputs, model.context.features, require_metadata=False)
    ordered = inputs[list(model.context.features)]
    matrix = model.pipeline["preprocessor"].transform(ordered)
    classifier = model.pipeline["classifier"]
    weights = classifier.coef_.ravel()
    mapped = coefficients(model)
    result = inputs[[c for c in KEYS if c in inputs]].copy()
    group_columns = []
    for group in model.context.feature_registry["feature_group"].drop_duplicates():
        mask = mapped["feature_group"].eq(group).to_numpy()
        column = group.lower().replace(" ", "_") + "_contribution"
        result[column] = np.asarray(matrix[:, mask] @ weights[mask]).ravel()
        group_columns.append(column)
    result["intercept"] = float(classifier.intercept_[0])
    result["reconstructed_logit"] = result[group_columns].sum(axis=1) + result["intercept"]
    result["raw_logit"] = model.pipeline.decision_function(ordered)
    np.testing.assert_allclose(result["reconstructed_logit"], result["raw_logit"], rtol=1e-9, atol=1e-10)
    result["calibrated_logit"] = model.calibration["slope"] * result["raw_logit"] + model.calibration["intercept"]
    return result


def daily_invariance(model: OfficialModel, table: pd.DataFrame) -> dict:
    """Diagnose common daily calendar/weather effects, exposing ordering differences.

    An exact ordering mismatch is reported even when logits differ only through
    floating-point ties; no score rounding or arbitrary tie tolerance is applied.
    """
    result = contributions(model, table)
    if not set(KEYS).issubset(result):
        raise ContractError("Daily invariance requires intersection/date metadata")
    common = ["calendar_contribution", "weather_contribution"]
    variation = result.groupby("prediction_date")[common].agg(lambda s: s.max() - s.min())
    maximum = float(variation.to_numpy().max())
    result["without_common_logit"] = result["intercept"] + result["collision_history_contribution"] + result["traffic_contribution"]
    full = result.sort_values(["prediction_date", "raw_logit", "intersection_id"], ascending=[True, False, True])
    reduced = result.sort_values(["prediction_date", "without_common_logit", "intersection_id"], ascending=[True, False, True])
    mismatches = int(np.count_nonzero(full["intersection_id"].to_numpy() != reduced["intersection_id"].to_numpy()))
    return dict(maximum_within_day_common_contribution_range=maximum, common_contributions_constant=maximum <= 1e-10, exact_order_position_mismatches=mismatches)
