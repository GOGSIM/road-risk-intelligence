"""APP-03 failure boundaries use synthetic inputs and never contact providers."""

from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import shutil
import socket
import stat
import subprocess
import sys
from urllib.error import HTTPError
import zipfile

import pandas as pd
import pytest

from road_risk.ottawa import acquisition as acq
from road_risk.ottawa.bootstrap_storage import inspect_snapshot, runtime_path
from road_risk.ottawa.configuration import ContractError, sha256
from road_risk.ottawa.data_readiness import data_readiness, load_prepared, resource_statuses
from road_risk.ottawa.geography import collection_from_arcgis, prepare_geography, validate_geojson
from road_risk.ottawa.preparation import attach_targets, eligible_events, normalize_ids, observation_grid, reconstruct_cohort, road_keys, weather_inputs
from road_risk.ottawa.preparation_verification import cached_verification, compare_tables


@pytest.fixture
def isolated(context, tmp_path):
    for folder in ["configs/application", "reports/ottawa/provenance"]:
        shutil.copytree(context.root/folder, tmp_path/folder)
    (tmp_path/"docs/audit").mkdir(parents=True)
    shutil.copyfile(context.root/"docs/audit/app01_fingerprints.csv", tmp_path/"docs/audit/app01_fingerprints.csv")
    return replace(context, root=tmp_path.resolve())


@pytest.fixture
def source(isolated, monkeypatch):
    body = b"value\r\n1\r\n"
    record = dict(source_id="UNIT", local_path="data/raw/unit.csv", sha256=hashlib.sha256(body).hexdigest(), rows=1, method="direct_csv", download_url="https://hub.arcgis.com/unit.csv")
    monkeypatch.setattr(acq, "load_sources", lambda _: {"UNIT": record})
    monkeypatch.setattr("road_risk.ottawa.bootstrap_storage.schema_columns", lambda *_: ["value"])
    return isolated, record, body


class Response(io.BytesIO):
    status = 200

    def __init__(self, body=b"a,b\n1,2\n", length=None):
        super().__init__(body)
        self.headers = {"Content-Type": "text/csv", "Content-Length": str(len(body) if length is None else length)}

    def geturl(self):
        return "https://hub.arcgis.com/unit.csv"


@pytest.mark.parametrize("url", ["http://maps.ottawa.ca/x", "https://evil.example/x", "https://maps.ottawa.ca.evil.example/x", "https://user:pass@maps.ottawa.ca/x", "https://maps.ottawa.ca:444/x", "https://other.amazonaws.com/x"])
def test_reject_unapproved_source_hosts(url):
    with pytest.raises(ContractError):
        acq.validate_url(url)


@pytest.mark.parametrize("settings", [{"retries": 4}, {"retries": True}, {"timeout": 0}, {"max_bytes": 129*1024*1024}])
def test_http_settings_bounded(settings):
    with pytest.raises(ContractError):
        acq.HttpClient(**settings)


def test_http_retries_timeout_then_success():
    calls, delays = [], []
    def opener(request, timeout):
        calls.append((request, timeout))
        if len(calls) < 3:
            raise socket.timeout()
        return Response()
    payload = acq.HttpClient(opener=opener, sleeper=delays.append).get("https://hub.arcgis.com/unit.csv")
    assert payload.body == b"a,b\n1,2\n"
    assert len(calls) == 3 and delays == [1, 2]
    assert all(timeout == 30 for _, timeout in calls)


def test_slow_trickle_has_an_attempt_deadline(monkeypatch):
    state = {"clock": 0, "calls": 0}
    class Trickle(Response):
        def read1(self, size):
            state["clock"] += 31
            return b"x"
    def opener(*args, **kwargs):
        state["calls"] += 1
        return Trickle(length=100)
    monkeypatch.setattr(acq.time, "monotonic", lambda: state["clock"])
    with pytest.raises(ContractError, match="3 attempt"):
        acq.HttpClient(opener=opener, sleeper=lambda _: None).get("https://hub.arcgis.com/unit.csv")
    assert state["calls"] == 3


@pytest.mark.parametrize("failure", ["partial", "timeout", "404", "oversize"])
def test_http_failures_are_finite(failure):
    calls = []
    def opener(request, timeout):
        calls.append(1)
        if failure == "timeout":
            raise socket.timeout()
        if failure == "404":
            raise HTTPError(request.full_url, 404, "Missing", {}, None)
        return Response(length=100 if failure == "partial" else 1000)
    client = acq.HttpClient(opener=opener, sleeper=lambda _: None, max_bytes=200)
    with pytest.raises(ContractError):
        client.get("https://hub.arcgis.com/unit.csv")
    assert len(calls) == (3 if failure in {"partial", "timeout"} else 1)


