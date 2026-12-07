# Repository audit — APP-01

Audit date: 2026-12-07. Scope: repository audit and application foundation only.
Baseline branch: `main`; baseline HEAD: `6706e98a4327bf44bba3dbb6ba8d657ce44e552b`.
Target application version: V1.0; official model: `ottawa_v2_lr_01`.

Requirements: [application specification](APPLICATION_SPEC.md),
[implementation roadmap](IMPLEMENTATION_ROADMAP.md). Decisions:
[architecture](ARCHITECTURE.md). Progress: [implementation status](IMPLEMENTATION_STATUS.md).
The earlier [research finalization audit](../reports/ottawa/audit/REPOSITORY_AUDIT.md)
is historical evidence, distinct from this application audit.

## Initial state and prerequisites

`git branch --show-current`, `git log -6 --oneline`, `git status --porcelain=v1`,
`git diff --stat` and `git diff --cached --stat` showed a research repository on
`main`, with no staged or unstaged tracked changes. Only `docs/` was untracked:
the application specification, roadmap and the two approved PNG references.
They are intentional inputs and are included in the foundation commit unchanged.
No `AGENTS.md` was found in the repository or its ancestor directories.

Recent history includes `6706e98` (research README), `2c9ab32` (environment and
provenance), `447f214` (scorecard/artifact), `486458a` (interpretation) and
`9fd19e2` (independent evaluation). These are existing commits, not application
implementation evidence. Remote HEAD/push state was not checked in APP-01;
the earlier audit records authentication and publication limitations.

No application foundation/status documents or frontend/backend implementation
existed. APP-01 was not already complete. The completed research, manifests,
trusted model and local datasets satisfy the local prerequisites for this audit.
The existing verifier is reused; there is no duplicate verification or ML package.

| Area | Observed state | Engineering implication |
| --- | --- | --- |
| `notebooks/` | 31 notebooks; Toronto 01–16, Ottawa 17–31 | Preserve source and outputs; read code without Run All |
| `src/road_risk/` | Two package initializers and two Toronto data modules | Extend the existing package for Ottawa; do not import the writing construction module |
| `data/` | Raw/interim/processed lifecycle guide, placeholders and local datasets | Source snapshots and generated data are ignored, not clone contents |
| `reports/` | Toronto validation/evaluation, Ottawa aggregate/final/error/provenance/audit reports; eight ignored detailed CSVs | Reuse existing results and keep row-level publication restrictions |
| `configs/ottawa/` | Selected configs, frozen config, environment and data manifests | Official read-only contracts, not editable application settings |
| `artifacts/ottawa/` | Official Joblib and metadata, both tracked | Trusted reference loading only after hash checks |
| `scripts/` | `verify_ottawa_artifact.py` | Existing read-only smoke/full verification; no launcher/bootstrap |
| `docs/` | Specification, roadmap and two design PNGs, initially untracked | Reviewed inputs now committed together with APP-01 outputs |
| `tests/`, `frontend/`, `backend/`, `experiments/` | Absent | Intentionally not created as empty scaffolding |
| `pyproject.toml` | Package 0.1.0, setuptools build, src discovery, Python >=3.11,<3.14; no runtime dependency list | Packaging metadata is not the reproducible ML environment |

## Approved visual references

Both images were opened and visually inspected at their actual 1280×720 size:
[Risk Explorer](design/risk_explorer.png) and [Model Lab](design/model_lab.png).
Their filenames end in `.png`, but file signatures identify JPEG/JFIF content.
Keep the approved filenames and original bytes; future tooling must detect the
actual format rather than assume PNG encoding from the extension.
Risk Explorer has a slim header and prediction toolbar, narrow ranked list,
dominant map, floating details panel and lower action/status bar. Model Lab has
the same shell, left vertical navigation, compact KPI strip, three analytical
plots and an experiment table. Both use a warm neutral background, thin borders,
restrained rounding, dark controls and terracotta selection/accent colors.

The images are layout references. Model Lab's `PR-AUC`, `Recall @ Top-5%`,
`Deployed`, XGBoost row, 37 input features, speed/hour/holiday features and numeric
metrics are not approved scientific outputs. Use Average Precision, Micro
Recall@20, frozen/artifact verification status, the 20-input/37-transformed
contract and actual reports. Risk Explorer's illustrated marker locations and
22.11% example are not measured geographic or prediction data.

## Existing ML components and extraction map

