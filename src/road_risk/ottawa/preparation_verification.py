"""Generated/raw-to-processed equivalence, kept separate from original reports."""

from datetime import datetime, timezone
import json
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from .bootstrap_storage import atomic_json, read_generated, runtime_path, schema_columns
from .configuration import ContractError, ResearchContext, load_official_model, sha256
from .data import KEYS, load_cohort, load_dataset
from .evaluation import evaluate, evaluate_top_k
from .inference import predict
from .modeling import split_development
from .ranking import rank_daily
from .verification import verify_period


def reference_identities(context: ResearchContext) -> dict:
    registry = pd.read_csv(context.root/"reports/ottawa/provenance/integrity_verification.csv")
    paths = registry.loc[registry["component"].str.startswith("Reference predictions "), "local_path"]
    return {name: sha256(context.path(name)) if context.path(name).is_file() else None for name in paths}


def verification_recipe() -> str:
    from . import verification, inference, evaluation, ranking, data
    code = "".join(sha256(Path(module.__file__)) for module in [verification, inference, evaluation, ranking, data])
    return hashlib.sha256(code.encode()+Path(__file__).read_bytes()).hexdigest()


def cached_verification(context: ResearchContext) -> dict | None:
    """Reuse a complete proof only while outputs, model and reference inputs match."""
    manifest_path = runtime_path(context, "preparation/generated/ottawa/generated_manifest.json")
    report_path = runtime_path(context, "verification/app03_rebuild.json")
    if not manifest_path.is_file() or not report_path.is_file():
        return None
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "VERIFIED_EQUIVALENT" or manifest.get("verification_sha256") != sha256(report_path) or manifest.get("verified_artifact_sha256") != context.metadata["artifact_sha256"]:
        return None
    if sha256(context.artifact_path) != context.metadata["artifact_sha256"]:
        raise ContractError("Official model changed; no cached verification accepted")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    records = {Path(r["local_path"]).name: r for r in context.manifest["processed_data"]}
    if len(manifest.get("datasets", [])) != len(records) or {r.get("filename") for r in manifest["datasets"]} != set(records):
        return None
    folder = manifest_path.parent
    if any(not (folder/name).is_file() or sha256(folder/name) != r["sha256"] for name, r in records.items()):
        return None
    complete = report.get("observations_inferred") == 727938 and len(report.get("prediction_verification", [])) == 3
    return {**report, "verification_reused": True} if complete and report.get("verification_recipe_sha256") == verification_recipe() and report.get("reference_input_hashes") == reference_identities(context) else None


def compare_tables(actual: pd.DataFrame, expected: pd.DataFrame) -> dict:
    """Exact identities, order, missingness and integers; notebook float tolerances."""
    if actual.shape != expected.shape or actual.columns.tolist() != expected.columns.tolist():
        raise ContractError("Generated/reference table structure differs")
    differences = {}
    for column in expected:
        a, b = actual[column], expected[column]
        np.testing.assert_array_equal(a.isna(), b.isna())
        if pd.api.types.is_integer_dtype(b.dtype) or not pd.api.types.is_numeric_dtype(b.dtype):
            pd.testing.assert_series_equal(a, b, check_dtype=False, check_names=True)
        else:
            np.testing.assert_allclose(a.to_numpy(dtype=float), b.to_numpy(dtype=float), rtol=1e-12, atol=1e-12, equal_nan=True)
            delta = np.abs(a.to_numpy(dtype=float)-b.to_numpy(dtype=float))
            differences[column] = float(np.nanmax(delta)) if np.isfinite(delta).any() else 0.0
    return dict(rows=len(actual), columns=len(actual.columns), structure_equal=True, integer_and_identity_values_exact=True, missing_locations_equal=True, floating_max_abs_differences=differences, rtol=1e-12, atol=1e-12)


