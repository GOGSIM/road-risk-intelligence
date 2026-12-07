# Road Accident Risk Intelligence

## Project Overview

An applied machine learning research project for ranking Ottawa intersections by the probability of at least one reported eligible collision on the next day. It studies rare-event classification, temporal validation, probability calibration and daily risk prioritization for analysts conducting road-safety review. Predictions support human investigation; they do not establish causal risk factors or guarantee accident prevention.

The current research model is **Calibrated Logistic Regression**, version `ottawa_v2_lr_01`. All Ottawa modelling experiments were developed in Jupyter notebooks. The earlier Toronto V1 research remains in the repository.

## Project Status

The Ottawa V2 modelling phase is complete: data preparation, feature engineering, baseline and ensemble comparisons, temporal optimization, ablation, sigmoid calibration, independent evaluation, stress testing, error analysis, model serialization, Windows environment verification and data provenance are present.

The repository includes research code, aggregate reports, a frozen configuration, a fitted model and a read-only [artifact verification script](scripts/verify_ottawa_artifact.py). Local data is required for verification and experiment reproduction.

An interactive local application, geographic visualization, reusable training and inference commands, a simplified local launch and Model Lab are **planned**. There is currently no application, API or deployment.

**Publication status:** datasets and eight detailed prediction/intersection reports are excluded from Git. New notebooks 19–31 have cleared outputs. Source-data samples were also found in the existing history of notebooks 17–18; pushing this history is on hold pending resolution. See the [repository audit](reports/ottawa/audit/REPOSITORY_AUDIT.md).

## Data & Prediction Task

| Property | Ottawa V2 contract |
| --- | --- |
| Geography | Ottawa, Canada |
| Prediction unit | Intersection-day |
| Cohort | 666 fixed historical intersections |
| Horizon | One day: `target_date = prediction_date + 1 day` |
| Target | At least one reported eligible intersection collision on `target_date` |
| Eligibility | Source location categories `02 - Intersection related` and `03 - At intersection`, matched to cohort identifiers |
| Collision history | 2013–2020 |
| Traffic snapshots | 2015–2016 measurements |
| Weather | OTTAWA INTL A, station 49568, Climate ID 6106001; 2016–2019 snapshots |
| Final inputs | 20 original features; 37 transformed features |

Feature groups cover calendar variables, historical and rolling collision counts, traffic volumes and measurement age, lagged weather, missingness/freezing indicators, and logarithmic traffic/history transforms. The [feature registry](reports/ottawa/provenance/final_feature_registry.csv) specifies the exact contract, units and availability rules.

Collision history precedes the prediction date. Calendar variables describe the known next target date. Weather uses a two-day lag; traffic is fixed from earlier measurements. These are historical availability assumptions: actual publication delays have not been verified. A historical event date does not prove that the record was operationally available that day.

## Methodology

| Period | Role | Evaluated rows |
| --- | --- | ---: |
| 2013–2016 | Historical warm-up and earlier traffic measurements | — |
| 2017 | Fit preprocessing and the final classifier | 242,424 |
| 2018 | Development validation, model selection and sigmoid calibration | 242,424 |
| 2019 | Independent final test of the frozen model | 242,424 |
| 2020 | Temporal stress test | 243,090 |

The [temporal protocol](reports/ottawa/provenance/temporal_data_protocol.csv) records exact boundaries. Evaluation prediction dates run from January 1 through December 30; targets run from January 2 through December 31. Training excludes the 2017-12-31 prediction boundary to keep its next-day target outside development validation.

Optimization uses expanding temporal training windows with validation windows July–August, September–October and November–December 2017. Preprocessing is fitted within training folds. Hyperparameter tuning, feature engineering and ablation compare constant/Dummy, historical collision risk, Logistic Regression, Decision Tree, Random Forest and Histogram Gradient Boosting models.