`src/road_risk/data/events.py::build_event_table` checks Toronto event IDs,
required columns and event-level consistency, deduplicates events and parses
dates. Its Toronto schema and KSI semantics cannot be used as an Ottawa loader.
Its validation approach is reusable conceptually.

`src/road_risk/data/build_intersection_day.py` is a Toronto W04 batch script:
street normalization, signal matching/activation checks, KSI next-day targets,
historical KSI and a 2018 grid. It reads inputs, prints and writes CSVs at module
scope; importing it is unsafe for a read-only application. It also converts IDs
to integers. Keep it intact as historical Toronto code rather than adapting its
target or ID handling for Ottawa.

`scripts/verify_ottawa_artifact.py` has reusable examples in `sha256`, `read_table`
and `predict`, but its main role is verification. It resolves paths from the
script location, verifies artifact/config hashes before deserialization, checks
feature/calibration agreement, compares one row and a complete day and verifies
TOP-20. Its `--full` branch checks all three evaluation periods. APP-02 should
extract core behavior from research and keep this verifier as a reference check.

| Future component in proposed `src/road_risk/ottawa/` | Actual implementation sources | APP-02 work / preservation constraint |
| --- | --- | --- |
| Dataset loading and schema validation | Notebooks 18, 25, 29–31; verifier `read_table`; provenance schema registry | Extract explicit loaders; preserve string IDs, date types, schema and snapshot identity |
| Cohort, eligible events and base dataset construction | 17 feasibility; 18 matching/grid/targets; 25 independent and stress construction | Preserve the 666-ID cohort and eligible collision definitions; APP-03 orchestrates acquisition/preparation |
| History features | 18 historical windows; 22 reconstruction; 25 `build_historical_features` | Preserve strict history before prediction date and left-boundary search semantics |
| Traffic, calendar and weather | 18 snapshots/weather lag; 25 `build_traffic_features`, `build_weather_features`, `build_remaining_features` | Preserve pre-2017 traffic snapshot, target-date calendar, two-day weather lag and missingness |
| Extended/nonlinear features | 22 extended dataset; 23 final selection; 25 remaining features | Official model uses only frozen 20-feature selection; do not add every explored extended feature |
| Temporal validation | 19–21 development masks; 21/23 expanding windows; 25/30 frozen training selection | Training target date < 2018-01-01; folds use target boundaries and fit preprocessing inside folds |
| Preprocessing | 19 initial pipelines; 23 `build_logistic_pipeline` / `build_ensemble_pipeline`; 29 final pipeline; frozen config | Median + scaling for numerical, most-frequent + one-hot for categorical, most-frequent for binary; preserve 37 transformed columns |
| Official training | 23 final LR selection; 29 serialization; 30 isolated retraining procedure | Frozen 2017 classifier, C=0.1, balanced weights, seed 42; separate generated result from official artifact |
| Custom model training | 19 LR/DT; 20 ensembles; 21 optimization; 23 final family comparison | Reuse investigated LR, DT, RF and histogram gradient boosting; 2017/2018 tuning only |
| Probability calibration | 24 sigmoid fit; frozen config; 26/29/30 inference | Preserve 2018 slope/intercept; distinguish restoration from fitting; never apply official LR calibration to unrelated experiments |
| Trusted loading and inference | 29 `predict_from_artifact` and `verify_artifact_predictions`; verifier `predict`; 30 checks | Extract independently of web frameworks; verify full reference equivalence |
| Daily ranking and historical baseline | 19/23 evaluators; 26 `evaluate_top_k`; 29/30 daily examples; verifier TOP-20 | Descending score then ascending string ID; baseline `collisions_365d`; explicit rank/percentile output is future work |
| Evaluation | 23 `evaluate_model`; 24 `evaluate_probabilities`; 26 `evaluate_predictions` / `evaluate_top_k`; 28 scorecard | Preserve AP/ROC-AUC, macro vs micro recall, zero-positive-day semantics, calibration diagnostics and K values |
| Interpretation and error analysis | 27 `evaluate_segment`, `build_segment_report`, coefficient and additive group decomposition | Extract raw-logit reconstruction; keep calibrated transform separate; no causal claims |
| Report/archive adapters | 28 experiment table/source registry; final scorecard; 27 diagnostics | Backend later reads official summaries without refitting notebooks |
| Environment/provenance verification | 30 dependency audit; 31 fingerprint/schema/lineage registries | Reuse contracts and attribution; writing/installing notebook cells do not run on application startup |

