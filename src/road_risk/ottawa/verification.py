"""Read-only research equivalence checks using the new core and saved references."""

from collections.abc import Callable

import numpy as np
import pandas as pd

from .configuration import OfficialModel, ResearchContext, load_official_model, verify_hash
from .data import KEYS, PREDICTIONS, load_cohort, load_dataset, load_reference
from .evaluation import evaluate, evaluate_top_k, reliability_table
from .inference import predict
from .interpretation import coefficients, contributions, daily_invariance
from .modeling import retrain_official
from .ranking import rank_daily, select_top_k

RTOL, ATOL = 1e-9, 1e-10
K_VALUES = (5, 10, 20, 50, 100)


def verify_registered_files(context: ResearchContext) -> dict:
    """Verify the existing 50 integrity entries, 12 provenance hashes and 21 snapshots."""
    integrity = pd.read_csv(context.root / "reports/ottawa/provenance/integrity_verification.csv")
    for row in integrity.itertuples(index=False):
        verify_hash(context.path(row.local_path), row.expected_sha256)
    for row in context.manifest["provenance_reports"]:
        verify_hash(context.root / "reports/ottawa/provenance" / row["filename"], row["sha256"])
    snapshots = context.manifest["raw_data"] + context.manifest["processed_data"]
    for row in snapshots:
        verify_hash(context.path(row["local_path"]), row["sha256"])
    return dict(integrity_entries=len(integrity), provenance_hashes=len(context.manifest["provenance_reports"]), overlapping_snapshot_entries=len(snapshots))


def _compare(actual, expected) -> float:
    left, right = np.asarray(actual, dtype=float), np.asarray(expected, dtype=float)
    np.testing.assert_allclose(left, right, rtol=RTOL, atol=ATOL, equal_nan=True)
    delta = np.abs(left-right)
    return float(np.nanmax(delta)) if np.isfinite(delta).any() else 0.0


def _verify_top_k(context, ranked, year, model_name):
    if year == context.config["development_validation_year"]:
        table = pd.read_csv(context.root / "reports/ottawa/extended_top_k_results.csv")
        table = table.rename(columns={"k": "top_k", "precision_macro": "precision_at_k", "recall_macro": "macro_recall_at_k", "recall_micro": "micro_recall_at_k"})
        label = "LogisticRegression_Optimized" if model_name == "model" else "HistoricalRisk_365d"
    else:
        prefix = "final_test_top_k" if year == context.config["independent_test_year"] else "stress_test_top_k"
        table = pd.read_csv(context.root / f"reports/ottawa/{prefix}_{year}.csv")
        label = "LogisticRegression_Calibrated" if model_name == "model" else "HistoricalRisk_365d"
    expected = table.loc[table["model"].eq(label)].sort_values("top_k")
    actual = evaluate_top_k(ranked, K_VALUES).sort_values("top_k")
    assert len(expected) == len(K_VALUES)
    for column in ["top_k", "coverage", "selected_observations", "captured_positives", "precision_at_k", "macro_recall_at_k", "micro_recall_at_k", "precision_lift"]:
        _compare(actual[column], expected[column])
    return actual


