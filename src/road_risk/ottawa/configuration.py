"""Read trusted repository contracts before deserializing the official artifact."""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


class ContractError(ValueError):
    """An input violates the recorded Ottawa contract."""


class IntegrityError(ContractError):
    """A file does not match its registered identity."""


class EnvironmentMismatch(ContractError):
    """The serialized model requires another library version."""


def sha256(path: Path) -> str:
    """Hash exact bytes; never repair or regenerate a reference."""
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_hash(path: Path, expected: str) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"Required local snapshot missing: {path.name}")
    actual = sha256(path)
    if actual != expected:
        raise IntegrityError(f"SHA-256 mismatch for {path.name}: expected {expected}, got {actual}")


def _read_json(path: Path) -> dict:
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise ContractError(f"Cannot read repository contract: {path.name}") from exc
    if not isinstance(result, dict):
        raise ContractError(f"Expected a JSON object: {path.name}")
    return result


@dataclass(frozen=True)
class ResearchContext:
    """Explicit repository inputs; callers must trust the repository itself."""

    root: Path
    config: dict
    metadata: dict
    environment: dict
    manifest: dict
    feature_registry: pd.DataFrame

    @property
    def features(self) -> tuple[str, ...]:
        return tuple(self.config["features"])

    @property
    def cohort_size(self) -> int:
        return self.config["cohort_size"]

    @property
    def artifact_path(self) -> Path:
        return self.root / "artifacts/ottawa" / self.metadata["artifact_file"]

    def path(self, relative: str) -> Path:
        """Resolve recorded Windows/POSIX relative paths within this repository."""
        path = (self.root / relative.replace("\\", "/")).resolve()
        if not path.is_relative_to(self.root):
            raise ContractError("Recorded path escapes the repository")
        return path


@dataclass(frozen=True)
class OfficialModel:
    """A verified official pipeline or a separately retrained frozen classifier."""

    context: ResearchContext
    pipeline: Pipeline
    calibration: dict
    origin: str = "official_artifact"


def load_context(root: Path | None = None) -> ResearchContext:
    """Read configuration/metadata/manifests; do not deserialize any model.

    A root override denotes another *trusted checkout*, not uploaded metadata.
    Checksums identify expected bytes and do not authenticate an untrusted repo.
    """
    root = Path(root).resolve() if root is not None else Path(__file__).resolve().parents[3]
    config = _read_json(root / "configs/ottawa/frozen_model_config_v2.json")
    version = config.get("model_version")
    if not isinstance(version, str) or not version or Path(version).name != version or "\\" in version:
        raise ContractError("Invalid model_version in frozen configuration")
    metadata = _read_json(root / f"artifacts/ottawa/{version}_metadata.json")
    environment = _read_json(root / "configs/ottawa/environment_v2.json")
    manifest = _read_json(root / "configs/ottawa/data_manifest_v2.json")
    registry_path = root / "reports/ottawa/provenance/final_feature_registry.csv"
    registry = pd.read_csv(registry_path)
    context = ResearchContext(root, config, metadata, environment, manifest, registry)
    try:
        verify_hash(root / "configs/ottawa/frozen_model_config_v2.json", metadata["source_config_sha256"])
        verify_hash(root / environment["requirements_file"], environment["requirements_sha256"])
        verify_hash(root / environment["dependency_lock_file"], environment["dependency_lock_sha256"])
        registry_hash = next(r["sha256"] for r in manifest["provenance_reports"] if r["filename"] == registry_path.name)
        verify_hash(registry_path, registry_hash)
        validate_context(context)
    except (KeyError, StopIteration, TypeError) as exc:
        raise ContractError("Incomplete Ottawa configuration/metadata contract") from exc
    return context


