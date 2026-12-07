"""Research metric definitions and numerical curve data; no chart rendering."""

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, precision_recall_curve, roc_auc_score, roc_curve

from .configuration import ContractError
from .data import validate_k
from .ranking import select_top_k


def _arrays(target, scores, probabilities=None):
    y, s = np.asarray(target), np.asarray(scores, dtype=float)
    if y.ndim != 1 or s.shape != y.shape or not len(y) or not np.isin(y, [0, 1]).all() or not np.isfinite(s).all():
        raise ContractError("Expected aligned, nonempty binary targets and finite scores")
    p = None if probabilities is None else np.asarray(probabilities, dtype=float)
    if p is not None and (p.shape != y.shape or not np.isfinite(p).all() or np.any((p < 0) | (p > 1))):
        raise ContractError("Probabilities must be aligned finite values in [0, 1]")
    return y, s, p


def evaluate(target, scores, *, probabilities=None) -> dict[str, float]:
    """AP/ranking metrics; probability metrics only for explicit probabilities.

    Undefined metrics are NaN: AP/lifts/recalls with no positives, ROC-AUC with
    only one class, log loss with only one observed class (research convention).
    Brier/mean/bias remain defined for a single class. Counts are never implicitly
    interpreted as probabilities.
    """
    y, s, p = _arrays(target, scores, probabilities)
    prevalence = float(y.mean())
    ap = float(average_precision_score(y, s)) if y.sum() else np.nan
    result = dict(prevalence=prevalence, average_precision=ap, ap_lift=ap / prevalence if prevalence else np.nan, roc_auc=float(roc_auc_score(y, s)) if np.unique(y).size == 2 else np.nan)
    result.update({k: np.nan for k in ["mean_probability", "brier_score", "log_loss", "calibration_bias", "expected_to_observed_ratio"]})
    if p is not None:
        mean = float(p.mean())
        result.update(mean_probability=mean, brier_score=float(brier_score_loss(y, p)), log_loss=float(log_loss(y, p)) if np.unique(y).size == 2 else np.nan, calibration_bias=mean-prevalence, expected_to_observed_ratio=mean/prevalence if prevalence else np.nan)
    return result


def evaluate_top_k(ranked: pd.DataFrame, k_values=(5, 10, 20, 50, 100)) -> pd.DataFrame:
    """Notebook 26 daily means; macro recall excludes no-positive days."""
    if "target" not in ranked:
        raise ContractError("Evaluation requires observed target")
    totals = ranked.groupby("prediction_date")["target"].sum()
    sizes = ranked.groupby("prediction_date").size()
    if sizes.nunique() != 1:
        raise ContractError("TOP-K evaluation requires a fixed daily cohort size")
    prevalence = ranked["target"].mean()
    total = int(totals.sum())
    records = []
    for k in k_values:
        selected = select_top_k(ranked, k)
        chosen = selected.loc[selected["selected_top_k"]]
        hits = chosen.groupby("prediction_date")["target"].sum().reindex(totals.index, fill_value=0)
        captured = int(hits.sum())
        precision = float((hits / k).mean())
        records.append(dict(top_k=int(k), coverage=k/int(sizes.iloc[0]), prediction_days=len(totals), selected_observations=len(chosen), captured_positives=captured, missed_positives=total-captured, total_positives=total, precision_at_k=precision, macro_recall_at_k=float((hits/totals.replace(0, np.nan)).mean()), micro_recall_at_k=captured/total if total else np.nan, precision_lift=precision/prevalence if prevalence else np.nan))
    return pd.DataFrame(records)


def curves(target, scores, *, probabilities=None, n_bins: int = 10) -> dict:
    """Scikit-learn PR/ROC arrays, plus quantile calibration curve if requested.

    PR thresholds are one shorter than precision/recall. Undefined PR/ROC curves
    return None. Use reliability_table for the exact saved notebook bin tables.
    """
    y, s, p = _arrays(target, scores, probabilities)
    validate_k(n_bins, len(y))
    result = dict(precision_recall=None, roc=None, calibration=None)
    if y.sum():
        precision, recall, thresholds = precision_recall_curve(y, s)
        result["precision_recall"] = dict(precision=precision, recall=recall, thresholds=thresholds)
    if np.unique(y).size == 2:
        fpr, tpr, thresholds = roc_curve(y, s)
        result["roc"] = dict(false_positive_rate=fpr, true_positive_rate=tpr, thresholds=thresholds)
    if p is not None:
        observed, predicted = calibration_curve(y, p, n_bins=n_bins, strategy="quantile")
        result["calibration"] = dict(observed_rate=observed, mean_probability=predicted)
    return result


def reliability_table(predictions: pd.DataFrame, *, bin_column: str = "calibrated_probability", n_bins: int = 10) -> pd.DataFrame:
    """Exact pd.qcut protocol: 2018 bins raw_logit, 2019/2020 calibrated probability.

    All-equal scores produce no qcut intervals (an empty table), matching pandas'
    duplicate-edge removal; callers must report that unavailable binning honestly.
    """
    columns = ["target", "raw_probability", "calibrated_probability", bin_column]
    if not set(columns).issubset(predictions.columns):
        raise ContractError("Reliability input columns missing")
    _arrays(predictions["target"], predictions[bin_column], predictions["calibrated_probability"])
    _arrays(predictions["target"], predictions[bin_column], predictions["raw_probability"])
    validate_k(n_bins, len(predictions))
    table = predictions.copy()
    table["risk_bin"] = pd.qcut(table[bin_column], q=n_bins, duplicates="drop")
    return table.groupby("risk_bin", observed=True).agg(observations=("target", "size"), positive_observations=("target", "sum"), observed_rate=("target", "mean"), mean_raw_probability=("raw_probability", "mean"), mean_calibrated_probability=("calibrated_probability", "mean")).reset_index()