@pytest.mark.parametrize("body", [b"", b"<!doctype html><html>login</html>", b' {"error":404}', b"[1,2]", b"\xff\xfe"])
def test_csv_rejects_non_data(body):
    with pytest.raises(ContractError):
        acq.csv_from_response(body)


def zipped(names, *, symlink=False):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name in names:
            info = zipfile.ZipInfo(name)
            if symlink:
                info.create_system = 3
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(info, b"value\n1\n")
    return stream.getvalue()


@pytest.mark.parametrize("names,symlink", [(["../outside.csv"], False), (["/absolute.csv"], False), (["C:/drive.csv"], False), (["safe.csv"], True), (["a.csv", "b.csv"], False), (["text.txt"], False)])
def test_zip_rejects_traversal_links_and_ambiguity(names, symlink):
    with pytest.raises(ContractError):
        acq.csv_from_response(zipped(names, symlink=symlink))


def test_zip_single_csv_without_extraction():
    assert acq.csv_from_response(zipped(["nested/source.csv"])) == (b"value\n1\n", "ZIP_CSV")
    with pytest.raises(ContractError, match="expansion"):
        acq.csv_from_response(zipped(["data.csv"]), max_bytes=2)


def test_install_and_reuse_without_network(source, tmp_path):
    context, record, body = source
    original = tmp_path/"original.csv"
    original.write_bytes(body)
    first = acq.acquire_source(context, "UNIT", candidate=original)
    assert first["status"] == "READY" and not first["network_requested"]
    second = acq.acquire_source(context, "UNIT")
    assert second["status"] == "READY" and second["reused"] and not second["network_requested"]
    assert context.path(record["local_path"]).read_bytes() == body


def test_existing_mismatch_is_never_overwritten(source, tmp_path):
    context, record, body = source
    target = context.path(record["local_path"])
    target.parent.mkdir(parents=True)
    target.write_bytes(b"value\n99\n")
    candidate = tmp_path/"correct.csv"
    candidate.write_bytes(body)
    result = acq.acquire_source(context, "UNIT", candidate=candidate)
    assert result["status"] == "HASH_MISMATCH" and not result["network_requested"]
    assert target.read_bytes() == b"value\n99\n"


def test_upstream_change_is_quarantined(source, tmp_path):
    context, record, _ = source
    candidate = tmp_path/"changed.csv"
    candidate.write_bytes(b"different\n99\n")
    result = acq.acquire_source(context, "UNIT", candidate=candidate)
    assert result["status"] == "HASH_MISMATCH", result.get("error")
    assert not result["schema"]["valid"]
    assert context.path(result["quarantine_path"]).read_bytes() == candidate.read_bytes()
    assert not context.path(record["local_path"]).exists()


def test_partial_or_html_transfer_cannot_install(source):
    context, record, _ = source
    class Client:
        max_bytes = 1000
        def get(self, url):
            return acq.HttpPayload(b"<html>Error</html>", url, "text/csv", 200)
    result = acq.acquire_source(context, "UNIT", client=Client())
    assert result["status"] == "SOURCE_UNAVAILABLE"
    assert not context.path(record["local_path"]).exists()


def test_unavailable_provider_does_not_create_target(source):
    context, record, _ = source
    class Client:
        def get(self, url):
            raise ContractError("HTTP 503: official source unavailable")
    result = acq.acquire_source(context, "UNIT", client=Client())
    assert result["status"] == "SOURCE_UNAVAILABLE" and "503" in result["error"]
    assert not context.path(record["local_path"]).exists()


def test_zip_csv_extension_cannot_hide_html():
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("data.csv", b"<html>Error</html>")
    with pytest.raises(ContractError, match="HTML"):
        acq.csv_from_response(stream.getvalue())


@pytest.mark.parametrize("body", [b"<html>Not JSON</html>", b'{"error":{"code":400}}', b"[]"])
def test_json_endpoint_errors(body):
    client = acq.HttpClient(opener=lambda *args, **kwargs: Response(body))
    with pytest.raises(ContractError):
        client.json("https://maps.ottawa.ca/query")


@pytest.mark.parametrize("key,value", [("sha256", "0"*64), ("local_path", "../outside.csv"), ("rows", 1), ("source_id", "UNREGISTERED"), ("download_url", "https://evil.example/x")])
def test_config_cannot_redefine_research_identity(isolated, key, value):
    path = isolated.root/"configs/application/data_sources.json"
    config = json.loads(path.read_text())
    config["sources"][0][key] = value
    path.write_text(json.dumps(config))
    with pytest.raises(ContractError):
        acq.load_sources(isolated)