This covers notebooks 17–31 individually: 17 feasibility, 18 construction,
19 baseline, 20 ensembles, 21 temporal optimization, 22 extended features,
23 selection, 24 calibration, 25 independent/stress construction, 26 evaluation,
27 interpretation/errors, 28 archive/scorecard, 29 artifact, 30 environment and
31 provenance. Code cells were inspected as JSON/text; none was executed or edited.
Most Ottawa logic is still notebook-local, including preprocessing factories,
temporal validation, training and interpretation. Only the standalone verifier
offers currently callable Ottawa inference helpers; this is not a reusable ML Core.

## Official research identity and integrity

The frozen config, metadata, data/environment manifests and scorecard agree on
`ottawa_v2_lr_01`, calibrated Logistic Regression, cohort 666, 20 ordered input
features, 37 transformed features, training 2017, development/calibration 2018,
independent test 2019 and stress test 2020. Metadata records 242,424 training
observations and 2,470 positives. Sigmoid slope is `0.9409779249105468` and
intercept `-4.780606708634855`. No scientific parameter was changed.

| Reference file | Local / Git / clean baseline clone | Registered fingerprint evidence |
| --- | --- | --- |
| `configs/ottawa/frozen_model_config_v2.json` | Present / tracked / yes | Metadata, environment, integrity registry; MATCH |
| `configs/ottawa/environment_v2.json` | Present / tracked / yes | Before/after SHA-256 and HEAD byte comparison; no self-hash claim |
| `configs/ottawa/data_manifest_v2.json` | Present / tracked / yes | Before/after SHA-256 and HEAD byte comparison; no self-hash claim |
| `artifacts/ottawa/ottawa_v2_lr_01.joblib` | Present / tracked / yes | Metadata/environment/integrity registry; MATCH |
| `artifacts/ottawa/ottawa_v2_lr_01_metadata.json` | Present / tracked / yes | Before/after SHA-256 and HEAD byte comparison |
| `reports/ottawa/final/final_model_scorecard.csv` | Present / tracked / yes | Metadata/integrity registry; MATCH |
| `reports/ottawa/final/model_artifact_verification.csv` | Present / tracked / yes | Before/after SHA-256 and HEAD byte comparison; saved 727,938-row evidence |
| `reports/ottawa/final/environment_verification.csv` | Present / tracked / yes | Before/after SHA-256 and HEAD byte comparison; historical clean-environment evidence |
| `reports/ottawa/provenance/` | Present / tracked / yes | All 12 provenance CSV hashes match `data_manifest_v2.json`; attribution Markdown preserved |

Artifact SHA-256: `4ddcab1db1c91ce3e74c2c92f426f9c74ffff7bd51b98e30c20aa723cbdd145b`.
Frozen config SHA-256: `2edf624e65c86d15cc97be52a371509a4077ce3fb3c013211699c7c7c98d6b20`.

Before foundation edits, SHA-256 values were captured for all 214 existing files
under notebooks, source, data, reports, configs, artifacts and scripts, plus the
README, package metadata, two requirements files and `.gitattributes` (excluding
Python caches). After edits all 214 still matched. The four original requirement
and design files were also compared to separately captured original hashes.

All 50 rows in `provenance/integrity_verification.csv` were recomputed, with zero
mismatches. All 12 additional provenance CSV hashes matched the JSON manifest.
The 21 raw/processed manifest hashes also matched (overlapping files, not 21
additional unique registered checks). The registry includes a repeated training/
2018 dataset path: 62 checks do not imply 62 distinct files.
The [fingerprint inventory](audit/app01_fingerprints.csv) records original and
final hashes and registered expectations where available. Hashes of files without
a pre-existing registered checksum establish preservation, not independent source
authenticity. No registered checksum or reference file was repaired.

A separate HEAD blob comparison found 25 existing LF/CRLF-only differences in
Toronto source/reports and general documentation/package metadata, consistent
with the repository's `core.autocrlf` checkout behavior. Their original working
bytes are unchanged; canonical contents match HEAD. Ottawa fingerprinted paths
use the existing `.gitattributes -text` rules and match their registered bytes
exactly. These checkout differences are not registered SHA-256 mismatches.

