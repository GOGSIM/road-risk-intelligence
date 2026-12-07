# Application implementation status

Last verification date: 2026-12-07.

| Field | Verified state |
| --- | --- |
| Application version | V1.0 target; no executable application released. Existing Python package metadata is 0.1.0. |
| Official model version | `ottawa_v2_lr_01` |
| Current stage | APP-02 — VERIFIED; stopped before APP-03 |
| Current stage baseline | `main`, `e163c39e26384f7225c8ba74b367914ffe70e8d6`; clean tracked/staged/untracked state before APP-02. APP-01 original baseline is recorded in its audit. |
| Current repository state | APP-01 is committed as `e163c39e26384f7225c8ba74b367914ffe70e8d6`. APP-02 source/tests/docs are verified; no API/frontend/bootstrap. The subsequent chat-wide user instruction authorizes commit and push after completed work, superseding the task's automatic-commit restriction. |
| Current stage commit identity | APP-02 is delivered by the commit containing this record; resolve it with `git log -1 --format=%H -- src/road_risk/ottawa`. APP-01: `e163c39e26384f7225c8ba74b367914ffe70e8d6`. |

Sources: [specification](APPLICATION_SPEC.md), [roadmap](IMPLEMENTATION_ROADMAP.md),
[repository audit](REPOSITORY_AUDIT.md), [architecture](ARCHITECTURE.md),
[verification evidence](audit/app01_verification.json),
[fingerprints](audit/app01_fingerprints.csv),
[data availability](audit/app01_data_availability.csv), [ML Core](ML_CORE.md),
[APP-02 evidence](audit/app02_verification.json).

## Stage register

Statuses: `NOT_STARTED`, `IN_PROGRESS`, `IMPLEMENTED`, `VERIFIED`, `BLOCKED`.
An unimplemented stage is not marked blocked solely because it depends on future
work. The issue column records concrete constraints for that work.

| Stage ID | Stage | Status | Dependencies | Verification evidence | Remaining issues | Git commit |
| --- | --- | --- | --- | --- | --- | --- |
| APP-01 | Repository Audit & Application Foundation | VERIFIED | Completed Ottawa V2 research | Historical APP-01 audit/evidence; 62 hash checks and daily smoke | Release/geometry/platform limits recorded | `e163c39e26384f7225c8ba74b367914ffe70e8d6` |
| APP-02 | Reusable ML Core | VERIFIED | APP-01 | 62 passing Pytest cases; 727,938 loaded-artifact and 727,938 retrained rows; exact ranking/TOP-K; all 20 features on 971,028 rows; real temporal CV and four custom families | No APP-02 blocker. Local data required; raw orchestration/geometry and cross-platform work remain future stages | Enclosing core implementation commit; locator above |
| APP-03 | Data Bootstrap & Geographic Data | NOT_STARTED | APP-01, APP-02 | Local 21 snapshot hashes match; registry/cohort join inspected | Permitted acquisition and reconstruction, source rights, historical snapshots, authoritative CRS/WGS84 geometry and basemap selection | — |
| APP-04 | Backend & REST API | NOT_STARTED | APP-02, APP-03 | Architecture decisions only | Typed contracts, real endpoints, readiness, trusted loading, safe paths and backend tests | — |
| APP-05 | Frontend Foundation & Design System | NOT_STARTED | APP-01, APP-04 API contracts | Both design references visually inspected | Compatible package versions/Node engine, React/Vite project, typed client, adapted design system | — |
| APP-06 | Risk Explorer | NOT_STARTED | APP-03, APP-04, APP-05 | Requirements and layout sources identified | Real map, historical prediction state, ranking synchronization, baseline, details, outcomes and export | — |
| APP-07 | Model Lab Analytics | NOT_STARTED | APP-04, APP-05 | Existing report sources mapped | Real metrics/curves, period distinctions, coefficients, calibration and diagnostics UI | — |
| APP-08 | Model Lab Training & Experiments | NOT_STARTED | APP-02, APP-04, APP-05, APP-07 | Research training sources mapped; isolation rules documented | One real subprocess job, cancellation/recovery, reproduction, four custom families and persistence | — |
| APP-09 | Quick Launch & Integration | NOT_STARTED | APP-03 through APP-08 | Target launcher/bootstrap contracts documented only | Implement commands, pinned installation, permitted data preparation and single local server entry point | — |
| APP-10 | Testing & Cross-Platform Verification | NOT_STARTED | APP-09 | Existing Windows ML evidence only; no application tests | Pytest/Vitest/Playwright, visual/performance acceptance, clean clone and actual Windows/macOS including Apple Silicon runs | — |
| APP-11 | Final Portfolio Release | NOT_STARTED | APP-10 | Research README and application foundation exist | Final README/screenshots, ethics/privacy, backlog, resume bullets, source-code licence decision, historical publication issue and all acceptance checks | — |