def verify_generated(context: ResearchContext, *, predictions: bool = True, progress=None) -> dict:
    """Verify generated copies and real inference; report unavailable row references."""
    emit = progress or (lambda message: None)
    folder = runtime_path(context, "preparation/generated/ottawa")
    path = folder/"generated_manifest.json"
    if not path.is_file():
        raise ContractError("Generated datasets absent; run --build first")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    records = {r["local_path"]: r for r in context.manifest["processed_data"]}
    if len(manifest.get("datasets", [])) != len(records) or {r.get("reference_path") for r in manifest["datasets"]} != set(records):
        raise ContractError("Generated manifest does not describe the five registered datasets")
    tables, datasets = {}, []
    cohort = load_cohort(context, directory=folder)
    for generated in manifest["datasets"]:
        record = records[generated["reference_path"]]
        if generated["filename"] != Path(record["local_path"]).name:
            raise ContractError("Generated manifest filename does not match registered dataset")
        candidate = folder/generated["filename"]
        if sha256(candidate) != generated["sha256"]:
            raise ContractError("Generated output changed after construction")
        table = read_generated(candidate)
        if len(table) != record["rows"] or table.columns.tolist() != schema_columns(context, record["local_path"]):
            raise ContractError("Generated dataset structure differs from registered schema")
        if set(table["intersection_id"]) != set(cohort):
            raise ContractError("Generated cohort membership differs")
        reference = context.path(record["local_path"])
        if reference.is_file():
            if sha256(reference) != record["sha256"]:
                raise ContractError("Existing official reference snapshot changed; no comparison against an untrusted replacement")
            compared = compare_tables(table, read_generated(reference))
            comparison = "LOCAL_REFERENCE_TABLE"
        elif generated["sha256"] == record["sha256"]:
            compared = dict(rows=len(table), columns=len(table.columns), structure_equal=True, semantic_identity_implied_by_registered_byte_identity=True)
            comparison = "REGISTERED_BYTE_IDENTITY_REFERENCE_FILE_ABSENT"
        else:
            raise ContractError("Reference snapshot absent and generated hash differs; semantic equivalence cannot be certified")
        if "prediction_date" in table:
            # Core loader validates target, features, horizon and complete days.
            table = load_dataset(context, generated["filename"], directory=folder)
        tables[generated["filename"]] = table
        datasets.append(dict(dataset=generated["filename"], expected_rows=record["rows"], actual_rows=len(table), schema_status="MATCH", actual_sha256=generated["sha256"], expected_sha256=record["sha256"], byte_identity=generated["sha256"]==record["sha256"], comparison_method=comparison, semantic_comparison=compared))
    extended = tables[context.config["dataset"]]
    split = split_development(extended, context)
    expected_training = context.metadata["training"]
    if len(split.training) != expected_training["observations"] or int(split.training["target"].sum()) != expected_training["positive_observations"]:
        raise ContractError("Rebuilt official training split differs")
    results = []
    if predictions:
        model = load_official_model(context)
        aliases = {context.config["development_validation_year"]: context.config["dataset"], context.config["independent_test_year"]: "ottawa_test_2019.csv", context.config["stress_test_year"]: "ottawa_stress_2020.csv"}
        for year, filename in aliases.items():
            emit(f"Verify real inference on generated dataset: {year}")
            reference = context.root/"reports/ottawa"/{2018:"calibrated_predictions_2018.csv",2019:"final_test_predictions_2019.csv",2020:"stress_test_predictions_2020.csv"}[year]
            if reference.is_file():
                result = verify_period(model, year, tables[filename], interpretation=False)
                result.update(reference_rows_compared=result["observations"], reference_prediction_status="VERIFIED_EQUIVALENT")
            else:
                data = tables[filename]
                data = data.loc[data["prediction_date"].dt.year.eq(year)].reset_index(drop=True)
                output = predict(model, data)
                metrics = evaluate(data["target"], output["calibrated_probability"], probabilities=output["calibrated_probability"])
                scorecard = pd.read_csv(context.root/"reports/ottawa/final/final_model_scorecard.csv").set_index("evaluation_year").loc[year]
                for key, value in metrics.items():
                    np.testing.assert_allclose(value, scorecard[key], rtol=1e-9, atol=1e-10)
                ranked = rank_daily(output.assign(target=data["target"]), cohort=cohort)
                top_k = evaluate_top_k(ranked)
                result = dict(year=year, observations=len(data), reference_rows_compared=0, reference_prediction_status="MISSING_REFERENCE_PREDICTIONS", real_inference_performed=True, tracked_scorecard_metrics_equal=True, top_k_counts_valid=top_k["selected_observations"].tolist(), daily_reference_ranking_comparison="NOT_AVAILABLE")
            results.append(result)
    summary = dict(verified_at=datetime.now(timezone.utc).isoformat(), status="VERIFIED_EQUIVALENT", raw_to_processed_rebuild=True, datasets=datasets, training_rows=len(split.training), training_positives=int(split.training["target"].sum()), development_rows=len(split.development), boundary_gap_rows=len(split.boundary_gap), prediction_verification=results, reference_observations_compared=sum(r["reference_rows_compared"] for r in results), observations_inferred=sum(r["observations"] for r in results), reference_input_hashes=reference_identities(context), official_model_sha256=context.metadata["artifact_sha256"])
    summary["verification_recipe_sha256"] = verification_recipe()
    atomic_json(runtime_path(context, "verification/app03_rebuild.json"), summary)
    manifest.update(status="VERIFIED_EQUIVALENT", verification_report=".runtime/verification/app03_rebuild.json", verification_sha256=sha256(runtime_path(context, "verification/app03_rebuild.json")), verified_artifact_sha256=context.metadata["artifact_sha256"])
    atomic_json(path, manifest)
    return summary
