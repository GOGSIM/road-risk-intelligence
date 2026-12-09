"""Workflow-specific local data readiness; reporting never acquires or builds data."""

from pathlib import Path
import subprocess

import pandas as pd

from .acquisition import load_sources
from .bootstrap_storage import inspect_snapshot, runtime_path, prepared_runtime
from .configuration import ContractError, ResearchContext, sha256, verify_hash
from .data import load_cohort, load_dataset
from .geography import geography_status


def load_prepared(context: ResearchContext, name: str, *, runtime_directory=None):
    """Use official files when present; otherwise read exact-hash generated copies.

    A bad existing reference is never silently masked by a generated fallback.
    Core loaders still enforce original hashes/schema/cohort on both locations.
    """
    aliases = {"development": "Original development dataset", "extended": "Extended development dataset", "test": "Independent test dataset", "stress": "Temporal stress dataset", "cohort": "Fixed historical cohort"}
    matches = [r for r in context.manifest["processed_data"] if r["dataset_role"] == aliases.get(name) or Path(r["local_path"]).name == name]
    if len(matches) != 1:
        raise ContractError(f"Unknown prepared dataset: {name}")
    record = matches[0]
    directory = None if context.path(record["local_path"]).exists() else prepared_runtime(context, runtime_directory)/"preparation/generated/ottawa"
    if record["dataset_role"] == "Fixed historical cohort":
        return load_cohort(context, directory=directory)
    cohort_record = next(r for r in context.manifest["processed_data"] if r["dataset_role"] == "Fixed historical cohort")
    cohort_directory = None if context.path(cohort_record["local_path"]).exists() else prepared_runtime(context, runtime_directory)/"preparation/generated/ottawa"
    return load_dataset(context, name, directory=directory, cohort_directory=cohort_directory)


def _workflow(required: list[dict], *, scope: str) -> dict:
    reasons = [dict(dataset=r["local_path"], status=r["status"], next_action=r.get("next_action")) for r in required if r["status"] != "READY"]
    return dict(status="READY" if not reasons else "PREPARATION_REQUIRED", scope=scope, required_datasets=[r["local_path"] for r in required], reasons=reasons)


def resource_statuses(context: ResearchContext, paths: list[str]) -> list[dict]:
    """Check report identities rather than equating existence with readiness."""
    registry = context.root / "reports/ottawa/provenance/integrity_verification.csv"
    record = next(r for r in context.manifest["provenance_reports"] if r["filename"] == registry.name)
    verify_hash(registry, record["sha256"])
    table = pd.read_csv(registry).drop_duplicates("local_path").set_index("local_path")
    results = []
    for name in paths:
        path = context.path(name)
        if name in table.index:
            expected = table.loc[name, "expected_sha256"]
            authority = "Ottawa integrity registry"
        else:
            # Some pre-existing aggregate reports were not in notebook 31's
            # integrity table. APP-01 recorded their bytes before extraction.
            audit = pd.read_csv(context.root/"docs/audit/app01_fingerprints.csv").set_index("path")
            expected = audit.loc[name, "before_sha256"]
            authority = "APP-01 preserved research inventory"
        actual = sha256(path) if path.is_file() else None
        results.append(dict(local_path=name, status="MISSING" if actual is None else "READY" if actual == expected else "HASH_MISMATCH", expected_sha256=expected, actual_sha256=actual, fingerprint_authority=authority, next_action=None if actual == expected else "Restore the registered report/artifact without changing expected hashes"))
    return results


