"""English, finite JSON contracts for historical replay; no training API."""
from datetime import date
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator

Period = Literal[2019, 2020]
EvaluationPeriod = Literal[2018, 2019, 2020]
Method = Literal["model", "historical"]
TopK = Literal[5, 10, 20, 50, 100]
Identifier = Annotated[str, Field(pattern=r"^[0-9]{7}$")]
PredictionId = Annotated[str, Field(pattern=r"^p_[0-9a-f]{32}$")]
Scalar = str | int | float | bool | None


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ErrorResponse(Contract):
    code: str
    message: str
    details: dict[str, JsonValue] = Field(default_factory=dict)
    next_action: str


class Health(Contract):
    status: Literal["alive"] = "alive"
    application_version: str = "1.0"


class SnapshotStatus(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    local_path: str
    status: Literal["READY", "MISSING", "HASH_MISMATCH", "SCHEMA_MISMATCH"]
    expected_sha256: str | None = None
    actual_sha256: str | None = None
    next_action: str | None = None


class WorkflowStatus(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    status: Literal["READY", "MISSING", "HASH_MISMATCH", "SCHEMA_MISMATCH", "PREPARATION_REQUIRED"]
    scope: str | None = None
    next_action: str | None = None


class Readiness(Contract):
    raw_datasets: list[SnapshotStatus]
    processed_datasets: list[SnapshotStatus]
    workflows: dict[str, WorkflowStatus]
    geography: WorkflowStatus
    model_artifact_available: bool
    model_artifact: SnapshotStatus
    publication_note: str


class Status(Contract):
    application_version: str = "1.0"
    model_version: str | None
    mode: Literal["historical"] = "historical"
    readiness: Readiness | None
    model_load_state: Literal["NOT_LOADED", "LOADED", "UNAVAILABLE"]
    reasons: list[ErrorResponse] = Field(default_factory=list)
    storage: dict[str, str]


class ModelInfo(Contract):
    model_version: str
    estimator: str
    original_features: int
    transformed_features: int
    cohort_size: int
    horizon_days: int
    training_year: int
    calibration_year: int
    artifact: SnapshotStatus
    ranking_methods: list[Method]
    baseline_is_classifier: bool = False
    custom_families_are_inference_artifacts: bool = False


class Models(Contract):
    models: list[ModelInfo]


class PeriodDates(Contract):
    period: Period
    status: Literal["READY", "UNAVAILABLE"]
    target_dates: list[date]
    first_target_date: date | None
    last_target_date: date | None
    day_count: int
    dataset_fingerprint: str | None
    reason: ErrorResponse | None = None


class Dates(Contract):
    date_kind: Literal["target"] = "target"
    prediction_offset_days: Literal[-1] = -1
    periods: list[PeriodDates]


class GeoProperties(Contract):
    intersection_id: Identifier
    display_name: str
    primary_road: str
    secondary_road: str
    additional_roads: list[str] | None = None


class Point(Contract):
    type: Literal["Point"]
    coordinates: tuple[float, float]


class GeoFeature(Contract):
    type: Literal["Feature"]
    properties: GeoProperties
    geometry: Point


class Geography(Contract):
    type: Literal["FeatureCollection"]
    features: list[GeoFeature]
    crs_name: Literal["EPSG:4326"] = "EPSG:4326"
    fingerprint: str
    provenance: dict[str, JsonValue]
    attribution: str
    basemap: dict[str, JsonValue]


class PredictionRequest(Contract):
    period: Period
    target_date: date
    ranking_method: Method = "model"
    top_k: TopK = 20

    @field_validator("target_date", mode="before")
    @classmethod
    def iso_date(cls, value):
        if not isinstance(value, date) and (not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)):
            raise ValueError("Use an ISO date YYYY-MM-DD")
        return value

    @field_validator("top_k", mode="before")
    @classmethod
    def integer_k(cls, value):
        if type(value) is not int:
            raise ValueError("TOP-K must be an integer")
        return value


class RankingRow(Contract):
    intersection_id: Identifier
    score: float
    daily_rank: int
    risk_percentile: float
    selected_top_k: bool
    raw_logit: float | None = None
    raw_probability: float | None = None
    calibrated_probability: float | None = None
    historical_count: int | None = None


class Prediction(Contract):
    prediction_id: PredictionId
    period: Period
    prediction_date: date
    target_date: date
    ranking_method: Method
    score_kind: Literal["probability", "count"]
    model_version: str | None
    artifact_fingerprint: str | None
    configuration_fingerprint: str
    dataset_fingerprint: str
    cohort_size: int
    top_k: TopK
    coverage: float
    ranking: list[RankingRow]


class Outcomes(Contract):
    prediction_id: PredictionId
    target_date: date
    top_k: TopK
    positive_ids: list[Identifier]
    total_positives: int
    captured_positives: int
    missed_positives: int
    daily_precision: float
    daily_recall: float | None
    unit: Literal["intersection-days"] = "intersection-days"


class CollisionHistory(Contract):
    historical_collision_count: float | None
    collisions_7d: float | None
    collisions_30d: float | None
    collisions_90d: float | None
    collisions_365d: float | None


class Traffic(Contract):
    aadt: float | None
    truck_percentage: float | None
    pedestrian_volume: float | None
    bicycle_volume: float | None
    traffic_measurement_age: float | None


class Weather(Contract):
    temperature_lag_2d: float | None
    precipitation_lag_2d: float | None
    snowfall_lag_2d: float | None
    is_freezing: float | None
    weather_missing: float | None


class Details(Contract):
    prediction_id: PredictionId
    target_date: date
    intersection_id: Identifier
    display_name: str
    primary_road: str
    secondary_road: str
    geographic_available: bool
    ranking: RankingRow
    collision_history: CollisionHistory
    traffic: Traffic
    traffic_note: str
    weather: Weather
    weather_date: date
    feature_values_are_imputed: Literal[False] = False


class HistoryPoint(Contract):
    target_date: date
    prediction_date: date
    score: float


class History(Contract):
    prediction_id: PredictionId
    intersection_id: Identifier
    requested_days: Literal[7, 30, 90, 365]
    requested_start: date
    actual_start: date | None
    actual_end: date | None
    partial_history: bool
    score_kind: Literal["probability", "count"]
    provenance: str
    points: list[HistoryPoint]


class Explanation(Contract):
    prediction_id: PredictionId
    intersection_id: Identifier
    intercept: float
    groups: dict[str, float]
    reconstructed_logit: float
    raw_logit: float
    calibration_slope: float
    calibration_intercept: float
    calibrated_logit: float
    calibrated_probability: float
    interpretation: str


class ReportTable(Contract):
    source: str
    fingerprint: str
    rows: list[dict[str, Scalar]]


class ReportBundle(Contract):
    tables: list[ReportTable]
    limitations: list[str]


class Evaluation(ReportBundle):
    periods: list[dict[str, Scalar]]


class Curve(Contract):
    precision_recall: dict[str, list[float | None]] | None
    roc: dict[str, list[float | None]] | None
    calibration: dict[str, list[float | None]] | None


class Curves(Contract):
    period: EvaluationPeriod
    probability_kind: Literal["raw", "calibrated"]
    provenance: str
    fingerprint: str
    binning_column: str
    curves: Curve
    reliability: list[dict[str, Scalar]]
    limitations: list[str]


class TopKEvaluation(Contract):
    period: EvaluationPeriod
    results: list[dict[str, Scalar]]
    theoretical_random_expectation: list[dict[str, float]]
    provenance: str


class ErrorSlice(Contract):
    dimension: str
    segment: str
    period: EvaluationPeriod
    observations: int | None
    evaluation_k: Literal[20] = 20
    metrics: dict[str, Scalar]
    source: str
    fingerprint: str


class ErrorAnalysis(Contract):
    slices: list[ErrorSlice]
    limitations: list[str]


class Feature(Contract):
    feature_position: int
    feature_name: str
    feature_group: str
    description: str
    unit: str
    feature_type: str
    temporal_availability_rule: str
    preprocessing: str
    training_missing_values: int
    training_missing_fraction: float
    test_missing_fraction: float
    stress_missing_fraction: float


class Features(Contract):
    features: list[Feature]
    source: str
    fingerprint: str


class Coefficient(Contract):
    transformed_feature: str
    original_feature: str
    feature_group: str
    preprocessing_type: str
    coefficient: float
    absolute_coefficient: float
    raw_odds_ratio: float
    calibrated_coefficient: float
    calibrated_odds_ratio: float
    direction: str


class Coefficients(Contract):
    model_version: str
    coefficients: list[Coefficient]
    source: str
    fingerprint: str
    interpretation: str
