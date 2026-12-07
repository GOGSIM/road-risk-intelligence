"""Fixtures use synthetic unit data; local research is explicitly integration-only."""

from pathlib import Path
import csv
import hashlib

import numpy as np
import pandas as pd
import pytest

from road_risk.ottawa import load_context, load_official_model


@pytest.fixture(scope="session")
def context():
    return load_context()


@pytest.fixture(scope="session")
def official(context):
    return load_official_model(context)


@pytest.fixture
def synthetic(context):
    """Clearly synthetic numbers, never used as official predictions/references."""
    dates = pd.to_datetime(["2018-01-01", "2018-01-01", "2018-01-02", "2018-01-02"])
    table = pd.DataFrame({name: np.zeros(4, dtype=float) for name in context.features})
    table["intersection_id"] = pd.Series(["0000001", "0000002"] * 2, dtype="string")
    table["prediction_date"] = dates
    table["target_date"] = dates + pd.Timedelta(days=1)
    table["month"] = 1.
    table["day_of_week"] = [1., 1., 2., 2.]
    table["aadt"] = [100., 200., 100., 200.]
    table["traffic_measurement_age"] = 400.
    table["target"] = [1, 0, 0, 1]
    return table


@pytest.fixture(scope="session")
def local_context(context):
    """Skip missing snapshots explicitly; mismatched present files must fail."""
    manifest_paths = [r["local_path"] for r in context.manifest["raw_data"] + context.manifest["processed_data"]]
    refs = ["reports/ottawa/calibrated_predictions_2018.csv", "reports/ottawa/final_test_predictions_2019.csv", "reports/ottawa/stress_test_predictions_2020.csv"]
    missing = [p for p in manifest_paths + refs if not (context.root / p).is_file()]
    if missing:
        pytest.skip("Missing local research snapshots (APP-03 preparation required): " + ", ".join(missing))
    return context


@pytest.fixture(scope="session", autouse=True)
def preserve_existing_research(context):
    """Every test run verifies original present research bytes before/after.

    pyproject.toml is intentionally changed for test configuration. Missing local
    snapshots are handled by integration fixtures; they are not certified here.
    """
    with (context.root / "docs/audit/app01_fingerprints.csv").open(encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream))
    fingerprints = {}
    for row in records:
        if row["path"] == "pyproject.toml":
            continue
        path = context.root / row["path"]
        if path.is_file():
            with path.open("rb") as stream:
                value = hashlib.file_digest(stream, "sha256").hexdigest()
            # Ordinary Git text checkout may legitimately normalize LF/CRLF.
            # Registered Ottawa files must match exact bytes in all checkouts.
            if row["registered_sha256"]:
                assert value == row["registered_sha256"], row["path"]
            fingerprints[path] = value
    yield
    for path, expected in fingerprints.items():
        with path.open("rb") as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == expected, str(path)
