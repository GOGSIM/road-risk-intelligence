"""Read-only verification of the trusted Ottawa artifact and local snapshots.

Run from any directory. No fitting, downloads, or project-file writes occur.
The default checks one row and a complete 666-intersection day from 2019.
--full also compares all 727,938 saved 2018-2020 reference predictions.
Local processed datasets and reference CSVs are required (see README).
"""

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
MODEL = "ottawa_v2_lr_01"
ARTIFACT = ROOT / "artifacts" / "ottawa" / f"{MODEL}.joblib"
METADATA = ARTIFACT.with_name(f"{MODEL}_metadata.json")
CONFIG = ROOT / "configs" / "ottawa" / "frozen_model_config_v2.json"
PREDICTION_COLUMNS = ["raw_logit", "raw_probability", "calibrated_probability"]
KEY_COLUMNS = ["intersection_id", "prediction_date", "target_date"]


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_table(path, **kwargs):
    if not path.is_file():
        raise FileNotFoundError(f"Required local snapshot missing: {path}. See README setup instructions.")
    return pd.read_csv(
        path,
        dtype={"intersection_id": "string"},
        parse_dates=["prediction_date", "target_date"],
        **kwargs,
    )


def predict(artifact, dataset):
    # Same frozen inference calculation as notebook 29; no model fitting.
    features = dataset[artifact["features"]]
    raw_logit = artifact["pipeline"].decision_function(features)
    raw_probability = artifact["pipeline"].predict_proba(features)[:, 1]
    calibration = artifact["calibration"]
    calibrated_probability = 1 / (
        1 + np.exp(-(calibration["slope"] * raw_logit + calibration["intercept"]))
    )
    result = pd.DataFrame(dict(zip(
        PREDICTION_COLUMNS, [raw_logit, raw_probability, calibrated_probability]
    )))
    assert np.isfinite(result.to_numpy()).all()
    assert result["calibrated_probability"].between(0, 1).all()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Compare all local reference predictions")
    args = parser.parse_args()
    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    assert sha256(ARTIFACT) == metadata["artifact_sha256"]
    assert sha256(CONFIG) == metadata["source_config_sha256"]
    # Deserialize only the trusted project artifact after fingerprint checks.
    artifact = joblib.load(ARTIFACT)
    assert artifact["model_version"] == config["model_version"] == metadata["model_version"] == MODEL
    assert artifact["source_config_sha256"] == metadata["source_config_sha256"]
    assert artifact["features"] == config["features"] == metadata["features"]
    assert len(artifact["features"]) == metadata["feature_count"] == 20
    assert len(artifact["pipeline"]["preprocessor"].get_feature_names_out()) == 37
    for key in ["method", "input", "slope", "intercept", "calibration_year"]:
        assert artifact["calibration"][key] == config["calibration"][key] == metadata["calibration"][key]

    test_path = ROOT / "data" / "processed" / "ottawa" / "ottawa_test_2019.csv"
    test = read_table(test_path)
    day = test.loc[test["prediction_date"].eq(test["prediction_date"].min())].copy()
    assert len(day) == day["intersection_id"].nunique() == 666
    single = predict(artifact, day.iloc[:1])
    daily = predict(artifact, day)
    np.testing.assert_allclose(single.to_numpy(), daily.iloc[:1].to_numpy(), rtol=1e-9, atol=1e-10)
    references = read_table(ROOT / "reports" / "ottawa" / "final_test_predictions_2019.csv")
    daily_reference = references.loc[references["prediction_date"].eq(day["prediction_date"].iloc[0])]
    pd.testing.assert_frame_equal(
        day[KEY_COLUMNS + ["target"]].reset_index(drop=True),
        daily_reference[KEY_COLUMNS + ["target"]].reset_index(drop=True), check_dtype=False,
    )
    np.testing.assert_allclose(
        daily.to_numpy(), daily_reference[PREDICTION_COLUMNS].to_numpy(), rtol=1e-9, atol=1e-10
    )
    expected_top = daily_reference.assign(
        intersection_id=day["intersection_id"].to_numpy()
    ).sort_values(["calibrated_probability", "intersection_id"], ascending=[False, True])
    actual_top = daily.assign(intersection_id=day["intersection_id"].to_numpy()).sort_values(
        ["calibrated_probability", "intersection_id"], ascending=[False, True]
    )
    assert actual_top["intersection_id"].head(20).tolist() == expected_top["intersection_id"].head(20).tolist()
    result = {"model_version": MODEL, "artifact_sha256": sha256(ARTIFACT),
              "single_row_verified": True, "daily_rows_verified": len(day),
              "top_20_ranking_verified": True, "reference_rows_verified": 0,
              "retrained": False, "full_raw_to_report_executed": False}
    if args.full:
        verification = pd.read_csv(ROOT / "reports" / "ottawa" / "final" / "model_artifact_verification.csv")
        dataset_files = {2018: config["dataset"], 2019: "ottawa_test_2019.csv", 2020: "ottawa_stress_2020.csv"}
        reference_files = {2018: "calibrated_predictions_2018.csv", 2019: "final_test_predictions_2019.csv",
                           2020: "stress_test_predictions_2020.csv"}
        result["maximum_absolute_prediction_difference"] = 0.0
        for year in [2018, 2019, 2020]:
            dataset_path = ROOT / "data" / "processed" / "ottawa" / dataset_files[year]
            reference_path = ROOT / "reports" / "ottawa" / reference_files[year]
            expected = verification.loc[verification["year"].eq(year)].iloc[0]
            assert sha256(dataset_path) == expected["dataset_sha256"]
            assert sha256(reference_path) == expected["reference_predictions_sha256"]
            data = read_table(dataset_path)
            data = data.loc[data["prediction_date"].dt.year.eq(year)].reset_index(drop=True)
            reference = read_table(reference_path)
            pd.testing.assert_frame_equal(
                data[KEY_COLUMNS + ["target"]], reference[KEY_COLUMNS + ["target"]], check_dtype=False
            )
            actual = predict(artifact, data).to_numpy()
            target = reference[PREDICTION_COLUMNS].to_numpy()
            np.testing.assert_allclose(actual, target, rtol=1e-9, atol=1e-10)
            result["reference_rows_verified"] += len(data)
            result["maximum_absolute_prediction_difference"] = max(
                result["maximum_absolute_prediction_difference"], float(np.max(np.abs(actual - target)))
            )
        assert result["reference_rows_verified"] == 727938
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
