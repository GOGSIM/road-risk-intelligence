"""Applied historical results: immutable scores, explicit K views and outcomes."""
from dataclasses import dataclass
from datetime import timedelta
import csv
import hashlib
import io
import json
import secrets

import pandas as pd

from road_risk.ottawa.data import daily_batch, available_dates
from road_risk.ottawa.inference import predict_day, predict
from road_risk.ottawa.interpretation import contributions
from road_risk.ottawa.ranking import rank_daily, select_top_k

from .errors import ApiError, unavailable
from .resources import clean, records


@dataclass(frozen=True)
class Applied:
    identifier: str
    period: int
    date: object
    method: str
    identity: tuple
    ranked: pd.DataFrame
    features: pd.DataFrame


class Predictions:
    def __init__(self, resources):
        self.r=resources
        self.nonce=secrets.token_hex(16)

    def identity(self, period, date, method):
        r=self.r;c=r.context()
        return (r.context_token(),period,str(date),method,r.data_token({2019:"test",2020:"stress"}[period]),r.data_token("cohort"),c.config["model_version"],c.metadata["source_config_sha256"],r.model_key() if method=="model" else None)

    def apply(self, request):
        r=self.r
        with r.lock:
            key=self.identity(request.period,request.target_date,request.ranking_method)
            identifier="p_"+hashlib.sha256((self.nonce+repr(key)).encode()).hexdigest()[:32]
            applied=r.days.get(identifier)
            if applied is None:
                dataset=r.dataset({2019:"test",2020:"stress"}[request.period])
                dates=available_dates(dataset,date_kind="target")
                if pd.Timestamp(request.target_date) not in dates:
                    raise ApiError(422,"INVALID_HISTORICAL_DATE","Target date is outside the available historical period.",{"period":request.period},"Select a target date returned by /api/v1/dates.")
                cohort=r.dataset("cohort")
                day=daily_batch(dataset,str(request.target_date),cohort=cohort,date_kind="target")
                if request.ranking_method=="model":
                    r.inference_calls+=1
                    output=predict_day(r.model(),dataset.drop(columns="target"),str(request.target_date),date_kind="target",cohort_directory=r.cohort_directory())
                else:
                    output=day.drop(columns="target").copy()
                ranked=rank_daily(output,method=request.ranking_method,cohort=cohort)
                applied=r.days.put(identifier,Applied(identifier,request.period,request.target_date,request.ranking_method,key,ranked,day))
            return self.view(applied,request.top_k)

    def get(self, identifier):
        with self.r.lock:
            applied=self.r.days.get(identifier)
            if applied is None:
                raise ApiError(404,"PREDICTION_NOT_FOUND","Applied result is unknown, evicted or belongs to a previous server session.",next_action="Submit POST /api/v1/predictions again; keep its returned identity.")
            # Compare before loading a changed context/dataset. A changed input
            # invalidates all subresources of this applied identity.
            if applied.identity[0]!=self.r.context_token() or applied.identity!=self.identity(applied.period,applied.date,applied.method):
                raise ApiError(409,"STALE_PREDICTION","Applied inputs have changed.",next_action="Refresh readiness and apply a new prediction.")
            return applied

    def view(self, applied, k):
        c=self.r.context();rows=select_top_k(applied.ranked,k)
        fields=["intersection_id","score","daily_rank","risk_percentile","selected_top_k"]
        fields += ["raw_logit","raw_probability","calibrated_probability"] if applied.method=="model" else ["collisions_365d"]
        selected=rows[fields].rename(columns={"collisions_365d":"historical_count"})
        return dict(prediction_id=applied.identifier,period=applied.period,prediction_date=applied.date-timedelta(days=1),target_date=applied.date,ranking_method=applied.method,score_kind="probability" if applied.method=="model" else "count",model_version=c.config["model_version"] if applied.method=="model" else None,artifact_fingerprint=c.metadata["artifact_sha256"] if applied.method=="model" else None,configuration_fingerprint=c.metadata["source_config_sha256"],dataset_fingerprint=self.r.dataset_record({2019:"test",2020:"stress"}[applied.period])["sha256"],cohort_size=len(rows),top_k=k,coverage=k/len(rows),ranking=records(selected))

    def row(self, applied, identifier):
        rows=applied.features.loc[applied.features["intersection_id"].eq(identifier)]
        if len(rows)!=1: raise ApiError(404,"INTERSECTION_NOT_FOUND","Intersection is outside the fixed cohort.",next_action="Use an ID from the applied ranking.")
        return rows

    def details(self, applied, identifier, k):
        rows=self.row(applied,identifier);row=rows.iloc[0]
        names=dict(display_name=f"Intersection {identifier}",primary_road="",secondary_road="")
        geographic=False
        try:
            feature=next(f for f in self.r.geography()["features"] if f["properties"]["intersection_id"]==identifier)
            names={key:feature["properties"][key] for key in names};geographic=True
        except ApiError: pass
        ranking=next(r for r in self.view(applied,k)["ranking"] if r["intersection_id"]==identifier)
        return clean(dict(prediction_id=applied.identifier,target_date=applied.date,intersection_id=identifier,**names,geographic_available=geographic,ranking=ranking,collision_history={k:row[k] for k in ["historical_collision_count","collisions_7d","collisions_30d","collisions_90d","collisions_365d"]},traffic={k:row[k] for k in ["aadt","truck_percentage","pedestrian_volume","bicycle_volume","traffic_measurement_age"]},traffic_note="Historical measurements from 2015–2016; age is relative to prediction date.",weather={k:row[k] for k in ["temperature_lag_2d","precipitation_lag_2d","snowfall_lag_2d","is_freezing","weather_missing"]},weather_date=applied.date-timedelta(days=3)))

    def outcomes(self, applied, k):
        selected=select_top_k(applied.ranked,k)
        positive=set(applied.features.loc[applied.features["target"].eq(1),"intersection_id"])
        captured=len(positive & set(selected.loc[selected["selected_top_k"],"intersection_id"]))
        return dict(prediction_id=applied.identifier,target_date=applied.date,top_k=k,positive_ids=sorted(positive),total_positives=len(positive),captured_positives=captured,missed_positives=len(positive)-captured,daily_precision=captured/k,daily_recall=captured/len(positive) if positive else None)

    def history(self, applied, identifier, days):
        self.row(applied,identifier)
        start=applied.date-timedelta(days=days-1)
        pieces=[]
        config=self.r.context().config
        years={"extended":(config["training_year"],config["development_validation_year"]),"test":(config["independent_test_year"],config["independent_test_year"]),"stress":(config["stress_test_year"],config["stress_test_year"])}
        for name in ["extended","test","stress"]:
            first,last=years[name]
            if applied.date.year<first or start.year>last: continue
            record=self.r.dataset_record(name);canonical=self.r.settings.repo_root/record["local_path"]
            generated=self.r.settings.runtime_dir/"preparation/generated/ottawa"/canonical.name
            if not canonical.exists() and not generated.exists(): continue
            data=self.r.dataset(name)
            subset=data.loc[data["intersection_id"].eq(identifier) & data["target_date"].between(pd.Timestamp(start),pd.Timestamp(applied.date))].copy()
            if len(subset): pieces.append(subset)
        table=pd.concat(pieces,ignore_index=True).sort_values("target_date") if pieces else applied.features.iloc[:0].copy()
        if applied.method=="model" and len(table):
            self.r.inference_calls+=1
            output=predict(self.r.model(),table.drop(columns="target"))
            points=records(output[["target_date","prediction_date","calibrated_probability"]].rename(columns={"calibrated_probability":"score"}))
        else:
            points=records(table[["target_date","prediction_date","collisions_365d"]].rename(columns={"collisions_365d":"score"}))
        return dict(prediction_id=applied.identifier,intersection_id=identifier,requested_days=days,requested_start=start,actual_start=points[0]["target_date"] if points else None,actual_end=points[-1]["target_date"] if points else None,partial_history=len(points)<days,score_kind="probability" if applied.method=="model" else "count",provenance="verified_prepared_features; one-intersection inference without fit" if applied.method=="model" else "verified_prepared_historical_counts",points=points)

    def explanation(self, applied, identifier):
        if applied.method!="model":
            raise ApiError(409,"EXPLANATION_NOT_APPLICABLE","Historical counts have no classifier logit explanation.",next_action="Apply the model ranking method for a Logistic Regression explanation.")
        model=self.r.model();row=contributions(model,self.row(applied,identifier).drop(columns="target")).iloc[0]
        groups={name:row[name.lower().replace(" ","_")+"_contribution"] for name in ["Collision History","Traffic","Calendar","Weather"]}
        probability=next(x["calibrated_probability"] for x in self.view(applied,20)["ranking"] if x["intersection_id"]==identifier)
        return clean(dict(prediction_id=applied.identifier,intersection_id=identifier,intercept=row["intercept"],groups=groups,reconstructed_logit=row["reconstructed_logit"],raw_logit=row["raw_logit"],calibration_slope=model.calibration["slope"],calibration_intercept=model.calibration["intercept"],calibrated_logit=row["calibrated_logit"],calibrated_probability=probability,interpretation="Additive logit diagnostics, not causal contributions or percentages."))

    def export(self, applied, scope, k, identifier, include_outcomes):
        view=self.view(applied,k)
        rows=view["ranking"]
        if scope=="top-k": rows=[r for r in rows if r["selected_top_k"]]
        if scope=="selected":
            if identifier is None: raise ApiError(422,"INTERSECTION_REQUIRED","Selected export requires intersection_id.")
            self.row(applied,identifier);rows=[r for r in rows if r["intersection_id"]==identifier]
        expanded=[]
        targets=applied.features.set_index("intersection_id")["target"]
        for row in rows:
            result={"intersection_id":row["intersection_id"],"prediction_date":str(view["prediction_date"]),"target_date":str(applied.date),"ranking_method":applied.method,"score_kind":view["score_kind"],**row}
            if include_outcomes: result["target"]=int(targets.loc[row["intersection_id"]])
            expanded.append(result)
        stream=io.StringIO(newline="")
        writer=csv.DictWriter(stream,fieldnames=list(expanded[0]));writer.writeheader()
        for row in expanded: writer.writerow({key:safe_cell(value) for key,value in row.items()})
        return stream.getvalue().encode("utf-8"),f"ottawa_{applied.date}_{applied.method}_{scope}.csv"


def safe_cell(value):
    if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@","\t","\r")): return "'"+value
    return value
