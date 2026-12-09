"""Frozen retraining and controlled development training; all results stay in memory."""

from collections.abc import Sequence
from dataclasses import dataclass
from importlib.metadata import version
import hashlib
from numbers import Integral, Real
import platform
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from .configuration import ContractError, OfficialModel, ResearchContext
from .data import load_cohort, load_dataset, validate_dataset
from .evaluation import evaluate, evaluate_top_k
from .ranking import rank_daily


@dataclass(frozen=True)
class DevelopmentSplit:
    training: pd.DataFrame
    development: pd.DataFrame
    boundary_gap: pd.DataFrame


@dataclass(frozen=True)
class TrainingResult:
    pipeline: Pipeline
    family: str
    features: tuple[str, ...]
    parameters: dict
    training_seconds: float
    development_metrics: dict
    top_k_metrics: pd.DataFrame
    temporal_cv: pd.DataFrame | None
    reproducibility: dict
    probability_kind: str = "raw"


def split_development(table: pd.DataFrame, context: ResearchContext) -> DevelopmentSplit:
    """Notebook 23 split, including the excluded next-year target boundary gap."""
    validate_dataset(table, require_target=True)
    first = pd.Timestamp(year=context.config["training_year"], month=1, day=1)
    boundary = pd.Timestamp(year=context.config["development_validation_year"], month=1, day=1)
    end = pd.Timestamp(year=context.config["development_validation_year"] + 1, month=1, day=1)
    if not table["prediction_date"].ge(first).all() or not table["target_date"].lt(end).all():
        raise ContractError("Training/model selection accepts only original 2017/2018 development observations; 2019/2020 are holdouts")
    train_mask = table["target_date"].lt(boundary)
    development_mask = table["prediction_date"].ge(boundary)
    training = table.loc[train_mask].copy()
    development = table.loc[development_mask].copy()
    gap = table.loc[~(train_mask | development_mask)].copy()
    if training.empty or development.empty:
        raise ContractError("Both training and development observations are required")
    return DevelopmentSplit(training, development, gap)


def temporal_folds(training: pd.DataFrame, context: ResearchContext) -> list[tuple[np.ndarray, np.ndarray]]:
    """Three notebook 21/23 expanding windows, positional indices within training.

    Validation prediction starts July/Sep/Nov 1; target is strictly before the
    following Sep/Nov/Jan 1. Training target is strictly before validation start.
    """
    validate_dataset(training, require_target=True)
    year = context.config["training_year"]
    if not training["prediction_date"].dt.year.eq(year).all() or not training["target_date"].dt.year.eq(year).all():
        raise ContractError("Temporal CV is restricted to training-year observations")
    folds = []
    for month in (7, 9, 11):
        start = pd.Timestamp(year=year, month=month, day=1)
        end = pd.Timestamp(year=year, month=month + 2, day=1) if month < 11 else pd.Timestamp(year=year + 1, month=1, day=1)
        train = np.flatnonzero(training["target_date"].lt(start).to_numpy())
        val = np.flatnonzero((training["prediction_date"].ge(start) & training["target_date"].lt(end)).to_numpy())
        if not len(train) or not len(val):
            raise ContractError("Insufficient training dates for all three temporal folds")
        if training.iloc[train]["target_date"].max() >= training.iloc[val]["prediction_date"].min():
            raise ContractError("Temporal fold target leakage")
        for indices in (train, val):
            if training.iloc[indices]["target"].nunique() != 2:
                raise ContractError("Each temporal fold requires both target classes")
        folds.append((train, val))
    return folds


def feature_selection(context: ResearchContext, groups: Sequence[str] | None = None) -> tuple[str, ...]:
    """Select existing groups in frozen order; nonlinear terms need their base group."""
    base = {"Calendar", "Collision History", "Traffic", "Weather"}
    groups = tuple(groups) if groups is not None else (*sorted(base), "Nonlinear Transformations")
    if len(set(groups)) != len(groups) or not groups or not set(groups).issubset(base | {"Nonlinear Transformations"}):
        raise ContractError("Invalid or empty feature groups")
    selected = set(groups)
    if "Nonlinear Transformations" in selected and not selected.intersection({"Traffic", "Collision History"}):
        raise ContractError("Nonlinear transformations require Traffic or Collision History")
    mapping = context.feature_registry.set_index("feature_name")["feature_group"].to_dict()
    features = tuple(f for f in context.features if mapping[f] in selected and (not f.startswith("log_") or "Nonlinear Transformations" in selected))
    if not features:
        raise ContractError("Cannot train with an empty feature set")
    return features