def validate_context(context: ResearchContext) -> None:
    """Cross-check the ordered feature, temporal, calibration and output contracts."""
    c, m, e, d = context.config, context.metadata, context.environment, context.manifest
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ContractError(message)
    require(c["model_version"] == m["model_version"] == e["model_version"] == d["model_version"], "Model identities disagree")
    require(c["estimator"] == "LogisticRegression" and m["artifact_format_version"] == 1, "Unsupported official model format")
    require(m["artifact_file"] == f'{c["model_version"]}.joblib', "Unexpected official artifact path")
    require(c["features"] == m["features"] == context.feature_registry["feature_name"].tolist(), "Ordered feature contracts disagree")
    require(len(set(c["features"])) == c["n_features"] == m["feature_count"], "Invalid feature count")
    partitions = sum((c[name] for name in ["numerical_features", "categorical_features", "binary_features"]), [])
    require(len(partitions) == len(set(partitions)) and set(partitions) == set(c["features"]), "Invalid preprocessing feature partitions")
    require(context.feature_registry["feature_group"].isin(["Calendar", "Collision History", "Traffic", "Weather"]).all(), "Unknown feature group")
    require(c["hyperparameters"] == m["hyperparameters"], "Classifier parameters disagree")
    require(e["artifact_sha256"] == m["artifact_sha256"] and e["configuration_sha256"] == m["source_config_sha256"], "Fingerprint declarations disagree")
    require(c["cohort_size"] == m["prediction"]["cohort_size"] == d["scope"]["cohort_size"], "Cohort sizes disagree")
    require(c["prediction_horizon_days"] == m["prediction"]["prediction_horizon_days"] == d["scope"]["prediction_horizon_days"] == 1, "Unsupported prediction horizon")
    require(m["prediction"]["positive_class"] == 1 and c["target"] == m["prediction"]["target"], "Invalid positive-class/target contract")
    require(c["training_year"] == m["training"]["training_year"] == d["scope"]["training_year"], "Training years disagree")
    for key in ["method", "input", "slope", "intercept", "calibration_year"]:
        require(c["calibration"][key] == m["calibration"][key], f"Calibration {key} disagrees")
    require(c["calibration"]["method"] == "sigmoid" and c["calibration"]["input"] == "raw_logit", "Unsupported calibration")
    require(np.isfinite([c["calibration"]["slope"], c["calibration"]["intercept"]]).all() and c["calibration"]["slope"] > 0, "Invalid calibration parameters")
    require(c["calibration_year"] == c["calibration"]["calibration_year"] == d["scope"]["development_calibration_year"] == c["development_validation_year"], "Calibration/development years disagree")
    for key in ["independent_test_year", "stress_test_year"]:
        require(c[key] == d["scope"][key], f"{key} disagrees")
    require(len(m["transformed_features"]) == m["transformed_feature_count"], "Transformed feature count disagrees")


def validate_artifact(artifact: Any, context: ResearchContext) -> OfficialModel:
    """Validate already-deserialized trusted content; not an unpickling sandbox."""
    validate_context(context)
    if not isinstance(artifact, dict):
        raise ContractError("Unsupported artifact structure: expected dictionary")
    c, m = context.config, context.metadata
    for key in ["artifact_format_version", "model_version", "features", "transformed_features", "calibration", "prediction", "training", "source_config_sha256"]:
        if artifact.get(key) != m.get(key):
            raise ContractError(f"Artifact/metadata mismatch: {key}")
    pipeline = artifact.get("pipeline")
    if not isinstance(pipeline, Pipeline) or list(pipeline.named_steps) != ["preprocessor", "classifier"]:
        raise ContractError("Unsupported official pipeline structure")
    pre, classifier = pipeline["preprocessor"], pipeline["classifier"]
    if not isinstance(pre, ColumnTransformer) or not isinstance(classifier, LogisticRegression):
        raise ContractError("Unsupported official estimator types")
    if not hasattr(classifier, "coef_") or not hasattr(pre, "transformers_"):
        raise ContractError("Official pipeline is not fitted")
    if not np.array_equal(classifier.classes_, [0, m["prediction"]["positive_class"]]):
        raise ContractError("Unexpected classifier class order")
    if pre.get_feature_names_out().tolist() != m["transformed_features"] or list(pipeline.feature_names_in_) != c["features"]:
        raise ContractError("Fitted preprocessing feature order disagrees")
    if classifier.get_params() != c["hyperparameters"]:
        raise ContractError("Fitted classifier parameters disagree")
    if classifier.coef_.shape != (1, m["transformed_feature_count"]) or not np.isfinite(classifier.coef_).all():
        raise ContractError("Invalid fitted coefficients")
    return OfficialModel(context, pipeline, dict(artifact["calibration"]))


def load_official_model(context: ResearchContext) -> OfficialModel:
    """Load only the recorded trusted artifact after hashes/version checks."""
    validate_context(context)
    verify_hash(context.artifact_path, context.metadata["artifact_sha256"])
    verify_hash(context.root / "configs/ottawa/frozen_model_config_v2.json", context.metadata["source_config_sha256"])
    expected = context.metadata["environment"]["scikit_learn"]
    if sklearn.__version__ != expected or expected != context.config["calibration"]["sklearn_version"]:
        raise EnvironmentMismatch(f"Official artifact requires scikit-learn {expected}; installed {sklearn.__version__}")
    try:
        artifact = joblib.load(context.artifact_path)
    except Exception as exc:
        raise ContractError("Trusted artifact could not be loaded; no replacement was trained") from exc
    return validate_artifact(artifact, context)