def test_runtime_confines_paths(isolated):
    assert runtime_path(isolated, "safe/data.json").is_relative_to(isolated.root/".runtime")
    with pytest.raises(ContractError):
        runtime_path(isolated, "../../reports/file.json")


def test_exact_road_pair_and_id_rules():
    ids = normalize_ids(pd.Series([" 1 ", "0012421", "1.0", "12345678", None]))
    assert ids.iloc[:2].tolist() == ["0000001", "0012421"] and ids.iloc[2:].isna().all()
    keys = road_keys(pd.Series([" Alpha  Road @ Beta", "beta @ alpha road", "A@B@C", "A/B @ C", "20 N OF A @ B", "A @ A"]), "@")
    assert keys.iloc[0] == keys.iloc[1] == "ALPHA ROAD | BETA"
    assert keys.iloc[2:].isna().all()


def test_cohort_excludes_ambiguity_and_future_traffic():
    registry = pd.DataFrame({"GEO_ID": ["1", "2", "3", "4"], "LOCATION_DESCRIPTION": ["A, B", "C, D", "D, C", "E, F"]})
    traffic = pd.DataFrame({"Intersecti": ["B @ A", "A @ B", "A @ B", "C @ D", "E @ F"], "Data_Colle": ["01/06/2016", "01/06/2016", "01/06/2015", "01/01/2016", "01/01/2017"], "All_Motori": [100, 300, 999, 500, 900], "F__Trucks": ["10%"]*5, "F__Truck": [None]*5, "Pedestrian": [20]*5, "Bicycles_N": [5]*5, "Cyclist_No": [None]*5})
    cohort, snapshot = reconstruct_cohort(registry, [traffic], cutoff=pd.Timestamp("2017-01-01"))
    assert cohort["intersection_id"].tolist() == ["0000001"]
    assert snapshot["aadt"].tolist() == [200.]
    assert snapshot["measurement_date"].tolist() == [pd.Timestamp("2016-06-01")]


def test_collision_filter_daily_target_and_boundary_gap():
    raw = pd.DataFrame({"Anom_ID": ["1", "2", "3", "4"], "Geo_ID": ["1", "1", "1", "2"], "Accident_Date": ["2017-01-02"]*4, "Accident_Location": ["02 - Intersection related", "03 - At intersection", "01 - Non intersection", "03 - At intersection"]})
    events = eligible_events({2017: raw}, ("0000001",))
    assert len(events) == 2
    grid = observation_grid(("0000001",), "2017-01-01", "2017-01-02")
    assert attach_targets(grid, events)["target"].tolist() == [1, 0]
    with pytest.raises(ContractError, match="annual"):
        eligible_events({2017: pd.concat([raw, raw.iloc[:1]])}, ("0000001",))
    with pytest.raises(ContractError, match="dates/year"):
        eligible_events({2016: raw}, ("0000001",))


def test_weather_station_and_unique_dates():
    raw = pd.DataFrame({"Climate ID": ["6106001"], "Date/Time": ["2016-12-30"], "Mean Temp (°C)": ["-1"], "Total Precip (mm)": ["0"], "Total Snow (cm)": ["0"]})
    assert weather_inputs([raw])["weather_date"].iloc[0] == pd.Timestamp("2016-12-30")
    with pytest.raises(ContractError, match="station"):
        weather_inputs([raw.assign(**{"Climate ID": "wrong"})])
    with pytest.raises(ContractError, match="Duplicate"):
        weather_inputs([raw, raw])


def response():
    return dict(geometryType="esriGeometryPoint", spatialReference={"wkid": 4326}, features=[dict(attributes={"GEO_ID": "0000001", "LOCATION_DESCRIPTION": "A, B", "INT_RDNAME": "unused"}, geometry={"x": -75.7, "y": 45.4})])


def test_geography_keeps_source_names_and_id_fallback():
    original = response()
    collection = collection_from_arcgis([original], ("0000001",))
    props = collection["features"][0]["properties"]
    assert (props["display_name"], props["primary_road"], props["secondary_road"]) == ("A, B", "A", "B")
    original["features"][0]["attributes"]["LOCATION_DESCRIPTION"] = None
    fallback = collection_from_arcgis([original], ("0000001",))["features"][0]["properties"]
    assert fallback["display_name"] == "Intersection 0000001" and fallback["primary_road"] == ""