def _parameters(family: str, supplied: dict) -> dict:
    allowed = {
        "logistic_regression": {"C", "class_weight", "max_iter"},
        "decision_tree": {"max_depth", "min_samples_leaf", "class_weight"},
        "random_forest": {"n_estimators", "max_depth", "min_samples_leaf", "class_weight"},
        "hist_gradient_boosting": {"learning_rate", "max_iter", "max_leaf_nodes", "l2_regularization"},
    }
    if family not in allowed or not isinstance(supplied, dict) or set(supplied) - allowed[family]:
        raise ContractError("Unknown model family or unsupported hyperparameters")
    for key, value in supplied.items():
        if key == "class_weight":
            choices = (None, "balanced", "balanced_subsample") if family == "random_forest" else (None, "balanced")
            if value not in choices:
                raise ContractError("Unsupported class_weight")
        elif key == "max_depth" and value is None:
            continue
        elif key in {"C", "learning_rate", "l2_regularization"}:
            minimum = 0 if key == "l2_regularization" else np.nextafter(0.0, 1.0)
            maximum = {"C": 1e6, "learning_rate": 1.0, "l2_regularization": 1e6}[key]
            if isinstance(value, bool) or not isinstance(value, Real) or not np.isfinite(value) or not minimum <= value <= maximum:
                raise ContractError(f"Invalid bounded hyperparameter: {key}")
        else:
            maximum = {"n_estimators": 1000, "max_depth": 50, "min_samples_leaf": 100000, "max_iter": 5000 if family == "logistic_regression" else 1000, "max_leaf_nodes": 255}[key]
            minimum = 2 if key == "max_leaf_nodes" else 1
            if isinstance(value, bool) or not isinstance(value, Integral) or not minimum <= value <= maximum:
                raise ContractError(f"Invalid bounded integer hyperparameter: {key}")
    return dict(supplied)


def build_pipeline(context: ResearchContext, family: str, features: Sequence[str], parameters: dict | None = None) -> Pipeline:
    """Notebook 23 preprocessing with allowlisted estimator families/parameters.

    LR scales numerical features; trees impute without scaling. HGB forces dense
    one-hot output and disables early stopping as in the research. No fitted state.
    """
    parameters = _parameters(family, {} if parameters is None else parameters)
    if not features or len(set(features)) != len(features) or tuple(features) != tuple(f for f in context.features if f in features):
        raise ContractError("Features must be a nonempty ordered subset of the frozen contract")
    seed = context.config["random_state"]
    if family == "logistic_regression":
        defaults = dict(context.config["hyperparameters"])
        defaults.update(parameters)
        classifier = LogisticRegression(**defaults)
    elif family == "decision_tree":
        classifier = DecisionTreeClassifier(**({"max_depth": 5, "min_samples_leaf": 100, "class_weight": "balanced"} | parameters), random_state=seed)
    elif family == "random_forest":
        classifier = RandomForestClassifier(**({"n_estimators": 150, "max_depth": 8, "min_samples_leaf": 100, "max_features": "sqrt", "bootstrap": True, "class_weight": None} | parameters), random_state=seed, n_jobs=1)
    else:
        classifier = HistGradientBoostingClassifier(**({"learning_rate": .05, "max_iter": 150, "max_leaf_nodes": 3, "min_samples_leaf": 50, "l2_regularization": 1.0, "early_stopping": False} | parameters), random_state=seed)
    transformers = []
    for group, columns in [("numerical", context.config["numerical_features"]), ("categorical", context.config["categorical_features"]), ("binary", context.config["binary_features"])]:
        chosen = [f for f in columns if f in features]
        if not chosen:
            continue
        if group == "numerical":
            transform = Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]) if family == "logistic_regression" else SimpleImputer(strategy="median")
        elif group == "categorical":
            transform = Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("encoder", OneHotEncoder(handle_unknown="ignore"))])
        else:
            transform = SimpleImputer(strategy="most_frequent")
        transformers.append((group, transform, chosen))
    preprocessor = ColumnTransformer(transformers, remainder="drop", sparse_threshold=0 if family == "hist_gradient_boosting" else .3)
    return Pipeline([("preprocessor", preprocessor), ("classifier", classifier)])


