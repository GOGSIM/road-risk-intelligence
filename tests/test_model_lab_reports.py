"""APP-07 minimal read-only adapters preserve registered research identities."""
import shutil
import subprocess

import pandas as pd
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.settings import Settings
from road_risk.ottawa.configuration import sha256


def test_group_and_protocol_reports_are_verified_and_independent(context, tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Aggregate reports must not load a model, acquire data or fit")
    monkeypatch.setattr("backend.resources.load_official_model", forbidden)
    monkeypatch.setattr("road_risk.ottawa.acquisition.HttpClient.get", forbidden)
    monkeypatch.setattr("sklearn.pipeline.Pipeline.fit", forbidden)
    # Confined isolated copy; no datasets or model artifact. Research originals
    # are never mutated by the missing/hash-mismatch cases below.
    root = context.root / ".runtime/verification/app07_tests" / tmp_path.name
    tracked = subprocess.check_output(["git", "ls-files", "reports"], cwd=context.root, text=True).splitlines()
    names = [*context.root.glob("configs/**/*.json"), *(context.root / name for name in tracked if name.endswith(".csv"))]
    names += [context.root / "docs/audit/app01_fingerprints.csv", context.root / "artifacts/ottawa/ottawa_v2_lr_01_metadata.json"]
    names += [context.root / name for name in ["requirements-ottawa.txt", "requirements-ottawa-lock-win32-py311.txt"]]
    for source in names:
        target = root / source.relative_to(context.root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    app = create_app(Settings(repo_root=root))
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        path = "reports/ottawa/error_analysis/final_model_feature_group_contributions.csv"
        response = client.get("/api/v1/evaluation/group-contributions")
        assert response.status_code == 200
        table = response.json()["tables"][0]
        expected = pd.read_csv(context.root / path, float_precision="round_trip")
        assert table["rows"] == expected.to_dict(orient="records")
        assert table["fingerprint"] == sha256(context.root / path)
        assert len(table["rows"]) == 8
        protocol = client.get("/api/v1/evaluation/validation").json()["tables"][-1]
        assert protocol["source"].endswith("temporal_data_protocol.csv")
        assert protocol["fingerprint"] == sha256(context.root / protocol["source"])
        assert len(protocol["rows"]) == 5
        source = root / path
        original = source.read_bytes()
        source.write_bytes(original + b"\n")
        assert client.get("/api/v1/evaluation/group-contributions").status_code == 503
        assert client.get("/api/v1/evaluation").status_code == 200
        source.unlink()
        assert client.get("/api/v1/evaluation/group-contributions").status_code == 503
        source.write_bytes(original)
        assert client.get("/api/v1/evaluation/group-contributions").status_code == 200
        assert app.state.services[0].inference_calls == 0
