"""Deterministic daily ranking, separate from inference and TOP-K views."""

from collections.abc import Collection

import numpy as np
import pandas as pd

from .configuration import ContractError
from .data import require_columns, validate_dataset, validate_k


def rank_daily(table: pd.DataFrame, *, method: str = "model", cohort: Collection[str] | None = None, probability_kind: str = "calibrated") -> pd.DataFrame:
    """Rank each date by score descending then string ID ascending.

    model defaults to calibrated_probability; probability_kind='raw' explicitly
    selects raw_probability for custom experiments. Historical uses counts.
    Supplying cohort requires complete official days; otherwise this also works
    on explicitly smaller unit-test/research cohorts. N=1 has percentile 1.0.
    """
    if method not in {"model", "historical"}:
        raise ContractError("Ranking method must be 'model' or 'historical'")
    if probability_kind not in {"calibrated", "raw"}:
        raise ContractError("probability_kind must be 'calibrated' or 'raw'")
    column = f"{probability_kind}_probability" if method == "model" else "collisions_365d"
    validate_dataset(table, [column], cohort=cohort, complete_days=cohort is not None)
    values = table[column].to_numpy(dtype=float)
    if not np.isfinite(values).all() or np.any(values < 0):
        raise ContractError("Ranking scores must be finite and nonnegative")
    if method == "model" and np.any(values > 1):
        raise ContractError("Model ranking requires probabilities in [0, 1]")
    if method == "historical" and np.any(values != np.floor(values)):
        raise ContractError("Historical risk scores must be collision counts")
    result = table.copy().sort_values(["prediction_date", column, "intersection_id"], ascending=[True, False, True], kind="stable")
    result["score"] = result[column]
    result["score_kind"] = "probability" if method == "model" else "count"
    result["ranking_method"] = method
    result["probability_kind"] = probability_kind if method == "model" else None
    grouped = result.groupby("prediction_date")
    result["daily_rank"] = grouped.cumcount() + 1
    sizes = grouped["intersection_id"].transform("size")
    denominator = (sizes - 1).replace(0, 1)
    result["risk_percentile"] = 1 - (result["daily_rank"] - 1) / denominator
    return result


def select_top_k(ranked: pd.DataFrame, k: int) -> pd.DataFrame:
    """Add selected_top_k and coverage to an existing full daily ranking."""
    validate_dataset(ranked)
    require_columns(ranked, ["daily_rank", "score"])
    sizes = ranked.groupby("prediction_date")["intersection_id"].transform("size")
    validate_k(k, int(sizes.min()))
    for _, group in ranked.groupby("prediction_date"):
        if sorted(group["daily_rank"].tolist()) != list(range(1, len(group) + 1)):
            raise ContractError("Invalid precomputed daily ranks")
    result = ranked.copy()
    result["selected_top_k"] = result["daily_rank"].le(k)
    result["coverage"] = k / sizes
    return result


def top_k_subset(ranked: pd.DataFrame, k: int) -> pd.DataFrame:
    """Return exactly K rows per day without calling a model."""
    selected = select_top_k(ranked, k)
    return selected.loc[selected["selected_top_k"]].copy()