## Application acceptance register

Statuses: `NOT_VERIFIED`, `PARTIAL`, `PASSED`, `BLOCKED`. Research sources and
small reference checks can support `PARTIAL`; they never certify the future
application. APP-01 passed no application criteria. APP-02 passes the standalone research
integrity/prediction-equivalence criteria; backend/frontend-dependent criteria
remain partial or unverified.

| Criterion ID | Criterion name | Responsible stages | Current status | Evidence | Remaining verification |
| --- | --- | --- | --- | --- | --- |
| AC-01 | Research Integrity | APP-01, APP-02, APP-10 | PASSED | Original hashes/notebooks/reference reports preserved; loaded and retrained core match all 727,938 references; core has no research write API | Recheck integrity when subsequent application stages add runtime writes |
| AC-02 | Prediction Equivalence | APP-02, APP-10 | PASSED | All 727,938 aligned reference rows compared, plus the same 727,938 rows from actual frozen retraining; original tolerances; exact daily order and all five K values | Reverify if ML implementation, environment or reference identity changes; cross-platform execution belongs to AC-21 |
| AC-03 | Temporal Integrity | APP-02, APP-03, APP-08, APP-10 | PARTIAL | Real feature equivalence; strict boundary gap and temporal folds; future-event, lag/calendar/traffic tests; core rejects holdout tuning | APP-03 source orchestration and APP-04/08 request/job integration must preserve these core guarantees |
| AC-04 | Data Bootstrap | APP-03, APP-09, APP-10 | NOT_VERIFIED | Local/clone availability and fingerprint inventories exist; no bootstrap | Implement permitted acquisition, schema/hash checks and missing/changed snapshot handling without source edits |
| AC-05 | Geographic Data | APP-03, APP-10 | BLOCKED | 666 unique IDs matched, finite coordinate pairs; saved attributes lack verified CRS; no WGS84 GeoJSON | Authoritative CRS or official WGS84 geometry, exact ID matching, valid geographic ranges and attribution |
| AC-06 | Risk Explorer | APP-04, APP-06, APP-10 | NOT_VERIFIED | Approved layout inspected; page/API absent | Working historical date flow, 666 real scores without fit, map and backend agreement |
| AC-07 | TOP-K | APP-02, APP-04, APP-06, APP-10 | PARTIAL | Core independently verifies K=5/10/20/50/100 for every reference day; exact counts/coverage and separate selection | Backend/UI TOP-K behavior without inference and synchronized page state |
| AC-08 | Ranking Synchronization | APP-04, APP-06, APP-10 | NOT_VERIFIED | Requested/applied state conventions documented | Real map/list/details synchronization, search ranks and stale-response handling |
| AC-09 | Historical Baseline | APP-02, APP-04, APP-06, APP-10 | PARTIAL | Core count-based HistoricalRisk_365d, deterministic daily sorting, exact reference rankings/TOP-K and AP/AUC/lift | Actual application method switching and count labels |
| AC-10 | Intersection Details | APP-02, APP-04, APP-06, APP-10 | PARTIAL | Fitted coefficient mapping and additive logit/calibration reconstruction verified on real reference periods | Actual details panel, available historical series and source annotations |
| AC-11 | Observed Outcomes | APP-04, APP-06, APP-10 | NOT_VERIFIED | Specification only | Default off, correct targets, immutable scores/ranks, daily metrics and N/A recall on no-positive days |
| AC-12 | Model Lab Metrics | APP-04, APP-07, APP-10 | PARTIAL | Core calibrated/raw probability metrics, TOP-K, curves/reliability bins match actual reports; period distinctions retained | Model Lab dashboard rendering and period-switching behavior |
| AC-13 | Error Analysis | APP-04, APP-07, APP-10 | PARTIAL | Existing diagnostic reports preserved and interpretation sources mapped | Application slices, TOP-20 labels, unchanged definitions and visible drift/concentration limitations |
| AC-14 | Official Model Reproduction | APP-02, APP-08, APP-10 | PARTIAL | Fresh cloned classifier fitted on 242,424 original 2017 rows; frozen calibration restored; all three reference periods match; artifact unchanged | Real training job lifecycle, user-facing stage reporting and isolated saved reproduction result |
| AC-15 | Custom Experiments | APP-02, APP-08, APP-10 | PARTIAL | Four supported families trained on real 2017 data and evaluated only on 2018; bounded parameters/features validated; raw outputs carry no official calibrator | APP-08 forms, jobs, persistence and experiment comparison/export integration |
| AC-16 | Training Job Management | APP-08, APP-10 | NOT_VERIFIED | Planned subprocess/storage conventions | One active job, responsiveness, actual cancellation, errors, restart recovery and durable history |
| AC-17 | Export | APP-04, APP-06, APP-08, APP-10 | NOT_VERIFIED | Export requirements retained | Actual CSV content, leading zeros, applied date/method, exact K and explicit outcomes opt-in |
| AC-18 | Visual Acceptance | APP-05 through APP-10 | NOT_VERIFIED | Both 1280×720 reference images inspected; no application screenshots | Working UI at 1280×720, 1440×900, 1920×1080; keyboard/status accessibility, overflow and real actions |
| AC-19 | Error States | APP-04 through APP-10 | NOT_VERIFIED | Future failure boundaries documented | Missing data/model/basemap, invalid inputs, training failure and empty states through real API/UI |
| AC-20 | Clean Clone Launch | APP-03, APP-09, APP-10 | NOT_VERIFIED | HEAD file inventory proves datasets/references are absent after clone | Actual clean setup/build/launch/prediction/analytics/training; investigate original snapshot reacquisition and record any unavailable source as blocker |
| AC-21 | Cross-platform Verification | APP-09, APP-10 | NOT_VERIFIED | Current Windows CPython 3.11.7 smoke and recorded ML environment only | Actual application training/load/inference on Windows and macOS/Apple Silicon with Python/Node versions recorded |
| AC-22 | Automated Tests | APP-02 through APP-10 | PARTIAL | 58 fast unit cases plus four real-data integration cases pass, including equivalence/retraining, features and CV/custom fitting | API tests, Vitest/Playwright and full application integration/visual/platform testing |
| AC-23 | Documentation | APP-09, APP-11 | PARTIAL | Foundation documentation plus actual ML_CORE interfaces/examples, test commands, limitations and APP-02 evidence | Actual application README/Quick Start/screenshots, ethics/privacy, backlog and resume bullets |
| AC-24 | Final Repository Integrity | APP-01, APP-11 | PARTIAL | APP-02 scope/secret/link checks; no datasets or official results changed; separate pinned test dependencies; Git state inspected | Final release dependency/publication review; historical source-data permissions and source-code licence decision remain open |

