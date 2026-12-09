"""Finite, strict contracts for fixed-protocol local training."""
from typing import Annotated, Literal
from pydantic import Field, JsonValue, StrictBool, model_validator
from .schemas import Contract, ErrorResponse

Groups = Literal['Calendar','Collision History','Traffic','Weather','Nonlinear Transformations']
Family = Literal['logistic_regression','decision_tree','random_forest','hist_gradient_boosting']
ExperimentId = Annotated[str, Field(pattern=r'^e_[0-9a-f]{32}$')]
Positive = Annotated[float, Field(strict=True, gt=0, le=1e6)]
Depth = Annotated[int, Field(strict=True, ge=1, le=50)]
Leaf = Annotated[int, Field(strict=True, ge=1, le=100000)]

class LRParameters(Contract):
    C: Positive = .1
    class_weight: Literal['balanced'] | None = 'balanced'
    max_iter: Annotated[int, Field(strict=True, ge=1, le=5000)] = 1000

class DTParameters(Contract):
    max_depth: Depth | None = 5
    min_samples_leaf: Leaf = 100
    class_weight: Literal['balanced'] | None = 'balanced'

class RFParameters(Contract):
    n_estimators: Annotated[int, Field(strict=True, ge=1, le=1000)] = 150
    max_depth: Depth | None = 8
    min_samples_leaf: Leaf = 100
    class_weight: Literal['balanced','balanced_subsample'] | None = None

class HGBParameters(Contract):
    learning_rate: Annotated[float, Field(strict=True, gt=0, le=1)] = .05
    max_iter: Annotated[int, Field(strict=True, ge=1, le=1000)] = 150
    max_leaf_nodes: Annotated[int, Field(strict=True, ge=2, le=255)] = 3
    l2_regularization: Annotated[float, Field(strict=True, ge=0, le=1e6)] = 1.0

class LRConfiguration(Contract):
    family: Literal['logistic_regression']
    parameters: LRParameters = Field(default_factory=LRParameters)
class DTConfiguration(Contract):
    family: Literal['decision_tree']
    parameters: DTParameters = Field(default_factory=DTParameters)
class RFConfiguration(Contract):
    family: Literal['random_forest']
    parameters: RFParameters = Field(default_factory=RFParameters)
class HGBConfiguration(Contract):
    family: Literal['hist_gradient_boosting']
    parameters: HGBParameters = Field(default_factory=HGBParameters)
Configuration = Annotated[LRConfiguration | DTConfiguration | RFConfiguration | HGBConfiguration, Field(discriminator='family')]

class OfficialRequest(Contract):
    mode: Literal['official']
class CustomRequest(Contract):
    mode: Literal['custom']
    configuration: Configuration
    groups: list[Groups] = Field(min_length=1,max_length=5)
    temporal_cv: StrictBool = False

    @model_validator(mode='after')
    def valid_groups(self):
        if len(set(self.groups)) != len(self.groups):
            raise ValueError('Duplicate groups')
        if 'Nonlinear Transformations' in self.groups and not {'Traffic','Collision History'}.intersection(self.groups):
            raise ValueError('Nonlinear transformations require a base group')
        return self
TrainingRequest = Annotated[OfficialRequest | CustomRequest, Field(discriminator='mode')]

class ParameterOption(Contract):
    name: str
    kind: Literal['integer','number','choice']
    minimum: float | None = None
    maximum: float | None = None
    nullable: bool = False
    choices: list[str | None] = Field(default_factory=list)
class FamilyOption(Contract):
    family: Family
    defaults: dict[str, JsonValue]
    parameters: list[ParameterOption]
class TrainingOptions(Contract):
    families: list[FamilyOption]
    groups: list[Groups]
    feature_groups: dict[str, str]
    ordered_features: list[str]
    frozen_configuration: dict[str, JsonValue]
    readiness: dict[str, JsonValue]
    protocol: dict[str, JsonValue]
    limits: dict[str, JsonValue]

class ExperimentResult(Contract):
    family: str
    features: list[str]
    effective_parameters: dict[str, JsonValue]
    probability_kind: Literal['raw','calibrated']
    metrics: dict[str, float | None]
    top_k: list[dict[str, JsonValue]]
    temporal_cv: list[dict[str, JsonValue]] | None = None
    fit_seconds: float
    reproducibility: dict[str, JsonValue]
    verification: dict[str, JsonValue] | None = None
    artifact_sha256: str
    artifact_schema_version: Literal[1] = 1
class Experiment(Contract):
    id: ExperimentId
    schema_version: Literal[1] = 1
    request: TrainingRequest
    status: Literal['QUEUED','RUNNING','CANCELLING','COMPLETED','FAILED','CANCELLED']
    stage: str
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    updated_at: str
    total_seconds: float = 0
    saved_at: str | None = None
    error: ErrorResponse | None = None
    result: ExperimentResult | None = None
class Experiments(Contract):
    active_id: ExperimentId | None = None
    experiments: list[Experiment]
class DeletedExperiment(Contract):
    id: ExperimentId
    deleted: Literal[True] = True