After registered artifact/config checks passed, the existing trusted verifier
passed single-row inference, a 666-row 2019 day and TOP-20 at its existing
`rtol=1e-9`, `atol=1e-10`. It did not fit a model. Full 727,938-row comparison was
not rerun; it is APP-02 work. Historical model/environment verification CSVs and
the earlier audit retain that broader evidence, clearly separated from this run.

## Data availability and publication

The [file-level availability inventory](audit/app01_data_availability.csv) lists
29 exact paths, local presence, index tracking, baseline HEAD clone availability,
ignore status, registered hashes, observed hashes, integrity outcome, publication
status and future role. All 29 are locally present and ignored; none is tracked
or available after a clean clone of baseline HEAD. Committing APP-01 does not
change their tracking status. Clean-clone availability was derived from
`git ls-tree -r --name-only HEAD`, separately from local existence and `git ls-files`.

| File group / actual path | Files | Local | In Git / clean clone | Registered hash verification | Future use / publication restriction |
| --- | ---: | --- | --- | --- | --- |
| `data/raw/ottawa/collisions/collisions_2013.csv` … `collisions_2020.csv` | 8 | Yes | No / no | 8 MATCH | Historical events/targets; annual licence and sensitive-field review pending |
| `data/raw/ottawa/traffic/traffic_2015.csv`, `traffic_2016.csv` | 2 | Yes | No / no | 2 MATCH | Frozen historical traffic; attribution/licence applicability review |
| `data/raw/ottawa/intersections/intersections.csv` | 1 | Yes | No / no | MATCH | ID/name/coordinate registry; layer-specific rights unresolved |
| `data/raw/ottawa/weather/weather_2016.csv` … `weather_2020.csv` | 5 | Yes | No / no | 5 MATCH | Lagged weather, station 49568/Climate ID 6106001; source download preferred, downstream conditions pending review |
| `data/processed/ottawa/ottawa_historical_cohort.csv` | 1 | Yes | No / no | MATCH | Fixed 666-ID cohort; derived-data review |
| `data/processed/ottawa/ottawa_development_2017_2018.csv` | 1 | Yes | No / no | MATCH | 485,514-row original development snapshot; derived-data review |
| `data/processed/ottawa/ottawa_development_2017_2018_extended.csv` | 1 | Yes | No / no | MATCH | 485,514-row/31-column extended snapshot used for frozen training; derived-data review |
| `data/processed/ottawa/ottawa_test_2019.csv` | 1 | Yes | No / no | MATCH | 242,424-row/24-column independent dataset; replay/equivalence |
| `data/processed/ottawa/ottawa_stress_2020.csv` | 1 | Yes | No / no | MATCH | 243,090-row/24-column stress dataset; replay/equivalence |
| `reports/ottawa/{calibrated_predictions_2018,final_test_predictions_2019,stress_test_predictions_2020}.csv` | 3 | Yes | No / no | 3 MATCH | Canonical 727,938 reference rows; row-level publication review |
| `reports/ottawa/calibration_predictions_2018.csv` and four other detailed diagnostic/example CSVs named in inventory | 5 | Yes | No / no | No registered SHA found in inspected manifests/registries; before/after hashes preserved | Calibration input and diagnostics; local only |
| Tracked Ottawa aggregate reports, model/configuration and provenance | Existing tracked files | Yes | Yes / yes | Registered checks where available plus preservation inventory | Analytics and reproducibility metadata; earlier file-level review retained |

No required registered Ottawa data file is missing locally. App-ready GeoJSON,
the data bootstrap and application runtime do not exist. A fresh clone must
obtain the original raw snapshots from the source registry (subject to verified
terms), reconstruct processed data and regenerate reference reports through a
controlled workflow. Exact historical snapshot reacquisition has not been tested;
catalogue links are not a verified downloader. Do not equate public access with
redistribution clearance. No datasets were downloaded in APP-01.

The 16 other local Toronto CSVs under `data/raw/`, `data/interim/` and
`data/processed/` are retained and ignored. They include KSI events, traffic,
weather, feature tables and matching diagnostics. They are outside the Ottawa
registered manifests, not required for Ottawa replay, and included in preservation
hashing. No new redistribution or integrity certification is assigned to them.

Publication decisions are taken from the saved
[publication review](../reports/ottawa/provenance/publication_review.csv),
[attribution](../reports/ottawa/provenance/DATA_SOURCES_AND_ATTRIBUTION.md) and
[later file-level inventory](../reports/ottawa/audit/publication_inventory.csv).
This is an audit of recorded decisions, not a fresh legal clearance or live
source-availability check. Preserve Ottawa/ECCC attribution, keep underlying and
derived datasets local pending review, and distinguish aggregate summaries from
individual intersection-day data. No source-code `LICENSE` exists.