Totals: 11 `PARTIAL`, 10 `NOT_VERIFIED`, 1 `BLOCKED`, 2 `PASSED`.
AC-05's block is a geographic integration prerequisite, not a blocker to completing
APP-01 or beginning local APP-02 work. AC-20 is unverified rather than declared
impossible: original snapshot reacquisition has not yet been attempted.

## APP-01 completion record

Implemented: repository/component mapping, registered fingerprint and local-data
audit, direct visual inspection, architecture/configuration/storage/dependency
conventions, protection rules, stage/criterion tracking and precise ignore rules.
Created/modified files and actual checks are detailed in the
[audit](REPOSITORY_AUDIT.md) and [machine-readable verification](audit/app01_verification.json).
The four original specification/roadmap/design inputs are included unchanged.

Verification: 50 registered integrity comparisons plus 12 provenance hashes pass;
21 overlapping snapshot manifest entries match; 214 protected files are unchanged;
the existing single-row/day/TOP-20 smoke and `pip check` pass. The 11 stage IDs,
24 exact criterion IDs/names, local links, ignore rules and change scope were
checked. No full reference rerun, notebook execution, training, raw downloads,
CRS conversion, frontend/backend implementation or platform certification occurred.

APP-01: **VERIFIED**. All current-stage requirements are met. APP-02 can start
using the local verified inputs and pinned environment, with full core extraction/
equivalence still required. Clean-clone preparation, geographic readiness,
publication clearance and cross-platform application checks remain future work.
Stop here until separately assigned the next stage.

