"""Bounded, versioned resource ownership. No acquisition and no research writes."""
from collections import OrderedDict
from datetime import date
import json
import math
from pathlib import Path
from threading import RLock

import numpy as np
import pandas as pd

from road_risk.ottawa.configuration import load_context, load_official_model, sha256
from road_risk.ottawa.data import load_reference
from road_risk.ottawa.data_readiness import data_readiness, load_prepared, resource_statuses
from road_risk.ottawa.geography import geography_status
from road_risk.ottawa.inference import predict

from .errors import ApiError, unavailable
from .catalog import REPORTS

LIMITATIONS = ["Historical replay only; fixed cohort of 666 intersections, not all Ottawa intersections.",
    "Traffic measurements date from 2015–2016; one weather station; operational reporting delays unverified.",
    "2020 calibration drift and TOP-K selection concentration limit interpretation.",
    "No verified geographic generalization or causal inference; contemporary geometry is not historical continuity.",
    "Data/geography redistribution review remains open; ignored datasets/references are absent in a clean clone."]


def clean(value):
    """Convert undefined research values to null before strict JSON serialization."""
    if isinstance(value, dict): return {str(k):clean(v) for k,v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)): return [clean(v) for v in value]
    if isinstance(value, (pd.Timestamp, date)): return value.isoformat()[:10]
    if value is pd.NA or value is pd.NaT or value is None: return None
    if isinstance(value, np.generic): return clean(value.item())
    if isinstance(value, float) and not math.isfinite(value): return None
    if isinstance(value, pd.Interval): return str(value)
    return value


def records(table):
    return clean(table.to_dict(orient="records"))


class LRU:
    """Owner must hold Resources.lock while accessing private cached objects."""
    def __init__(self, limit): self.limit, self.items = limit, OrderedDict()
    def get(self, key):
        value = self.items.get(key)
        if value is not None: self.items.move_to_end(key)
        return value
    def put(self, key, value):
        self.items[key] = value
        self.items.move_to_end(key)
        while len(self.items)>self.limit: self.items.popitem(last=False)
        return value
    def memo(self, key, factory):
        value=self.get(key)
        return self.put(key,factory()) if value is None else value


