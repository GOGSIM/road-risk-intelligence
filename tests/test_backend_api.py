"""APP-04 typed HTTP contracts, real replay and independent partial workflows."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date, timedelta
import csv
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import uuid

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.predictions import safe_cell
from backend.resources import LRU, clean
from backend.schemas import Details
from backend.settings import Settings
from road_risk.ottawa import load_dataset, predict_day, rank_daily, select_top_k
from road_risk.ottawa.configuration import sha256
from road_risk.ottawa.data import daily_batch, load_reference
from road_risk.ottawa.evaluation import curves, reliability_table

BASE="http://127.0.0.1:8000"


@pytest.fixture(scope="session")
def api(local_context):
    app=create_app()
    with TestClient(app,base_url=BASE) as client: yield client,app.state.services


@pytest.fixture
def empty_root(context):
    # Short ignored paths also exercise Windows without MAX_PATH test artifacts.
    root=context.root/".runtime/verification/app04_tests"/uuid.uuid4().hex[:8]
    names=subprocess.check_output(["git","ls-files"],cwd=context.root,text=True).splitlines()
    for name in names:
        if name.startswith(("configs/","artifacts/")) or name.startswith("reports/") and name.endswith(".csv") or name in {"docs/audit/app01_fingerprints.csv","requirements-ottawa.txt","requirements-ottawa-lock-win32-py311.txt"}:
            target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(context.root/name,target)
    return root


@pytest.fixture
def empty(empty_root):
    app=create_app(Settings(repo_root=empty_root))
    with TestClient(app,base_url=BASE) as client: yield client,app.state.services


def assert_error(response, code=None):
    body=response.json()
    assert set(body)=={"code","message","details","next_action"}
    assert "C:\\" not in response.text and "Traceback" not in response.text
    if code: assert body["code"]==code
    return body


def test_lifecycle_health_no_implicit_work(empty_root,monkeypatch):
    def forbidden(*args,**kwargs): pytest.fail("Hidden acquisition, model loading or fitting")
    monkeypatch.setattr("road_risk.ottawa.acquisition.HttpClient.get",forbidden)
    monkeypatch.setattr("backend.resources.load_official_model",forbidden)
    monkeypatch.setattr("sklearn.pipeline.Pipeline.fit",forbidden)
    app=create_app(Settings(repo_root=empty_root))
    resources=app.state.services[0]
    assert resources._context is None
    with TestClient(app,base_url=BASE) as client:
        assert client.get("/health").status_code==200
        assert resources._context is None
        state=client.get("/api/v1/status").json()
        assert state["model_load_state"]=="NOT_LOADED"
        assert state["readiness"]["model_artifact_available"]
        assert state["readiness"]["workflows"]["model_lab_analytics"]["status"]=="READY"
        assert all(r["status"]=="MISSING" for r in state["readiness"]["processed_datasets"])
    assert not resources.cache.items


def test_missing_datasets_leave_analytics_ready(empty):
    client,_=empty
    for path in ["/api/v1/evaluation","/api/v1/features","/api/v1/evaluation/top-k?period=2018","/api/v1/models/ottawa_v2_lr_01/coefficients","/api/v1/evaluation/comparison","/api/v1/evaluation/validation","/api/v1/evaluation/experiments","/api/v1/evaluation/probability-metrics"]:
        assert client.get(path).status_code==200,path
    response=client.post("/api/v1/predictions",json=dict(period=2019,target_date="2019-01-02"))
    assert response.status_code==503;assert_error(response,"RESOURCE_MISSING")
    assert client.get("/api/v1/evaluation/curves").status_code==503
    assert client.get("/api/v1/intersections").status_code==503
    assert all(p["status"]=="UNAVAILABLE" for p in client.get("/api/v1/dates").json()["periods"])


@pytest.mark.parametrize("body",[
    dict(period=2018,target_date="2018-01-02"),dict(period=2019,target_date="live"),
    dict(period=2020,target_date="2020-02-30"),dict(period=2020,target_date="2020-2-29"),
    dict(period=2019,target_date="2019-01-02",ranking_method="other"),
    dict(period=2019,target_date="2019-01-02",top_k=21),dict(period=2019,target_date="2019-01-02",top_k=True),
    dict(period=2019,target_date="2019-01-02",top_k=20.0),dict(period=2019,target_date="2019-01-02",path="private"),
])
def test_request_validation(empty,body):
    response=empty[0].post("/api/v1/predictions",json=body)
    assert response.status_code==422;assert_error(response,"INVALID_REQUEST")


@pytest.mark.parametrize("path",["/api/v1/intersections/1/history?prediction_id=p_"+"0"*32,"/api/v1/predictions/bad","/api/v1/evaluation?period=2021","/api/v1/exports?prediction_id=p_"+"0"*32+"&scope=../../file"])
def test_invalid_query_and_ids(empty,path):
    response=empty[0].get(path)
    assert response.status_code==422;assert_error(response)


def test_local_request_boundary(empty):
    client,_=empty
    assert client.get("/health",headers={"Host":"evil.example"}).status_code==400
    assert client.get("/health",headers={"Origin":"https://evil.example"}).status_code==403
    assert client.get("/health",headers={"Origin":"null"}).status_code==403
    allowed=client.options("/api/v1/predictions",headers={"Origin":"http://localhost:5173","Access-Control-Request-Method":"POST"})
    assert allowed.status_code==200 and allowed.headers["access-control-allow-origin"]=="http://localhost:5173"
    assert client.get("/unknown").status_code==404
    # APP-08 adds local jobs; invalid requests still cannot start a worker.
    assert client.get("/api/v1/experiments").json()=={"active_id":None,"experiments":[]}
    assert client.post("/api/v1/experiments").status_code==422


@pytest.mark.parametrize("settings",[dict(runtime_dir="reports"),dict(runtime_dir=".runtime/../data"),dict(experiments_dir="artifacts"),dict(host="0.0.0.0"),dict(port=0)])
def test_unsafe_settings(settings):
    with pytest.raises(ValueError): Settings(**settings)


def test_settings_env_and_cwd(context,monkeypatch):
    monkeypatch.setenv("ROAD_RISK_REPO_ROOT",str(context.root))
    monkeypatch.setenv("ROAD_RISK_RUNTIME_DIR",".runtime/alternate")
    monkeypatch.setenv("ROAD_RISK_EXPERIMENTS_DIR","experiments/user/alternate")
    monkeypatch.setenv("ROAD_RISK_HOST","localhost")
    monkeypatch.setenv("ROAD_RISK_PORT","8123")
    monkeypatch.chdir(context.root.parent)
    settings=Settings.from_env()
    assert settings.runtime_dir==context.root/".runtime/alternate"
    assert settings.experiments_dir==context.root/"experiments/user/alternate"
    assert settings.host=="localhost" and settings.port==8123


def test_bad_contract_partial_startup(empty_root):
    (empty_root/"configs/ottawa/frozen_model_config_v2.json").write_text("{}")
    with TestClient(create_app(Settings(repo_root=empty_root)),base_url=BASE) as client:
        assert client.get("/health").status_code==200
        status=client.get("/api/v1/status").json()
        assert status["readiness"] is None and status["reasons"][0]["code"]=="CONTRACT_UNAVAILABLE"


def test_report_identity_refresh(empty):
    client,services=empty;root=services[0].settings.repo_root
    path=root/"reports/ottawa/final/final_model_scorecard.csv";original=path.read_bytes()
    assert client.get("/api/v1/evaluation").status_code==200
    path.write_bytes(b"corrupt")
    r=client.get("/api/v1/evaluation");assert r.status_code==503;assert_error(r)
    path.write_bytes(original)
    assert client.get("/api/v1/evaluation").status_code==200


@pytest.mark.integration
def test_generated_only_and_damaged_canonical(local_context,empty_root):
    context=local_context
    generated=empty_root/".runtime/custom/preparation/generated/ottawa";generated.mkdir(parents=True)
    for name in ["ottawa_historical_cohort.csv","ottawa_test_2019.csv"]:
        shutil.copyfile(context.root/"data/processed/ottawa"/name,generated/name)
    settings=Settings(repo_root=empty_root,runtime_dir=".runtime/custom")
    with TestClient(create_app(settings),base_url=BASE) as client:
        missing=client.post("/api/v1/predictions",json=dict(period=2020,target_date="2020-01-02"));assert missing.status_code==503
        response=client.post("/api/v1/predictions",json=dict(period=2019,target_date="2019-01-02"))
        assert response.status_code==200 and len(response.json()["ranking"])==666
        identifier=response.json()["prediction_id"]
        canonical=empty_root/"data/processed/ottawa/ottawa_test_2019.csv";canonical.parent.mkdir(parents=True);canonical.write_bytes(b"corrupt")
        assert client.get("/api/v1/predictions/"+identifier).status_code==409
        response=client.post("/api/v1/predictions",json=dict(period=2019,target_date="2019-01-02"))
        assert response.status_code==503;assert_error(response,"INTEGRITY_MISMATCH")
        canonical.unlink()
        assert client.post("/api/v1/predictions",json=dict(period=2019,target_date="2019-01-02")).status_code==200
        geography=empty_root/".runtime/custom/geography/ottawa";geography.mkdir(parents=True)
        for name in ["intersections.geojson","metadata.json"]:shutil.copyfile(context.root/".runtime/geography/ottawa"/name,geography/name)
        assert client.get("/api/v1/intersections").status_code==200
        path=geography/"intersections.geojson";path.write_bytes(b"corrupt")
        assert client.get("/api/v1/intersections").status_code==503


@pytest.mark.integration
@pytest.mark.parametrize("year,target",[(2019,"2019-01-02"),(2019,"2019-06-15"),(2019,"2019-12-31"),(2020,"2020-01-02"),(2020,"2020-02-29"),(2020,"2020-12-31")])
def test_real_prediction_reference_equivalence(api,official,year,target):
    client,services=api
    body=dict(period=year,target_date=target)
    response=client.post("/api/v1/predictions",json=body);assert response.status_code==200
    payload=response.json();actual=pd.DataFrame(payload["ranking"])
    expected=load_reference(official.context,year)
    expected=expected.loc[expected["target_date"].eq(pd.Timestamp(target))].sort_values(["calibrated_probability","intersection_id"],ascending=[False,True])
    assert actual["intersection_id"].tolist()==expected["intersection_id"].tolist()
    assert actual["daily_rank"].tolist()==list(range(1,667))
    assert all(len(value)==7 for value in actual["intersection_id"])
    assert "target" not in actual and "positive_ids" not in payload
    assert payload["prediction_date"]==(date.fromisoformat(target)-timedelta(days=1)).isoformat()
    differences={}
    for name in ["raw_logit","raw_probability","calibrated_probability"]:
        np.testing.assert_allclose(actual[name],expected[name],rtol=1e-9,atol=1e-10)
        differences[name]=float(np.max(np.abs(actual[name].to_numpy()-expected[name].to_numpy())))
    before=services[0].inference_calls
    for k in [5,10,20,50,100]:
        view=client.get(f"/api/v1/predictions/{payload['prediction_id']}/top-k?top_k={k}").json()
        assert [x["intersection_id"] for x in view["ranking"] if x["selected_top_k"]]==expected["intersection_id"].iloc[:k].tolist()
        assert view["coverage"]==k/666
        assert [x["score"] for x in view["ranking"]]==actual["score"].tolist()
        again=client.post("/api/v1/predictions",json={**body,"top_k":k}).json()
        assert again["prediction_id"]==payload["prediction_id"]
    assert services[0].inference_calls==before
    record=dict(period=year,target_date=target,observations=666,max_abs_differences=differences,exact_daily_ranking=True,all_five_k_equal=True)
    folder=official.context.root/".runtime/verification/app04_http";folder.mkdir(parents=True,exist_ok=True)
    (folder/f"{target}.json").write_text(json.dumps(record,indent=2),encoding="utf-8")


@pytest.mark.integration
@pytest.mark.parametrize("year,target",[(2019,"2019-01-01"),(2019,"2020-01-02"),(2020,"2021-01-01")])
def test_unavailable_historical_date(api,year,target):
    response=api[0].post("/api/v1/predictions",json=dict(period=year,target_date=target))
    assert response.status_code==422;assert_error(response,"INVALID_HISTORICAL_DATE")


@pytest.mark.integration
def test_dates_geography_metadata_and_coefficients(api,context):
    client,_=api
    dates=client.get("/api/v1/dates").json()["periods"]
    assert [r["day_count"] for r in dates]==[364,365]
    assert dates[0]["first_target_date"]=="2019-01-02" and dates[1]["last_target_date"]=="2020-12-31"
    assert "2020-02-29" in dates[1]["target_dates"]
    geo=client.get("/api/v1/intersections").json()
    assert len(geo["features"])==666 and len({f["properties"]["intersection_id"] for f in geo["features"]})==666
    assert geo["crs_name"]=="EPSG:4326" and geo["provenance"]["redistribution_status"]=="REVIEW_REQUIRED"
    assert all(-76.6<f["geometry"]["coordinates"][0]<-74.9 for f in geo["features"])
    model=client.get("/api/v1/models").json()["models"][0]
    assert model["original_features"]==20 and model["transformed_features"]==37 and not model["baseline_is_classifier"]
    features=client.get("/api/v1/features").json()["features"]
    assert [r["feature_name"] for r in features]==list(context.features)
    coefficients=client.get("/api/v1/models/ottawa_v2_lr_01/coefficients").json()["coefficients"]
    assert len(coefficients)==37
    assert client.get("/api/v1/models/unknown/coefficients").status_code==404


@pytest.mark.integration
def test_baseline_without_classifier_and_concurrent_applies(empty_root,local_context,monkeypatch):
    context=local_context
    target=empty_root/"data/processed/ottawa";target.mkdir(parents=True)
    for name in ["ottawa_historical_cohort.csv","ottawa_test_2019.csv"]:shutil.copyfile(context.root/"data/processed/ottawa"/name,target/name)
    (empty_root/"artifacts/ottawa/ottawa_v2_lr_01.joblib").unlink()
    app=create_app(Settings(repo_root=empty_root))
    with TestClient(app,base_url=BASE) as client:
        body=dict(period=2019,target_date="2019-06-15",ranking_method="historical")
        with ThreadPoolExecutor(max_workers=4) as executor: outputs=list(executor.map(lambda _:client.post("/api/v1/predictions",json=body),range(4)))
        assert all(r.status_code==200 for r in outputs)
        payload=outputs[0].json();assert len({r.json()["prediction_id"] for r in outputs})==1
        expected=rank_daily(daily_batch(load_dataset(context,"test"),"2019-06-15",cohort=app.state.services[0].dataset("cohort"),date_kind="target"),method="historical")
        assert [r["intersection_id"] for r in payload["ranking"]]==expected["intersection_id"].tolist()
        assert payload["score_kind"]=="count" and payload["model_version"] is None
        assert all(r["calibrated_probability"] is None and r["historical_count"]==r["score"] for r in payload["ranking"])
        identifier=payload["ranking"][0]["intersection_id"]
        # A future period outside this history window is not a prerequisite.
        (target/"ottawa_stress_2020.csv").write_bytes(b"corrupt unrelated future dataset")
        history=client.get(f"/api/v1/intersections/{identifier}/history?prediction_id={payload['prediction_id']}&days=7")
        assert history.status_code==200 and history.json()["score_kind"]=="count"
        assert client.get(f"/api/v1/predictions/{payload['prediction_id']}/intersections/{identifier}/explanation").status_code==409
        assert app.state.services[0].inference_calls==0
        assert client.post("/api/v1/predictions",json={**body,"ranking_method":"model"}).status_code==503


@pytest.mark.integration
def test_details_history_explanation_and_export(api,context):
    client,services=api
    payload=client.post("/api/v1/predictions",json=dict(period=2020,target_date="2020-02-29")).json()
    pid=payload["prediction_id"];identifier=payload["ranking"][0]["intersection_id"]
    prefix=f"/api/v1/predictions/{pid}/intersections/{identifier}"
    details=client.get(prefix).json()
    assert details["intersection_id"]==identifier and details["geographic_available"]
    assert details["weather_date"]=="2020-02-26" and details["feature_values_are_imputed"] is False
    explanation=client.get(prefix+"/explanation").json()
    assert abs(explanation["intercept"]+sum(explanation["groups"].values())-explanation["raw_logit"])<1e-10
    assert explanation["calibrated_probability"]==payload["ranking"][0]["calibrated_probability"]
    before=services[0].inference_calls
    for days in [7,30,90,365]:
        history=client.get(prefix+f"/history?days={days}");assert history.status_code==200
        points=history.json()["points"]
        assert all(p["target_date"]<="2020-02-29" for p in points) and len(points)<=days
        assert points[-1]["score"]==payload["ranking"][0]["score"]
    # History may infer at most one intersection's available rows, never refit.
    assert services[0].inference_calls-before==4
    temp_files=set(context.root.glob(".runtime/**/*.tmp"))
    for scope,count in [("all",666),("top-k",5),("selected",1)]:
        response=client.get("/api/v1/exports",params=dict(prediction_id=pid,scope=scope,top_k=5,intersection_id=identifier))
        assert response.status_code==200 and response.headers["content-type"].startswith("text/csv")
        assert "attachment; filename=" in response.headers["content-disposition"]
        rows=list(csv.DictReader(io.StringIO(response.content.decode("utf-8"))))
        assert len(rows)==count and all(len(r["intersection_id"])==7 for r in rows)
        assert all(r["target_date"]=="2020-02-29" and r["ranking_method"]=="model" for r in rows)
        assert "target" not in rows[0]
    outcome=client.get("/api/v1/exports",params=dict(prediction_id=pid,scope="selected",intersection_id=identifier,include_outcomes=True))
    assert "target" in next(csv.DictReader(io.StringIO(outcome.text)))
    assert set(context.root.glob(".runtime/**/*.tmp"))==temp_files
    assert client.get(f"/api/v1/predictions/{pid}/intersections/9999999").status_code==404


@pytest.mark.integration
def test_outcomes_and_missing_raw_feature_nulls(api):
    client,services=api;r,p,_=services
    body=dict(period=2019,target_date="2019-01-02")
    payload=client.post("/api/v1/predictions",json=body).json();pid=payload["prediction_id"]
    outcome=client.get(f"/api/v1/predictions/{pid}/outcomes?top_k=20").json()
    expected=p.outcomes(p.get(pid),20)
    assert outcome["captured_positives"]==expected["captured_positives"]
    assert outcome["missed_positives"]+outcome["captured_positives"]==len(outcome["positive_ids"])
    assert client.get(f"/api/v1/predictions/{pid}").json()==payload
    # Explicitly synthetic outcome/missingness variants, never official evidence.
    original=p.get(pid);variant=original.features.copy();variant["target"]=0;variant["temperature_lag_2d"]=np.nan
    synthetic=replace(original,features=variant)
    assert p.outcomes(synthetic,20)["daily_recall"] is None
    identifier=payload["ranking"][0]["intersection_id"]
    details=Details.model_validate(p.details(synthetic,identifier,20)).model_dump(mode="json")
    assert details["weather"]["temperature_lag_2d"] is None


@pytest.mark.integration
def test_actual_no_positive_and_weather_missing_days(api,context):
    client,_=api;checks=[]
    for year,name in [(2019,"test"),(2020,"stress")]:
        table=load_dataset(context,name)
        totals=table.groupby("target_date")["target"].sum()
        zero=totals.loc[totals.eq(0)]
        missing=table.loc[table["weather_missing"].eq(1),"target_date"].drop_duplicates()
        for target in list(zero.index[:1])+list(missing.iloc[:1]):
            payload=client.post("/api/v1/predictions",json=dict(period=year,target_date=target.strftime("%Y-%m-%d"))).json()
            response=client.get(f"/api/v1/predictions/{payload['prediction_id']}/outcomes").json()
            if target in zero.index: assert response["daily_recall"] is None
        checks.append(dict(period=year,no_positive_days=len(zero),missing_weather_days=len(missing)))
    (context.root/".runtime/verification/app04_special_days.json").write_text(json.dumps(checks,indent=2),encoding="utf-8")


@pytest.mark.integration
def test_analytics_official_metrics_and_curves(api,context):
    client,services=api
    scorecard=pd.read_csv(context.root/"reports/ottawa/final/final_model_scorecard.csv").set_index("evaluation_year")
    for year in [2018,2019,2020]:
        payload=client.get(f"/api/v1/evaluation?period={year}").json()["periods"][0]
        for key in ["average_precision","ap_lift","roc_auc","brier_score","log_loss","micro_recall_at_20","macro_recall_at_20"]:
            np.testing.assert_allclose(payload[key],scorecard.loc[year,key],rtol=1e-9,atol=1e-10)
        results=client.get(f"/api/v1/evaluation/top-k?period={year}").json()
        assert len(results["results"])==10 and len(results["theoretical_random_expectation"])==5
        response=client.get(f"/api/v1/evaluation/curves?period={year}");assert response.status_code==200
        payload=response.json();assert payload["binning_column"]==("raw_logit" if year==2018 else "calibrated_probability")
        ref=load_reference(context,year)
        expected=clean(curves(ref["target"],ref["calibrated_probability"],probabilities=ref["calibrated_probability"]))
        assert payload["curves"]==expected
        expected_bins=reliability_table(ref,bin_column=payload["binning_column"])
        np.testing.assert_allclose([r["observed_rate"] for r in payload["reliability"]],expected_bins["observed_rate"])
    assert len(client.get("/api/v1/evaluation/comparison").json()["tables"][0]["rows"])==6
    errors=client.get("/api/v1/evaluation/errors?dimension=month").json()
    assert errors["slices"] and all(row["evaluation_k"]==20 for row in errors["slices"])
    assert client.get("/api/v1/evaluation/curves?period=2019&probability_kind=raw").json()["probability_kind"]=="raw"


@pytest.mark.integration
def test_eviction_and_restart_identity(empty_root,local_context):
    context=local_context
    target=empty_root/"data/processed/ottawa";target.mkdir(parents=True)
    for name in ["ottawa_historical_cohort.csv","ottawa_test_2019.csv"]:shutil.copyfile(context.root/"data/processed/ottawa"/name,target/name)
    settings=Settings(repo_root=empty_root,daily_cache_size=1)
    with TestClient(create_app(settings),base_url=BASE) as client:
        one=client.post("/api/v1/predictions",json=dict(period=2019,target_date="2019-01-02")).json()["prediction_id"]
        two=client.post("/api/v1/predictions",json=dict(period=2019,target_date="2019-01-03")).json()["prediction_id"]
        assert one!=two and client.get("/api/v1/predictions/"+one).status_code==404
    with TestClient(create_app(settings),base_url=BASE) as client:
        assert client.get("/api/v1/predictions/"+two).status_code==404


@pytest.mark.parametrize("value",["=1+1","+cmd","-cmd","@SUM(A1)","  =1"])
def test_csv_injection(value): assert safe_cell(value).startswith("'")


def test_finite_json_and_bounded_cache():
    assert clean(dict(a=np.nan,b=np.inf,c=pd.NA))==dict(a=None,b=None,c=None)
    cache=LRU(2)
    cache.put("a",1);cache.put("b",2);cache.get("a");cache.put("c",3)
    assert cache.get("b") is None and len(cache.items)==2


def test_report_allowlist_enforced(empty):
    from backend.errors import ApiError
    resources=empty[1][0]
    with pytest.raises(ApiError) as error: resources.report("../../configs/ottawa/frozen_model_config_v2.json")
    assert error.value.status==404 and error.value.code=="REPORT_NOT_FOUND"


@pytest.mark.integration
def test_concurrent_model_inference_single_calculation(api):
    client,services=api
    before=services[0].inference_calls
    body=dict(period=2020,target_date="2020-03-03")
    with ThreadPoolExecutor(max_workers=4) as executor:
        outputs=list(executor.map(lambda _:client.post("/api/v1/predictions",json=body),range(4)))
    assert all(r.status_code==200 for r in outputs)
    assert len({r.json()["prediction_id"] for r in outputs})==1
    assert services[0].inference_calls==before+1


@pytest.mark.integration
def test_missing_cache_refresh_and_trusted_artifact(empty,local_context,monkeypatch):
    context=local_context
    client,services=empty;root=services[0].settings.repo_root
    state=client.get("/api/v1/status").json()
    assert state["readiness"]["workflows"]["official_inference_2019"]["status"]!="READY"
    folder=root/"data/processed/ottawa";folder.mkdir(parents=True)
    for name in ["ottawa_historical_cohort.csv","ottawa_test_2019.csv"]:
        shutil.copyfile(context.root/"data/processed/ottawa"/name,folder/name)
    state=client.get("/api/v1/status").json()
    assert state["readiness"]["workflows"]["official_inference_2019"]["status"]=="READY"
    artifact=root/"artifacts/ottawa/ottawa_v2_lr_01.joblib";artifact.write_bytes(b"not a trusted pickle")
    def forbidden(*args,**kwargs): pytest.fail("Corrupt artifact must be rejected before deserialization")
    monkeypatch.setattr("joblib.load",forbidden)
    response=client.post("/api/v1/predictions",json=dict(period=2019,target_date="2019-01-02"))
    assert response.status_code==503;assert_error(response,"INTEGRITY_MISMATCH")
    assert client.get("/api/v1/status").json()["model_load_state"]=="UNAVAILABLE"


def test_openapi_contracts_without_resources(empty):
    client,_=empty
    schema=client.get("/openapi.json").json()
    assert len(schema["paths"])==31
    assert schema["paths"]["/api/v1/evaluation/group-contributions"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]["$ref"].endswith("/ReportBundle")
    request=schema["components"]["schemas"]["PredictionRequest"]
    assert request["additionalProperties"] is False
    assert request["properties"]["top_k"]["enum"]==[5,10,20,50,100]
    assert request["properties"]["ranking_method"]["enum"]==["model","historical"]
    training=schema['paths']['/api/v1/experiments']['post']
    assert training['requestBody']['content']['application/json']['schema']['discriminator']['propertyName']=='mode'
    assert '202' in training['responses'] and '/api/v1/evaluation/experiments' in schema['paths']


@pytest.mark.integration
def test_model_load_failure_is_distinct_and_retry_recovers(empty,local_context,monkeypatch):
    context=local_context
    client,services=empty;root=services[0].settings.repo_root
    folder=root/"data/processed/ottawa";folder.mkdir(parents=True)
    for name in ["ottawa_historical_cohort.csv","ottawa_test_2019.csv"]:
        shutil.copyfile(context.root/"data/processed/ottawa"/name,folder/name)
    from backend import resources
    from road_risk.ottawa.configuration import EnvironmentMismatch
    original=resources.load_official_model;calls=[]
    def once(ctx):
        calls.append(1)
        if len(calls)==1: raise EnvironmentMismatch("Synthetic temporary environment failure")
        return original(ctx)
    monkeypatch.setattr(resources,"load_official_model",once)
    body=dict(period=2019,target_date="2019-01-02")
    assert client.post("/api/v1/predictions",json=body).status_code==503
    state=client.get("/api/v1/status").json()
    assert state["readiness"]["model_artifact_available"] and state["model_load_state"]=="UNAVAILABLE"
    assert client.post("/api/v1/predictions",json=body).status_code==200
    state=client.get("/api/v1/status").json()
    assert state["model_load_state"]=="LOADED" and not any(r["code"]=="MODEL_UNAVAILABLE" for r in state["reasons"])
