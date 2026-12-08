"""Additional filesystem and prepared-input boundaries of the local API."""
import json
import io
import os
from pathlib import Path
import shutil
import subprocess
import uuid
import zipfile

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.settings import Settings


def test_runtime_symlink_escape(context):
    folder=context.root/".runtime/verification/app04_symlinks"/uuid.uuid4().hex[:8]
    folder.mkdir(parents=True)
    link=folder/"escape"
    target=context.root/"configs"
    try:
        link.symlink_to(target,target_is_directory=True)
    except OSError:
        # Windows directory junctions require no developer-mode symlink privilege.
        result=subprocess.run(["cmd","/c","mklink","/J",str(link),str(target)],capture_output=True)
        assert result.returncode==0,result.stderr.decode(errors="replace")
    with pytest.raises(ValueError,match="escapes"):
        Settings(runtime_dir=link)


@pytest.mark.integration
def test_prepared_inference_and_curve_fallback_without_references(local_context):
    context=local_context
    # Isolate current tracked HEAD, then explicitly stage verified generated
    # copies. This adapter test does not claim another upstream acquisition.
    root=context.root/".runtime/verification/app04_generated"/uuid.uuid4().hex[:8]
    root.mkdir(parents=True)
    archive=subprocess.check_output(["git","archive","--format=zip","HEAD"],cwd=context.root)
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle: bundle.extractall(root)
    assert not list((root/"data/processed").rglob("*.csv"))
    assert not (root/"reports/ottawa/final_test_predictions_2019.csv").exists()
    generated=root/".runtime/preparation/generated/ottawa";generated.mkdir(parents=True)
    for record in context.manifest["processed_data"]:
        shutil.copyfile(context.path(record["local_path"]),generated/Path(record["local_path"]).name)
    geo=root/".runtime/geography/ottawa";geo.mkdir(parents=True)
    for name in ["intersections.geojson","metadata.json"]:
        shutil.copyfile(context.root/".runtime/geography/ottawa"/name,geo/name)
    with TestClient(create_app(Settings(repo_root=root)),base_url="http://127.0.0.1:8000") as client:
        response=client.post("/api/v1/predictions",json=dict(period=2019,target_date="2019-01-02"))
        assert response.status_code==200 and len(response.json()["ranking"])==666
        pid=response.json()["prediction_id"];identifier=response.json()["ranking"][0]["intersection_id"]
        history=client.get(f"/api/v1/intersections/{identifier}/history?prediction_id={pid}&days=365")
        assert history.status_code==200 and history.json()["points"][-1]["target_date"]=="2019-01-02"
        curves=client.get("/api/v1/evaluation/curves?period=2019")
        assert curves.status_code==200 and curves.json()["provenance"]=="inference_on_verified_prepared_features"
        assert len(curves.json()["reliability"])==10
        state=client.get("/api/v1/status").json()
        assert state["readiness"]["workflows"]["model_lab_analytics"]["full_prediction_curves"]=="REFERENCE_PREDICTIONS_NOT_READY"
        assert client.get("/api/v1/intersections").status_code==200