The earlier audit reports source rows in the reachable history of notebooks
17–18, and the corresponding saved outputs remain present. Their publication
permissions/history-remediation decision is still unresolved. APP-01 preserves
these notebooks and history. No push or history rewrite is part of this task;
the user's explicit instruction authorizes a local foundation commit.

## Geographic readiness

The local intersection registry has 17,852 rows and 11 columns. `GEO_ID` becomes
`intersection_id` through strip/zero-fill to seven digits, matching notebook 31.
Both normalized registry IDs and cohort IDs are unique. A one-to-one left join
matches all 666 cohort members; all 666 cohort IDs are seven-digit strings.
`LOCATION_DESCRIPTION` is populated for all 666; `INT_RDNAME` for 662. These are
candidate search/display names, to be checked for meaningful formatting in APP-03.
`OBJECTID` and `GLOBALID` are source identifiers, not replacement cohort keys.

All 666 joined rows have finite `X_COORDINATE`/`Y_COORDINATE` pairs. Observed X
range is 322,941.5049–398,072.9011; Y range is 4,988,762.323–5,043,413.5589.
These values cannot be treated as longitude/latitude. No EPSG/CRS is established
for the saved coordinate attributes. A service's geometry CRS does not establish
their CRS. The saved `map_data_readiness.csv` agrees: 666 matches/pairs, CRS false,
geometry not prepared, map not ready. No `.geojson` file was found under data,
reports, artifacts, configs or docs.

APP-03 needs authoritative coordinate-attribute CRS evidence or official WGS84
point geometry, layer-specific usage evidence, an exact 666-ID join, coordinate
range/uniqueness checks and attributed GeoJSON. No coordinate transformation,
geometry acquisition, GIS library or map is introduced here.

## Dependencies and verified environment

The active `.venv` is CPython 3.11.7, Windows AMD64. All nine direct installed
versions match `requirements-ottawa.txt` and `environment_v2.json`:

| Dependency | Recorded and installed version | Role |
| --- | --- | --- |
| scikit-learn | 1.9.1 | Frozen preprocessing/classifier and experiments |
| pandas | 3.0.6 | Dataset/report processing |
| numpy | 2.4.6 | Numeric inference/features |
| scipy | 1.17.1 | ML numerical dependency |
| joblib | 1.6.0 | Trusted artifact serialization |
| matplotlib | 3.11.2 | Existing research figures |
| threadpoolctl | 3.7.0 | ML thread control |
| ipykernel | 7.4.0 | Research kernel |
| ipython | 9.17.1 | Research interactive environment |

`python -m pip check` returned `No broken requirements found.` FastAPI, Pydantic,
Uvicorn and Pytest are not installed in this environment. No frontend package
manifest/lockfile exists. Local Node is v26.13.0 and npm is 11.20.0; their presence
was checked, but no build or Vite compatibility was tested. The chosen future
frontend versions must specify supported Node engines and a reproducible lock.

The direct requirements and Windows/Python 3.11 lock are consistent; their hashes
match the environment manifest. `pyproject.toml` declares Python >=3.11,<3.14,
but broader compatibility is not verified. Its `setuptools>=68` is an isolated
build requirement; the recorded research environment lists setuptools 65.5.0.
Editable/package installation and build isolation therefore require a later check;
`pip check` alone does not certify that path. There is no conflicting application
dependency declaration because application dependencies do not yet exist.

Keep research pins untouched; add separate backend and test constraints when
implemented and validate against the frozen ML versions. Frontend libraries get
their own package/lockfile. Do not duplicate or upgrade the ML pins. Install new
dependencies and select exact versions only at the responsible stage. Windows
3.11.7 is the only recorded verified ML environment; clean installation/retraining
reports from notebook 30 are historical, not rerun here. macOS/Apple Silicon and
Linux remain unverified. See [architecture](ARCHITECTURE.md) for the application
configuration, runtime and local-launch conventions.

## Discrepancies, risks and stage-specific blockers