def data_readiness(context: ResearchContext, *, runtime_directory=None) -> dict:
    """Separate inference, analytics, training, reproduction and geographic readiness."""
    sources = load_sources(context)
    raw, processed = [], []
    try:
        tracked = set(subprocess.check_output(["git", "ls-files"], cwd=context.root, text=True, stderr=subprocess.DEVNULL).splitlines())
        head = set(subprocess.check_output(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=context.root, text=True, stderr=subprocess.DEVNULL).splitlines())
    except (OSError, subprocess.CalledProcessError):
        tracked, head = set(), set()
    for record in context.manifest["raw_data"]:
        status = inspect_snapshot(context, record)
        source = sources[record["source_id"]]
        raw.append({**status, "dataset_id": source["source_id"], "provider": source["provider"], "coverage": source["coverage"], "source_url": source["source_url"], "download_url": source.get("download_url"), "acquisition_method": source["method"], "source_availability": source["source_availability"], "licence_status": source["licence_status"], "licence_url": source["licence_url"], "redistribution_status": source["redistribution_status"], "attribution": source["attribution"], "git_tracked": record["local_path"] in tracked, "available_in_git_head": record["local_path"] in head, "required_workflows": ["full_research_reproduction_inputs", "raw_to_processed_reconstruction"]})
    for record in context.manifest["processed_data"]:
        status = inspect_snapshot(context, record)
        generated = None
        if status["status"] == "MISSING":
            path = prepared_runtime(context, runtime_directory)/"preparation/generated/ottawa"/Path(record["local_path"]).name
            generated = inspect_snapshot(context, record, path)
            if generated["status"] == "READY":
                status = {**generated, "resolved_path": path.relative_to(context.root).as_posix(), "resolution": "EXACT_HASH_GENERATED_COPY"}
        role = record["dataset_role"]
        workflows = ["full_research_reproduction_inputs"]
        if role in {"Fixed historical cohort", "Independent test dataset", "Temporal stress dataset"}:
            workflows.append("official_inference")
        if role in {"Fixed historical cohort", "Extended development dataset"}:
            workflows.extend(["official_retraining", "custom_experiments"])
        processed.append({**status, "dataset_id": Path(record["local_path"]).stem, "dataset_role": role, "generated_candidate": generated, "licence_status": "DERIVED_DATA_REVIEW_REQUIRED", "redistribution_status": "REVIEW_REQUIRED", "git_tracked": record["local_path"] in tracked, "available_in_git_head": record["local_path"] in head, "required_workflows": workflows})
    roles = {r["dataset_role"]: r for r in processed}
    cohort, extended = roles["Fixed historical cohort"], roles["Extended development dataset"]
    report_paths = ["reports/ottawa/final/final_model_scorecard.csv", "reports/ottawa/error_analysis/final_model_coefficients.csv", "reports/ottawa/calibration_reliability_2018.csv", "reports/ottawa/final_test_reliability_2019.csv", "reports/ottawa/stress_test_reliability_2020.csv"]
    reports = resource_statuses(context, report_paths)
    references = ["reports/ottawa/calibrated_predictions_2018.csv", "reports/ottawa/final_test_predictions_2019.csv", "reports/ottawa/stress_test_predictions_2020.csv"]
    reference_status = resource_statuses(context, references)
    artifact = resource_statuses(context, [context.artifact_path.relative_to(context.root).as_posix()])[0]
    geo = geography_status(context, runtime_directory=runtime_directory)
    workflows = {
        "official_inference_2019": _workflow([cohort, roles["Independent test dataset"]], scope="Data prerequisites for the frozen 2019 replay; artifact status reported separately"),
        "official_inference_2020": _workflow([cohort, roles["Temporal stress dataset"]], scope="Data prerequisites for frozen 2020 replay"),
        "model_lab_analytics": {**_workflow(reports, scope="Existing aggregate metrics, coefficient and reliability reports; no raw datasets required"), "report_statuses": reports, "full_prediction_curves": "READY" if all(r["status"] == "READY" for r in reference_status) else "REFERENCE_PREDICTIONS_NOT_READY", "reference_prediction_statuses": reference_status},
        "official_retraining": _workflow([cohort, extended], scope="Original classifier-training/calibration data prerequisites"),
        "custom_experiments": _workflow([cohort, extended], scope="2017/2018 development inputs; no holdout tuning"),
        "full_research_reproduction_inputs": _workflow(raw, scope="Raw input prerequisites only; full calibration/report reproduction orchestration is outside APP-03"),
        "geographic_visualization": geo,
    }
    return dict(raw_datasets=raw, processed_datasets=processed, workflows=workflows, geography=geo, model_artifact_available=artifact["status"] == "READY", model_artifact=artifact, publication_note="Local technical readiness does not grant redistribution rights; datasets/geography remain ignored")