class Resources:
    def __init__(self, settings):
        self.settings=settings
        self.lock=RLock()
        self.cache=LRU(settings.resource_cache_size)
        self.periods=LRU(settings.period_cache_size)
        self.days=LRU(settings.daily_cache_size)
        self._context=None
        self.model_failures=set()
        self.inference_calls=0

    def stamp(self, path):
        path=Path(path).resolve()
        if not path.is_relative_to(self.settings.repo_root):
            raise ApiError(503,"UNSAFE_RESOURCE_PATH","A configured resource escapes the repository.",next_action="Restore repository paths and remove escaping symlinks.")
        try:
            s=path.stat()
            return (path.relative_to(self.settings.repo_root).as_posix(), s.st_mtime_ns,s.st_ctime_ns,s.st_size,s.st_ino)
        except FileNotFoundError:
            return (path.relative_to(self.settings.repo_root).as_posix(),None)

    def context_token(self):
        root=self.settings.repo_root
        names=["configs/ottawa/frozen_model_config_v2.json","configs/ottawa/environment_v2.json","configs/ottawa/data_manifest_v2.json","artifacts/ottawa/ottawa_v2_lr_01_metadata.json","reports/ottawa/provenance/final_feature_registry.csv","reports/ottawa/provenance/dataset_schema_registry.csv","reports/ottawa/provenance/integrity_verification.csv","docs/audit/app01_fingerprints.csv"]
        return tuple(self.stamp(root/name) for name in names)

    def context(self):
        with self.lock:
            token=self.context_token()
            if self._context is None or self._context[0]!=token:
                context=load_context(self.settings.repo_root)
                self._context=(token,context)
                self.cache.items.clear();self.periods.items.clear()
            return self._context[1]

    def cohort_directory(self):
        canonical=self.settings.repo_root/"data/processed/ottawa/ottawa_historical_cohort.csv"
        return None if canonical.exists() else self.settings.runtime_dir/"preparation/generated/ottawa"

    def dataset_record(self, name):
        aliases={"cohort":"Fixed historical cohort","extended":"Extended development dataset","test":"Independent test dataset","stress":"Temporal stress dataset"}
        return next(r for r in self.context().manifest["processed_data"] if r["dataset_role"]==aliases[name])

    def data_token(self, name):
        record=self.dataset_record(name)
        canonical=self.settings.repo_root/record["local_path"]
        generated=self.settings.runtime_dir/"preparation/generated/ottawa"/canonical.name
        return (record["sha256"],self.stamp(canonical),self.stamp(generated))

    def dataset(self, name):
        with self.lock:
            key=("data",self.context_token(),name,self.data_token(name),self.data_token("cohort"))
            return self.cache.memo(key,lambda:load_prepared(self.context(),name,runtime_directory=self.settings.runtime_dir))

    def model_key(self):
        c=self.context()
        return ("model",self.context_token(),self.stamp(c.artifact_path),c.metadata["artifact_sha256"],c.metadata["source_config_sha256"])

    def model(self):
        with self.lock:
            key=self.model_key()
            try:
                model=self.cache.memo(key,lambda:load_official_model(self.context()))
                self.model_failures.discard(key)
                return model
            except Exception:
                self.model_failures.add(key)
                while len(self.model_failures)>4: self.model_failures.pop()
                raise

    def readiness(self):
        with self.lock:
            c=self.context()
            names=[c.path(r["local_path"]) for r in c.manifest["raw_data"]+c.manifest["processed_data"]]
            names += [self.settings.runtime_dir/"preparation/generated/ottawa"/Path(r["local_path"]).name for r in c.manifest["processed_data"]]
            names += [p for p in (c.root/"reports/ottawa").rglob("*.csv") if p.is_file()]
            names += [c.artifact_path,c.root/"configs/application/data_sources.json",self.settings.runtime_dir/"geography/ottawa/intersections.geojson",self.settings.runtime_dir/"geography/ottawa/metadata.json"]
            key=("readiness",self.context_token(),tuple(self.stamp(p) for p in names))
            return self.cache.memo(key,lambda:data_readiness(c,runtime_directory=self.settings.runtime_dir))

    def report(self, name):
        if name not in REPORTS:
            raise ApiError(404,"REPORT_NOT_FOUND","Report is outside the fixed research allowlist.")
        with self.lock:
            c=self.context();path=c.path("reports/ottawa/"+name)
            key=("report",self.context_token(),name,self.stamp(path))
            def read():
                state=resource_statuses(c,[path.relative_to(c.root).as_posix()])[0]
                if state["status"]!="READY": raise unavailable(name,state["status"])
                return pd.read_csv(path,float_precision="round_trip"),state["actual_sha256"]
            return self.cache.memo(key,read)

    def report_table(self, name):
        table,fingerprint=self.report(name)
        return dict(source="reports/ottawa/"+name,fingerprint=fingerprint,rows=records(table))

    def geography(self):
        with self.lock:
            c=self.context();folder=self.settings.runtime_dir/"geography/ottawa"
            if not folder.resolve().is_relative_to(self.settings.runtime_dir): raise unavailable("geography","UNSAFE_PATH")
            paths=[folder/"intersections.geojson",folder/"metadata.json",c.root/"configs/application/basemap.json"]
            key=("geo",self.context_token(),tuple(self.stamp(p) for p in paths),self.data_token("cohort"))
            def read():
                state=geography_status(c,runtime_directory=self.settings.runtime_dir)
                if state["status"]!="READY": raise unavailable("geography",state["status"])
                geo=json.loads(paths[0].read_text(encoding="utf-8"));meta=json.loads(paths[1].read_text(encoding="utf-8"))
                geo.update(fingerprint=state["actual_sha256"],provenance={k:meta[k] for k in ["source_provider","official_layer_url","acquisition_started_at","acquisition_completed_at","crs","coordinate_order","licence_status","licence_url","redistribution_status","limitations"]},attribution=meta["attribution"],basemap=json.loads(paths[2].read_text(encoding="utf-8")))
                return geo
            return self.cache.memo(key,read)

    def period_predictions(self, year):
        with self.lock:
            c=self.context();name={2018:"extended",2019:"test",2020:"stress"}[year]
            reference={2018:"calibrated_predictions_2018.csv",2019:"final_test_predictions_2019.csv",2020:"stress_test_predictions_2020.csv"}[year]
            ref=c.root/"reports/ottawa"/reference
            key=("period",year,self.context_token(),self.model_key(),self.data_token(name),self.data_token("cohort"),self.stamp(ref))
            def read():
                if ref.is_file() and self.cohort_directory() is None:
                    return load_reference(c,year),"verified_reference_predictions",sha256(ref)
                data=self.dataset(name)
                data=data.loc[data["prediction_date"].dt.year.eq(year)].copy()
                self.inference_calls+=1
                output=predict(self.model(),data.drop(columns="target"))
                output["target"]=data["target"].to_numpy()
                output["collisions_365d"]=data["collisions_365d"].to_numpy()
                return output,"inference_on_verified_prepared_features",self.dataset_record(name)["sha256"]
            return self.periods.memo(key,read)

    def close(self):
        with self.lock:
            self.cache.items.clear();self.periods.items.clear();self.days.items.clear();self._context=None
