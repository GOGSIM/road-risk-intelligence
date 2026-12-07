"""Real reconstruction, reference predictions and acquired local geography."""

import json

import pytest

from road_risk.ottawa.acquisition import acquire_source
from road_risk.ottawa.bootstrap_storage import runtime_path
from road_risk.ottawa.data_readiness import data_readiness, load_prepared
from road_risk.ottawa.geography import geography_status, prepare_geography
from road_risk.ottawa.preparation import build_datasets
from road_risk.ottawa.preparation_verification import cached_verification, verify_generated

pytestmark = [pytest.mark.integration, pytest.mark.slow]


def test_raw_reconstruction_and_all_reference_predictions(local_context):
    context = local_context
    built = build_datasets(context, progress=lambda s: print(s, flush=True))
    assert len(built["datasets"]) == 5
    assert all(r["byte_identity"] for r in built["datasets"])
    result = verify_generated(context, progress=lambda s: print(s, flush=True))
    assert result["reference_observations_compared"] == 727938
    assert result["observations_inferred"] == 727938
    assert result["boundary_gap_rows"] == 666
    assert result["training_rows"] == 242424 and result["training_positives"] == 2470
    for period in result["prediction_verification"]:
        assert period["full_daily_ranking_equal"] and period["top_k_equal"] == [5, 10, 20, 50, 100]
    folder = runtime_path(context, "preparation/generated/ottawa")
    before = {p.name: p.stat().st_mtime_ns for p in folder.iterdir()}
    assert build_datasets(context)["reused"]
    assert cached_verification(context)["verification_reused"]
    assert before == {p.name: p.stat().st_mtime_ns for p in folder.iterdir()}


def test_all_valid_raw_files_reused_without_http(local_context):
    class NeverNetwork:
        def get(self, _):
            pytest.fail("A valid registered raw file must not request the network")
        json = get
    for record in local_context.manifest["raw_data"]:
        result = acquire_source(local_context, record["source_id"], client=NeverNetwork())
        assert result["reused"] and not result["network_requested"]


def test_official_geography_exact_cohort_and_reuse(local_context):
    context = local_context
    path = runtime_path(context, "geography/ottawa/intersections.geojson")
    if not path.is_file():
        pytest.skip("Official WGS84 geometry has not been acquired; run prepare_data.py --geography")
    status = geography_status(context)
    assert status["status"] == "READY"
    assert status["feature_count"] == 666 and status["duplicate_ids"] == 0
    assert not status["missing_ids"] and not status["unexpected_ids"]
    collection = json.loads(path.read_text(encoding="utf-8"))
    assert {f["properties"]["intersection_id"] for f in collection["features"]} == set(load_prepared(context, "cohort"))
    result = prepare_geography(context, client=object())
    assert result["reused"] and not result["network_requested"]
    ready = data_readiness(context)
    assert all(w["status"] == "READY" for w in ready["workflows"].values())
    assert ready["model_artifact"]["status"] == "READY"