## APP-02 completion record

Implemented the framework-independent Ottawa namespace, prepared-data/feature
contracts, trusted artifact loading, target-free single/batch/daily inference,
calibration, ranking/percentiles/TOP-K, historical baseline, metric/curve functions,
coefficient/group decomposition, development split/expanding CV, frozen classifier
retraining and four controlled custom training factories. Public interfaces and
source mapping are in [ML_CORE.md](ML_CORE.md).

Created `src/road_risk/ottawa/` (nine substantive modules and package initializer),
`scripts/verify_ottawa_core.py`, `tests/conftest.py` and four test modules,
`requirements-dev.txt`, this stage record and aggregate APP-02 verification JSON.
Modified `pyproject.toml` only for test discovery/markers/source import paths and
updated architecture to distinguish implemented core from future application layers.
README, original verifier, notebooks, snapshots, official configs/artifact/reports
and original ML requirement files are preserved.

Actual checks: `python -m pytest -q -m "not integration"`, full `python -m pytest
-q -s --junitxml=.runtime/verification/app02_pytest.xml`, standalone core verifier,
registered/before-after fingerprints, source imports, `pip check`, local links,
stage/criterion registers, framework/write-boundary and secret/path scans.
Detailed results/timing/environment are in [APP-02 evidence](audit/app02_verification.json).
All required local datasets/references are present. No required check is skipped.

The initial archived-day percentile check exposed the default CSV parser's 1-ULP
rounding; round-trip parsing restored exact equality without changing the model,
percentile formula, ranks or numerical tolerances. An early synthetic holdout test
was corrected to preserve its one-day horizon when shifting into a leap year.
All final tests pass. No unresolved prediction, ranking, metric or feature mismatch
remains. Fifteen transitive/tool versions differ from historical environment
metadata; nine direct pins are identical, those other packages were not changed,
and actual full mathematical equivalence is verified on the observed environment.

APP-02: **VERIFIED**. All current-stage requirements are met. Exactly 727,938
unique reference observations were checked with the loaded artifact and again
with the separately retrained classifier. Pure features match 971,028 prepared
rows; temporal CV and four custom families pass. No dataset downloads, raw-to-
processed orchestration, calibration refit, geographic work, backend/frontend,
subprocess management, persistent experiments or cross-platform certification
were performed. APP-03 may start separately using the ready pure functions;
source acquisition/terms, snapshot recovery, normalization/orchestration and CRS/
WGS84 geometry remain its prerequisites. Stop before APP-03.

## Delivery policy update

On 2026-12-07 the user explicitly instructed that completed work in this chat is
to be committed and pushed without another confirmation. This supersedes the
APP-02 task's earlier automatic-commit prohibition. At delivery review, live
GitHub `main` resolved to `6706e98a4327bf44bba3dbb6ba8d657ce44e552b`, which already
contains the historical notebooks mentioned in the earlier publication audit.
The outgoing APP-01/APP-02 changes add no raw/processed datasets or detailed
source-derived prediction reports. Dataset-rights and historical-content review
remain open; this delivery introduces no new such records and rewrites no history.
The verification JSON records the pre-delivery test snapshot; actual delivery
commit/ref state is verified separately after commit/push.