| Finding | Evidence / interpretation | Effect and next step |
| --- | --- | --- |
| README proposes Streamlit/PyDeck | Its Future Development section predates the approved React/FastAPI/MapLibre stack | Use specification/architecture for application engineering; defer main README rewrite to APP-11 |
| README raw-weather setup ends at 2019 | Manifest and notebook 25 stress construction also require `weather_2020.csv`, which exists and matches its hash | APP-03 acquisition must include 2020; README retained as requested |
| Frozen config `development_metrics.recall_at_20` is 0.2232343917 | Final scorecard names this **macro** recall; micro is 0.2162276975 | Adapter must choose explicit micro/macro fields; do not rewrite frozen config |
| Development CSVs contain 485,514 rows | Full construction includes prediction 2017-12-31; frozen training excludes it via target date < 2018-01-01 | Do not use a naive year-only training filter or equate full CSV size with 484,848 scored rows |
| Visual metrics/model rows differ from research | Inspected PNGs and frozen contract/scorecard | Use visual composition only; no XGBoost or fabricated independent family results |
| Design image encoding differs from extension | Both `.png` files have JPEG/JFIF signatures | Preserve approved inputs; use format-aware image tooling in APP-05 |
| Missing reusable Ottawa core/API/frontend/tests | Repository inventory | Expected later work, not an APP-01 blocker |
| Dataset/reference availability after clone | 29/29 local key files ignored and absent from HEAD | APP-02 needs local verified inputs; APP-03/09 must implement permitted preparation and detect snapshot drift |
| CRS and WGS84 geometry unresolved | Registry ranges and map readiness | Blocks AC-05 verification and map integration until APP-03 resolves it |
| Source-specific rights/history publication unresolved | Existing provenance and finalization review | Release/push gate; local engineering and APP-01 commit may proceed |
| Historical notebooks not Run All certified | Earlier audit records saved kernel errors in 13/21; sources retained | Do not claim complete research reproduction; extract/test relevant functions on protected copies |
| macOS, clean install and raw-to-report not verified | Environment record/audit scope | APP-10 platform and reproduction checks remain pending |

There is no APP-01 blocker: required inputs exist, registered hashes match and
the stage does not require resolving geographic or release limitations. APP-02
may begin locally with the verified snapshots and pinned environment. First build
framework-independent loaders/contracts and trusted inference, then verify all
727,938 reference rows, ranking/baseline/metrics and additive reconstruction.
Do not treat the small smoke check as completion of APP-02.

## Foundation changes and verification record

Created this audit, the architecture, implementation tracker and three machine-
readable evidence files under `docs/audit/`. Included the four existing requirement/
design inputs unchanged. Added narrowly scoped `.gitignore` rules for `.runtime/`,
`experiments/user/`, frontend dependencies/build/cache/coverage, Playwright outputs
and Pytest cache. Existing virtual environments, Python caches, `.env` files and
research data exclusions were already covered. No blanket CSV/JSON/Joblib/PNG
ignore rule was introduced; official artifact paths remain tracked and visible.

Actual checks and outcomes are recorded in
[app01_verification.json](audit/app01_verification.json): document existence and
local links, exact 11 stage/24 criterion IDs and names, dependency checks,
registered/before-after fingerprints, preserved notebooks/datasets and original
input files, scope-limited diff, ignore behavior, and scans of new text for
high-confidence secret patterns and user-home absolute paths. Scans are bounded
checks, not a claim that arbitrary undiscoverable secrets cannot exist.

Commands run include `.venv/Scripts/python.exe scripts/verify_ottawa_artifact.py`,
`.venv/Scripts/python.exe -m pip check`, `node --version`, `npm --version`,
Git status/history/diff/index/tree inspection, and local Python standard-library
hash/link/contract scans plus read-only Pandas registry joins. Temporary audit
helpers and the private original inventory stay under ignored `.local-research/`.
The exact 11-file staged set was inspected and matched working contents under
Git's line-ending rules. A full staged whitespace check reports 13 intentional
Markdown two-space hard breaks in the unchanged supplied specification/roadmap.
They were preserved as required; the newly authored files and ignore rules pass
the whitespace check without exceptions.

Not performed: full prediction equivalence, notebook Run All, retraining,
calibration fitting, raw-to-report reconstruction, downloads, source-rights/live
URL revalidation, CRS conversion, clean clone installation, frontend/API tests,
application performance/visual acceptance or macOS/Linux execution. There is no
application to run yet. All APP-01 deliverables are verified within this scope;
application acceptance criteria remain partial, blocked or unverified as recorded
in the status tracker. APP-02 and later stages were not implemented.