def verify_period(model: OfficialModel, year: int, dataset: pd.DataFrame | None = None, *, interpretation: bool = True, cohort_directory=None, reference: pd.DataFrame | None = None) -> dict:
    """Compare aligned identities, all prediction columns, daily orders and metrics."""
    context = model.context
    name = {context.config["development_validation_year"]: "extended", context.config["independent_test_year"]: "test", context.config["stress_test_year"]: "stress"}[year]
    source = load_dataset(context, name) if dataset is None else dataset
    data = source.loc[source["prediction_date"].dt.year.eq(year)].reset_index(drop=True)
    reference = (load_reference(context, year, cohort_directory=cohort_directory) if reference is None else reference).sort_values(KEYS[:2]).reset_index(drop=True)
    data = data.sort_values(KEYS[:2]).reset_index(drop=True)
    pd.testing.assert_frame_equal(data[KEYS+["target"]], reference[KEYS+["target"]], check_dtype=False)
    actual = predict(model, data)
    differences = {f"max_abs_difference_{name}": _compare(actual[name], reference[name]) for name in PREDICTIONS}
    cohort = load_cohort(context, directory=cohort_directory)
    ranked = rank_daily(actual.assign(target=data["target"]), cohort=cohort)
    expected_ranking = reference.sort_values(["prediction_date", "calibrated_probability", "intersection_id"], ascending=[True, False, True])
    pd.testing.assert_frame_equal(ranked[KEYS].reset_index(drop=True), expected_ranking[KEYS].reset_index(drop=True), check_dtype=False)
    for k in K_VALUES:
        chosen = select_top_k(ranked, k)
        expected_ids = expected_ranking.groupby("prediction_date").head(k)[KEYS].reset_index(drop=True)
        actual_ids = chosen.loc[chosen["selected_top_k"], KEYS].reset_index(drop=True)
        pd.testing.assert_frame_equal(actual_ids, expected_ids, check_dtype=False)
    top_k = _verify_top_k(context, ranked, year, "model")
    historical = rank_daily(data, method="historical", cohort=cohort)
    reference_history = reference["historical_risk"] if "historical_risk" in reference else data["collisions_365d"]
    _compare(historical.sort_values(KEYS[:2])["score"], reference_history)
    baseline_input = reference[KEYS+["target"]].assign(collisions_365d=reference_history.to_numpy())
    baseline_order = baseline_input.sort_values(["prediction_date", "collisions_365d", "intersection_id"], ascending=[True, False, True])
    pd.testing.assert_frame_equal(historical[KEYS].reset_index(drop=True), baseline_order[KEYS].reset_index(drop=True), check_dtype=False)
    _verify_top_k(context, historical, year, "historical")
    metrics = evaluate(data["target"], actual["calibrated_probability"], probabilities=actual["calibrated_probability"])
    scorecard = pd.read_csv(context.root / "reports/ottawa/final/final_model_scorecard.csv").set_index("evaluation_year").loc[year]
    metric_differences = {name: _compare(value, scorecard[name]) for name, value in metrics.items()}
    raw_metrics = evaluate(data["target"], actual["raw_probability"], probabilities=actual["raw_probability"])
    baseline_metrics = evaluate(data["target"], reference_history)
    development = year == context.config["development_validation_year"]
    metrics_filename = "calibration_metrics_2018.csv" if development else f'{"final_test" if year == context.config["independent_test_year"] else "stress_test"}_metrics_{year}.csv'
    metric_source = pd.read_csv(context.root / "reports/ottawa" / metrics_filename).set_index("model")
    for column in ["average_precision", "roc_auc", "mean_probability", "brier_score", "log_loss"]:
        _compare(raw_metrics[column], metric_source.loc["LogisticRegression_Raw", column])
    baseline_source = pd.read_csv(context.root / "reports/ottawa/final_model_family_comparison.csv").set_index("model") if development else metric_source
    for column in ["average_precision", "ap_lift", "roc_auc"]:
        _compare(baseline_metrics[column], baseline_source.loc["HistoricalRisk_365d", column])
    top20 = top_k.set_index("top_k").loc[context.config["default_top_k"]]
    mapping = {"coverage": "daily_coverage", "precision_at_k": "precision_at_20", "macro_recall_at_k": "macro_recall_at_20", "micro_recall_at_k": "micro_recall_at_20", "captured_positives": "captured_positives_at_20", "missed_positives": "missed_positives_at_20", "precision_lift": "precision_lift_at_20"}
    for actual_name, expected_name in mapping.items():
        _compare(top20[actual_name], scorecard[expected_name])
    reliability_input = actual.assign(target=data["target"])
    reliability = reliability_table(reliability_input, bin_column="raw_logit" if development else "calibrated_probability")
    filename = "calibration_reliability_2018.csv" if development else f'{"final_test" if year == context.config["independent_test_year"] else "stress_test"}_reliability_{year}.csv'
    saved = pd.read_csv(context.root / "reports/ottawa" / filename)
    for column in reliability.columns.drop("risk_bin"):
        _compare(reliability[column], saved[column])
    interpretation_result = None
    if interpretation:
        explained = contributions(model, data)
        interpretation_result = dict(max_abs_reconstruction_difference=_compare(explained["reconstructed_logit"], actual["raw_logit"]), **daily_invariance(model, data))
        assert interpretation_result["common_contributions_constant"]
        assert interpretation_result["exact_order_position_mismatches"] == 0
    return dict(year=year, observations=len(data), positives=int(data["target"].sum()), **differences, full_daily_ranking_equal=True, top_k_equal=list(K_VALUES), historical_baseline_equal=True, metrics_equal=True, raw_probability_metrics_equal=True, historical_ranking_metrics_equal=True, metric_max_abs_differences=metric_differences, reliability_bins_equal=True, interpretation=interpretation_result)


def verify_research(context: ResearchContext, *, include_retraining: bool = True, progress: Callable[[str], None] | None = None) -> dict:
    """Run full reference verification, returning aggregate evidence only; no writes."""
    emit = progress if progress is not None else lambda message: None
    hashes = verify_registered_files(context)
    model = load_official_model(context)
    years = [context.config[key] for key in ["development_validation_year", "independent_test_year", "stress_test_year"]]
    periods = []
    for year in years:
        emit(f"Verify loaded artifact: {year}")
        periods.append(verify_period(model, year))
    table = coefficients(model).set_index("transformed_feature").sort_index()
    saved = pd.read_csv(context.root / "reports/ottawa/error_analysis/final_model_coefficients.csv").set_index("transformed_feature").sort_index()
    for column in ["original_feature", "feature_group", "preprocessing_type"]:
        assert table[column].equals(saved[column])
    for column in ["coefficient", "calibrated_coefficient", "raw_odds_ratio", "calibrated_odds_ratio"]:
        _compare(table[column], saved[column])
    retrained_periods = []
    if include_retraining:
        emit("Fit fresh frozen 2017 classifier; restore calibration")
        fresh = retrain_official(model)
        for year in years:
            emit(f"Verify retrained classifier: {year}")
            retrained_periods.append(verify_period(fresh, year, interpretation=False))
    verify_registered_files(context)
    return dict(model_version=context.config["model_version"], registered_files=hashes, tolerances=dict(rtol=RTOL, atol=ATOL), periods=periods, unique_reference_observations=sum(p["observations"] for p in periods), coefficients_equal=True, retrained_periods=retrained_periods, retrained_reference_observations=sum(p["observations"] for p in retrained_periods), official_files_preserved=True)