@pytest.mark.parametrize("failure", ["crs", "missing_geometry", "missing_id", "duplicate", "unexpected", "transfer", "nan", "axes", "projected", "dynamic"])
def test_geography_rejects_invalid_or_incomplete_points(failure):
    raw = response()
    if failure == "crs": raw["spatialReference"] = {"wkid": 3857}
    if failure == "missing_geometry": raw["features"][0]["geometry"] = None
    if failure == "missing_id": raw["features"] = []
    if failure == "duplicate": raw["features"] *= 2
    if failure == "unexpected": raw["features"][0]["attributes"]["GEO_ID"] = "0000002"
    if failure == "transfer": raw["exceededTransferLimit"] = True
    if failure in {"nan", "axes", "projected"}:
        raw["features"][0]["geometry"] = {"x": float("nan"), "y": 45.4} if failure == "nan" else {"x": 45.4, "y": -75.7} if failure == "axes" else {"x": -8400000, "y": 5600000}
    with pytest.raises(ContractError):
        collection = collection_from_arcgis([raw], ("0000001",))
        if failure == "dynamic":
            collection["features"][0]["properties"]["target"] = 1
            validate_geojson(collection, ("0000001",))


def test_geography_reuse_does_not_contact_provider(monkeypatch, context):
    monkeypatch.setattr("road_risk.ottawa.geography.geography_status", lambda _: {"status": "READY"})
    result = prepare_geography(context, client=object())
    assert result["reused"] and not result["network_requested"]


def test_missing_inputs_keep_aggregate_analytics_available(context, isolated):
    names = ["final/final_model_scorecard.csv", "error_analysis/final_model_coefficients.csv", "calibration_reliability_2018.csv", "final_test_reliability_2019.csv", "stress_test_reliability_2020.csv"]
    for name in names:
        target = isolated.root/"reports/ottawa"/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(context.root/"reports/ottawa"/name, target)
    result = data_readiness(isolated)
    assert len(result["raw_datasets"]) == 16 and len(result["processed_datasets"]) == 5
    assert all(r["status"] == "MISSING" for r in result["raw_datasets"]+result["processed_datasets"])
    assert result["workflows"]["model_lab_analytics"]["status"] == "READY"
    assert result["workflows"]["official_inference_2019"]["status"] == "PREPARATION_REQUIRED"
    assert not result["model_artifact_available"]
    target.write_text("changed")
    assert data_readiness(isolated)["workflows"]["model_lab_analytics"]["status"] == "PREPARATION_REQUIRED"


@pytest.mark.integration
def test_generated_fallback_and_bad_canonical_not_masked(local_context, isolated):
    context = local_context
    name = "ottawa_historical_cohort.csv"
    folder = runtime_path(isolated, "preparation/generated/ottawa")
    folder.mkdir(parents=True)
    shutil.copyfile(context.root/"data/processed/ottawa"/name, folder/name)
    assert len(load_prepared(isolated, "cohort")) == 666
    target = isolated.root/"data/processed/ottawa"/name
    target.parent.mkdir(parents=True)
    target.write_text("intersection_id\n1\n")
    with pytest.raises(ContractError, match="SHA-256"):
        load_prepared(isolated, "cohort")


def test_semantic_comparison_checks_order_missingness_and_values():
    frame = pd.DataFrame({"intersection_id": ["0000001", "0000002"], "value": [1., float("nan")]})
    assert compare_tables(frame, frame.copy())["missing_locations_equal"]
    with pytest.raises(AssertionError):
        compare_tables(frame.iloc[::-1].reset_index(drop=True), frame)
    with pytest.raises(AssertionError):
        compare_tables(frame.fillna(0), frame)


def test_no_cached_proof_without_manifest(isolated):
    assert cached_verification(isolated) is None


@pytest.mark.parametrize("args", [["--source", "bad"], ["--file", "no.csv"], ["--refresh-geography"], ["--check", "--report", "reports/bad.json"]])
def test_cli_rejects_invalid_combinations(context, args):
    result = subprocess.run([sys.executable, str(context.root/"scripts/prepare_data.py"), *args], capture_output=True, text=True)
    assert result.returncode == 2 and "error:" in result.stderr


def test_cli_help_is_data_only(context):
    result = subprocess.run([sys.executable, str(context.root/"scripts/prepare_data.py"), "--help"], capture_output=True, text=True, cwd=context.root.parent)
    assert result.returncode == 0 and "--all" in result.stdout and "--import-source" in result.stdout


def test_cli_json_is_utf8_under_legacy_windows_encoding(context):
    import os
    result = subprocess.run([sys.executable, str(context.root/"scripts/prepare_data.py"), "--check", "--json"], capture_output=True, env={**os.environ, "PYTHONIOENCODING": "cp1252"})
    document = json.loads(result.stdout.decode("utf-8"))
    assert result.returncode in (0, 2)
    assert len(document["readiness"]["raw_datasets"]) == 16
