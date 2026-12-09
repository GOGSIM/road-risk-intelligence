"""Versioned routes; each delegates computations to services and the ML Core."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BeforeValidator

from road_risk.ottawa.data import available_dates

from . import schemas as s
from .dependencies import services
from .errors import ApiError, unavailable
from .resources import clean

router=APIRouter(prefix="/api/v1")
Service=Annotated[tuple,Depends(services)]
def query_integer(value):
    return int(value) if isinstance(value,str) and value.isascii() and value.isdecimal() else value


K=Annotated[s.TopK,BeforeValidator(query_integer)]
EvaluationPeriodQuery=Annotated[s.EvaluationPeriod,BeforeValidator(query_integer)]
HistoryDays=Annotated[Literal[7,30,90,365],BeforeValidator(query_integer)]


def valid_k(k):
    if k not in {5,10,20,50,100}: raise ApiError(422,"INVALID_TOP_K","TOP-K must be 5, 10, 20, 50 or 100.")
    return k


@router.get("/status",response_model=s.Status)
def status(svc:Service):
    r,_,_=svc
    storage=dict(runtime=r.settings.runtime_dir.relative_to(r.settings.repo_root).as_posix(),experiments=r.settings.experiments_dir.relative_to(r.settings.repo_root).as_posix())
    try:
        ready=r.readiness();c=r.context();key=r.model_key()
        with r.lock:
            loaded=r.cache.get(key) is not None
        reasons=[dict(code="PREPARATION_REQUIRED",message="Workflow prerequisites are unavailable.",details={"workflow":name,"status":state["status"]},next_action=state.get("next_action") or "Inspect dataset reasons and run explicit data preparation.") for name,state in ready["workflows"].items() if state["status"]!="READY"]
        if not ready["model_artifact_available"] or key in r.model_failures:
            reasons.append(dict(code="MODEL_UNAVAILABLE",message="Artifact is missing, changed or failed trusted loading.",details={"artifact_status":ready["model_artifact"]["status"]},next_action="Restore the recorded artifact/environment; retry model inference."))
        return clean(dict(model_version=c.config["model_version"],readiness=ready,model_load_state="LOADED" if loaded else "UNAVAILABLE" if not ready["model_artifact_available"] or key in r.model_failures else "NOT_LOADED",reasons=reasons,storage=storage))
    except Exception:
        return dict(model_version=None,readiness=None,model_load_state="UNAVAILABLE",reasons=[dict(code="CONTRACT_UNAVAILABLE",message="Repository contracts could not be verified.",details={},next_action="Restore the original configuration/provenance and retry.")],storage=storage)


@router.get("/models",response_model=s.Models)
def models(svc:Service):
    r,_,_=svc;c=r.context()
    # Artifact identity is checked independently of model deserialization.
    from road_risk.ottawa.data_readiness import resource_statuses
    with r.lock:
        key=("artifact_status",r.model_key())
        artifact=r.cache.memo(key,lambda:resource_statuses(c,[c.artifact_path.relative_to(c.root).as_posix()])[0])
    return dict(models=[dict(model_version=c.config["model_version"],estimator=c.config["estimator"],original_features=c.config["n_features"],transformed_features=c.metadata["transformed_feature_count"],cohort_size=c.cohort_size,horizon_days=c.config["prediction_horizon_days"],training_year=c.config["training_year"],calibration_year=c.config["calibration_year"],artifact=artifact,ranking_methods=["model","historical"])])


@router.get("/dates",response_model=s.Dates)
def dates(svc:Service):
    r,_,_=svc;periods=[]
    for year,name in [(2019,"test"),(2020,"stress")]:
        try:
            data=r.dataset(name);values=available_dates(data,date_kind="target")
            periods.append(dict(period=year,status="READY",target_dates=[v.date() for v in values],first_target_date=values[0].date(),last_target_date=values[-1].date(),day_count=len(values),dataset_fingerprint=r.dataset_record(name)["sha256"]))
        except Exception:
            error=unavailable(name)
            periods.append(dict(period=year,status="UNAVAILABLE",target_dates=[],first_target_date=None,last_target_date=None,day_count=0,dataset_fingerprint=None,reason=dict(code=error.code,message=error.message,details=error.details,next_action=error.next_action)))
    return dict(periods=periods)


@router.get("/intersections",response_model=s.Geography)
def intersections(svc:Service): return svc[0].geography()


@router.post("/predictions",response_model=s.Prediction)
def apply(request:s.PredictionRequest,svc:Service): return svc[1].apply(request)


@router.get("/predictions/{prediction_id}",response_model=s.Prediction)
@router.get("/predictions/{prediction_id}/top-k",response_model=s.Prediction)
def applied(prediction_id:s.PredictionId,svc:Service,top_k:K=20):
    return svc[1].view(svc[1].get(prediction_id),valid_k(top_k))


@router.get("/predictions/{prediction_id}/intersections/{intersection_id}",response_model=s.Details)
def details(prediction_id:s.PredictionId,intersection_id:s.Identifier,svc:Service,top_k:K=20):
    return svc[1].details(svc[1].get(prediction_id),intersection_id,valid_k(top_k))


@router.get("/predictions/{prediction_id}/intersections/{intersection_id}/explanation",response_model=s.Explanation)
def explanation(prediction_id:s.PredictionId,intersection_id:s.Identifier,svc:Service):
    return svc[1].explanation(svc[1].get(prediction_id),intersection_id)


@router.get("/predictions/{prediction_id}/outcomes",response_model=s.Outcomes)
def outcomes(prediction_id:s.PredictionId,svc:Service,top_k:K=20):
    return svc[1].outcomes(svc[1].get(prediction_id),valid_k(top_k))


@router.get("/intersections/{intersection_id}/history",response_model=s.History)
@router.get("/predictions/{prediction_id}/intersections/{intersection_id}/history",response_model=s.History)
def history(intersection_id:s.Identifier,svc:Service,prediction_id:s.PredictionId,days:HistoryDays=30):
    return svc[1].history(svc[1].get(prediction_id),intersection_id,days)


@router.get("/evaluation",response_model=s.Evaluation)
def evaluation(svc:Service,period:EvaluationPeriodQuery|None=None): return svc[2].evaluation(period)


@router.get("/evaluation/curves",response_model=s.Curves)
def curves(svc:Service,period:EvaluationPeriodQuery=2019,probability_kind:Literal["raw","calibrated"]="calibrated"):
    return svc[2].curves(period,probability_kind)


@router.get("/evaluation/top-k",response_model=s.TopKEvaluation)
def top_k(svc:Service,period:EvaluationPeriodQuery=2019): return svc[2].top_k(period)


@router.get("/evaluation/errors",response_model=s.ErrorAnalysis)
def errors(svc:Service,period:EvaluationPeriodQuery|None=None,dimension:Literal["month","season","weekday","temperature","precipitation","snowfall","traffic_volume","truck_percentage","recent_history","historical_risk","selection_concentration","weather_completeness"]|None=None):
    return svc[2].errors(period,dimension)


@router.get("/evaluation/comparison",response_model=s.ReportBundle)
def comparison(svc:Service): return svc[2].bundle(["final/final_development_model_comparison.csv"])


@router.get("/evaluation/experiments",response_model=s.ReportBundle)
def archive(svc:Service): return svc[2].bundle(["final/experiment_archive.csv"])


@router.get("/evaluation/validation",response_model=s.ReportBundle)
def validation(svc:Service): return svc[2].bundle(["logistic_extended_cv.csv","decision_tree_extended_cv.csv","random_forest_extended_cv.csv","gradient_boosting_extended_cv.csv","temporal_generalization.csv","temporal_calibration_bias.csv","provenance/temporal_data_protocol.csv"])


@router.get("/evaluation/group-contributions",response_model=s.ReportBundle)
def group_contributions(svc:Service):
    return svc[2].bundle(["error_analysis/final_model_feature_group_contributions.csv"])


@router.get("/evaluation/probability-metrics",response_model=s.ReportBundle)
def probability_metrics(svc:Service): return svc[2].bundle(["calibration_metrics_2018.csv","final_test_metrics_2019.csv","stress_test_metrics_2020.csv"])


@router.get("/features",response_model=s.Features)
def features(svc:Service): return svc[2].features()


@router.get("/models/{model_id}/coefficients",response_model=s.Coefficients)
def coefficients(model_id:str,svc:Service): return svc[2].coefficients(model_id)


@router.get("/exports",response_class=Response,responses={200:{"content":{"text/csv":{"schema":{"type":"string"}}},"description":"UTF-8 CSV of applied results; no server filesystem write"}})
def exports(svc:Service,prediction_id:s.PredictionId,scope:Literal["all","top-k","selected"]="top-k",top_k:K=20,intersection_id:s.Identifier|None=None,include_outcomes:bool=False):
    content,filename=svc[1].export(svc[1].get(prediction_id),scope,valid_k(top_k),intersection_id,include_outcomes)
    return Response(content,media_type="text/csv; charset=utf-8",headers={"Content-Disposition":f'attachment; filename="{filename}"',"Cache-Control":"no-store"})