def temporal_cross_validate(pipeline: Pipeline, training: pd.DataFrame, features: Sequence[str], context: ResearchContext) -> pd.DataFrame:
    """Clone and fit preprocessing inside every fold, sequentially without holdouts."""
    folds = temporal_folds(training, context)
    validate_dataset(training, features, require_target=True)
    scores = cross_validate(pipeline, training[list(features)], training["target"], cv=folds, scoring={"ap": "average_precision", "roc_auc": "roc_auc"}, return_train_score=True, n_jobs=1, error_score="raise")
    records = []
    for index, (train, val) in enumerate(folds):
        records.append(dict(fold=index+1, training_rows=len(train), validation_rows=len(val), training_target_end=training.iloc[train]["target_date"].max(), validation_prediction_start=training.iloc[val]["prediction_date"].min(), validation_target_end=training.iloc[val]["target_date"].max(), **{key: float(value[index]) for key, value in scores.items()}))
    return pd.DataFrame(records)


def retrain_official(model: OfficialModel, dataset: pd.DataFrame | None = None, *, cohort_directory=None, progress=None) -> OfficialModel:
    """Fit a fresh frozen classifier on 2017; restore, never refit, calibration."""
    context = model.context
    dataset = load_dataset(context, "extended") if dataset is None else dataset
    validate_dataset(dataset, context.features, cohort=load_cohort(context) if cohort_directory is None else load_cohort(context, directory=cohort_directory), require_target=True, complete_days=True)
    split = split_development(dataset, context)
    expected = context.metadata["training"]
    if len(split.training) != expected["observations"] or int(split.training["target"].sum()) != expected["positive_observations"]:
        raise ContractError("Official training observations/positives disagree with metadata")
    emit = progress if progress is not None else lambda stage: None
    emit("BUILD_FRESH_PIPELINE")
    candidate = clone(model.pipeline)
    if hasattr(candidate["classifier"], "coef_") or hasattr(candidate["preprocessor"], "transformers_"):
        raise ContractError("Clone unexpectedly contains fitted state")
    emit("FIT_FROZEN_CLASSIFIER")
    candidate.fit(split.training[list(context.features)], split.training["target"])
    emit("RESTORE_FROZEN_CALIBRATION")
    return OfficialModel(context, candidate, dict(model.calibration), origin="retrained_frozen_classifier")


def train_custom(context: ResearchContext, dataset: pd.DataFrame, family: str, *, parameters: dict | None = None, groups: Sequence[str] | None = None, temporal_cv: bool = False, cohort_directory=None, progress=None) -> TrainingResult:
    """Return a raw-probability development experiment; never persist or calibrate it."""
    features = feature_selection(context, groups)
    validate_dataset(dataset, features, cohort=load_cohort(context) if cohort_directory is None else load_cohort(context, directory=cohort_directory), require_target=True)
    split = split_development(dataset, context)
    if split.training["target"].nunique() != 2:
        raise ContractError("Classifier training requires both target classes")
    pipeline = build_pipeline(context, family, features, parameters)
    emit = progress if progress is not None else lambda stage: None
    emit("TEMPORAL_CV" if temporal_cv else "BUILD_FRESH_PIPELINE")
    cv = temporal_cross_validate(pipeline, split.training, features, context) if temporal_cv else None
    emit("FIT_CUSTOM_CLASSIFIER")
    start = perf_counter()
    pipeline.fit(split.training[list(features)], split.training["target"])
    seconds = perf_counter() - start
    emit("EVALUATE_DEVELOPMENT")
    probabilities = pipeline.predict_proba(split.development[list(features)])[:, 1]
    metrics = evaluate(split.development["target"], probabilities, probabilities=probabilities)
    ranking_input = split.development[["intersection_id", "prediction_date", "target_date", "target"]].copy()
    ranking_input["raw_probability"] = probabilities
    ranked = rank_daily(ranking_input, probability_kind="raw")
    size = int(ranked.groupby("prediction_date").size().min())
    k_values = [k for k in (5, 10, 20, 50, 100) if k <= size] or [size]
    top_k = evaluate_top_k(ranked, k_values)
    environment = {name: version(name) for name in ["scikit-learn", "numpy", "pandas", "scipy", "joblib"]}
    identity_columns = ["intersection_id", "prediction_date", "target_date", *features, "target"]
    table_hash = hashlib.sha256(dataset[identity_columns].to_csv(index=False, lineterminator="\n").encode("utf-8")).hexdigest()
    metadata = dict(random_seed=context.config["random_state"], training_year=context.config["training_year"], development_year=context.config["development_validation_year"], training_observations=len(split.training), development_observations=len(split.development), excluded_boundary_observations=len(split.boundary_gap), input_table_sha256=table_hash, input_fingerprint_format="ordered selected columns, CSV UTF-8 LF, no index; not a registered source-file hash", python=platform.python_version(), library_versions=environment)
    return TrainingResult(pipeline, family, features, pipeline["classifier"].get_params(), seconds, metrics, top_k, cv, metadata)