Logistic Regression was selected using development results and temporal CV, considering simplicity and interpretability alongside performance. Its classifier uses `C=0.1`, balanced class weights and the frozen preprocessing contract. Sigmoid calibration maps its raw logit using parameters fitted on 2018. Positive calibration slope preserves ranking. Exact settings are in [frozen_model_config_v2.json](configs/ottawa/frozen_model_config_v2.json).

**2018 is development data and in-sample calibration evaluation, not an independent test.** Neither 2019 nor 2020 was used for additional model tuning. Those holdouts have now been inspected; future decisions informed by their results require fresh independent confirmation.

Evaluation emphasizes Average Precision (AP), AP/prevalence lift, ROC-AUC, daily TOP-K precision and recall, Brier score and log loss. TOP-20 selects 20 of 666 intersections each day (3.003% coverage). Micro Recall@20 pools captured positives across all days; macro recall averages daily recall and is a different quantity.

## Results

Values are rounded from the saved [final model scorecard](reports/ottawa/final/final_model_scorecard.csv).

| Metric | Development / calibration 2018 | Independent test 2019 | Stress test 2020 |
| --- | ---: | ---: | ---: |
| Average Precision | 0.051825 | 0.056418 | 0.043150 |
| ROC-AUC | 0.837184 | 0.838782 | 0.844720 |
| AP lift vs prevalence | 5.337× | 5.425× | 6.724× |
| Micro Recall@20 | 21.62% | 21.98% | 25.64% |
| Precision@20 | 6.99% | 7.61% | 5.48% |
| Brier score | 0.009390 | 0.010027 | 0.006327 |
| Log loss | 0.046578 | 0.049048 | 0.034410 |

On 2019, historical-risk baseline AP is 0.051851 versus 0.056418 for the selected model. TOP-20 captures 554 of 2,521 positives, compared with 548 for historical risk. The improvement in daily capture is modest despite the AP gain. See the [independent comparison](reports/ottawa/final/final_independent_model_comparison.csv).

Calibration improves the raw class-balanced probabilities, but drifts over time: predicted/observed positive ratios are approximately 1.069 in 2019 and 1.815 in 2020. A lower 2020 Brier score also reflects lower prevalence; it does not establish better calibration across periods.

Ranking is concentrated: only 27 intersections in 2019 and 29 in 2020 are ever selected in TOP-20. Common daily calendar/weather effects do not change within-day ordering in this additive logistic model. See [coverage](reports/ottawa/error_analysis/intersection_coverage_analysis.csv) and [ranking invariance](reports/ottawa/error_analysis/daily_ranking_invariance.csv).

![Ottawa temporal evaluation](reports/ottawa/figures/final_temporal_model_performance.png)

## Repository Structure

```text
notebooks/                 Toronto V1 (01–16), Ottawa V2 (17–31)
src/road_risk/             Existing Toronto data preparation package
scripts/                   Read-only Ottawa artifact verification
configs/ottawa/             Selected/frozen model, environment and data manifests
artifacts/ottawa/           Fitted joblib pipeline and model metadata
reports/ottawa/             Aggregate modelling, calibration and holdout reports
  error_analysis/           Segment, ranking and interpretation diagnostics
  final/                    Experiment archive, scorecard, artifact/environment checks
  provenance/               Source registry, attribution, schemas and fingerprints
  audit/                    Finalization audit and publication inventory
data/raw/                  Official source snapshots, local only
data/processed/             Reconstructed datasets, local only
requirements-ottawa.txt     Nine pinned direct dependencies
requirements-ottawa-lock-win32-py311.txt
                           Recorded Windows dependency lock
```

The [report guide](reports/ottawa/README.md) explains report ownership and caveats. Existing paths are retained so notebooks and fingerprints remain valid.

## Getting Started

### Environment

The verified environment is **CPython 3.11.7 on Windows**. `pyproject.toml` declares a broader package range, but Ottawa reproducibility has only been verified on the recorded Python/Windows combination. The lock is platform specific; macOS and Linux still require testing.

From the repository root in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ottawa-lock-win32-py311.txt
.\.venv\Scripts\python.exe -m pip check
```

Use the 3.11.7 interpreter for an exact match; `py -3.11` alone may select a different patch version. The alternative `requirements-ottawa.txt` pins nine direct packages, but does not freeze every transitive dependency. Do not upgrade packages before attempting the recorded reproduction.

### Required local data

Obtain snapshots from the source links in the [data source registry](reports/ottawa/provenance/data_source_registry.csv), subject to their terms. It includes catalogue references and direct climate download endpoints; no automated setup downloader exists.

Expected files under `data/raw/ottawa/`:

- `collisions/collisions_2013.csv` through `collisions/collisions_2020.csv`;
- `intersections/intersections.csv`;
- `traffic/traffic_2015.csv` and `traffic/traffic_2016.csv`;
- `weather/weather_2016.csv` through `weather/weather_2019.csv`.

Compare exact sizes and SHA-256 values with the [raw manifest](reports/ottawa/provenance/raw_data_manifest.csv). An updated official download may differ from the original historical snapshot. Do not silently replace a fingerprinted local snapshot or claim exact reproduction from a different download.

The five generated files under `data/processed/ottawa/` are `ottawa_historical_cohort.csv`, `ottawa_development_2017_2018.csv`, `ottawa_development_2017_2018_extended.csv`, `ottawa_test_2019.csv` and `ottawa_stress_2020.csv`. See the [processed manifest](reports/ottawa/provenance/processed_data_manifest.csv). Reference predictions are local-only CSVs generated by notebooks 23–24 and 26. A fresh clone alone cannot perform data-backed verification.

### Verify the existing model

With local processed data and reference predictions in place:

```powershell
.\.venv\Scripts\python.exe scripts/verify_ottawa_artifact.py
.\.venv\Scripts\python.exe scripts/verify_ottawa_artifact.py --full
```

The default verifies trusted artifact/config fingerprints, one row, one complete 2019 day and TOP-20 against saved references. `--full` also checks dataset/reference fingerprints and all 727,938 evaluation rows from 2018–2020. Both commands only read project files. Load only the trusted project joblib artifact: deserialization reconstructs Python objects.

### Reproduce research experiments

Open notebooks in a Jupyter-capable editor and select the `.venv` kernel. Set the working directory to `notebooks/`; earlier notebooks use relative `../data` and `../reports` paths. The pinned environment includes `ipykernel`, not a standalone JupyterLab frontend.

| Notebooks | Purpose / generated outputs |
| --- | --- |
| 17–18 | Feasibility, cohort and original development table |
| 19–20 | Baselines, ensembles, initial tuning and ablation |
| 21–22 | Temporal optimization and extended feature table |
| 23–24 | Final selection, development predictions and calibration |
| 25–26 | Independent datasets, frozen evaluation and stress test |
| 27 | Error analysis, interpretation and report restoration checks |
| 28–29 | Experiment archive, scorecard and model serialization |
| 30–31 | Clean environment verification and data provenance |

Use this dependency order in a separate research checkout with copies of the required snapshots. Notebooks write reports, and several reconstruct and fit the frozen model. Notebook 29 overwrites the artifact; notebook 30 installs a temporary clean environment and retrains the fixed pipeline. These are research reproduction steps. Preserve the existing artifact and manifests before running them. Historical notebooks 13 and 21 had saved kernel-crash outputs; a fresh complete Run All has not been certified.

## Reproducibility

Pinned requirements, the platform lock, frozen configuration, fitted model metadata and [data manifest](configs/ottawa/data_manifest_v2.json) record the environment and snapshot fingerprints. `.gitattributes` preserves fingerprinted Ottawa CSV/JSON/dependency bytes across Git line-ending settings.

Saved reports from notebooks 29–30 record a serialization round-trip and 727,938 reference rows, plus 1,455,876 loaded-artifact/retrained-pipeline row comparisons in a clean Windows environment. Nine direct dependencies are documented. These are historical recorded checks; clean installation and retraining were not repeated during finalization.

The finalization audit independently rechecked all 50 registered fingerprint checks, 12 provenance report hashes, artifact/config agreement, single-row and 666-row daily inference, and all 727,938 saved predictions. It also checked notebook 27 metadata normalization and notebook 31 deterministic CSV byte export on local copies. See the [audit](reports/ottawa/audit/REPOSITORY_AUDIT.md) for scope and limitations.

**A full raw-to-report run has not been performed or certified.** Exact raw snapshot reacquisition, notebook Run All, clean installation in this audit, and macOS/Linux compatibility remain unverified.

## Data Sources & Licensing

Contains information licensed under the Open Government Licence – City of Ottawa. Based on Environment and Climate Change Canada data. This independent research project is not endorsed by either provider.

Source references and dataset-specific evidence are in [DATA_SOURCES_AND_ATTRIBUTION.md](reports/ottawa/provenance/DATA_SOURCES_AND_ATTRIBUTION.md) and the [source registry](reports/ottawa/provenance/data_source_registry.csv). Read the [Ottawa licence reference](https://ottawa.ca/en/city-hall/open-transparent-and-accountable-government/open-data/open-data-licence-version-20) and [ECCC data licence](https://climate.weather.gc.ca/prods_servs/attachment1_e.html) alongside specific dataset terms. The Ottawa URL did not resolve through the audit web reader; its applicability to the exact historical intersection layer remains unresolved.

Public access alone is not redistribution permission. ECCC redistribution has attribution and downstream agreement conditions. Raw files should be obtained from official sources. Processed data and detailed row-level reports remain local pending licensing/privacy review. Provenance completion does not grant publication approval: the saved [publication review](reports/ottawa/provenance/publication_review.csv) remains a historical pending-review snapshot, supplemented by the [finalization review](reports/ottawa/audit/REPOSITORY_AUDIT.md#data-licensing--publication-review).

No source-code `LICENSE` has been selected in this repository. No third-party dataset is relicensed by the project, and this README does not grant dataset redistribution rights.

## Limitations

- The fixed historical cohort does not represent every Ottawa intersection; contemporary identifiers do not prove historical continuity.
- Coverage ends in 2020. Live operation requires updated, validated inputs.
- Traffic measurements are old, and weather comes from a single station.
- Operational publication delays are unverified; lag rules are assumptions.
- Calibration drifts, especially in the 2020 stress period.
- TOP-K is concentrated on a small subset; many positive locations are missed.
- Common calendar/weather contributions do not change within-day ranking.
- Independent generalization to unseen intersections or another city is unproven.
- Predictions do not establish causality or accident prevention effects.
- Local data, redistribution review and platform testing limit reproduction from a fresh clone.

## Development History

Toronto V1 (notebooks 01–16) established the initial KSI pilot, data preparation, baseline modelling, temporal validation and 2019 evaluation. Ottawa V2 (17–18) introduced a new reported-collision task and cohort. Notebooks 19–31 expanded research through optimization, independent temporal evaluation, interpretation, serialization, environment verification and provenance. Toronto and Ottawa targets and results should not be pooled.

## Future Development

The next phase is a downloadable local ML application. A proposed **Risk Explorer** would provide an Ottawa map, historical date selection, risk scores, TOP-K, intersection details, risk history and historical-baseline comparison. A proposed **Model Lab** would support controlled training experiments, model comparison, evaluation and calibration diagnostics.

Streamlit, PyDeck and Plotly are candidates, not an approved or implemented stack. All 666 cohort members have finite coordinate attributes, but their CRS has not been verified. The current ArcGIS service geometry CRS does not establish the CRS of saved coordinate attributes. Data redistribution, coordinate validation, reusable ML interfaces and Windows/macOS testing must precede a simple cross-platform application launch.
