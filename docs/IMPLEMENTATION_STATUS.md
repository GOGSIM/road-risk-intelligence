# Application implementation status

Last verification date: 2026-12-08.

| Field | Verified state |
| --- | --- |
| Application version | V1.0 target; backend API 1.0 and frontend foundation 0.1.0 implemented; no complete application release. Python package metadata remains 0.1.0. |
| Official model version | `ottawa_v2_lr_01` |
| Current stage | APP-05 — VERIFIED; stopped before APP-06 |
| Current stage baseline | `main`, `95c34e361e6d2d06b052455407b303ef1aae9189`; clean staged/unstaged/untracked state before APP-05; upstream/remote matched. Earlier baselines remain in their audits. |
| Current repository state | APP-01–04 are committed/pushed. APP-05 supplies a verified frontend shell, shared design system, typed API client and actual readiness. Prediction/map/analytics/training UI and general launcher remain future work. The standing chat-wide instruction authorizes commit and push after verified work. |
| Current stage commit identity | APP-05 is delivered by the enclosing commit; resolve with `git log -1 --format=%H -- frontend/package.json`. APP-04: `95c34e361e6d2d06b052455407b303ef1aae9189`. APP-03: `f39f7e52b14bf10f3362a9b551f9a179f0e4ac30`; APP-02: `79f29f3785e57df9e37b3571cc1f10d2e2d6f2b6`; APP-01: `e163c39e26384f7225c8ba74b367914ffe70e8d6`. |

Sources: [specification](APPLICATION_SPEC.md), [roadmap](IMPLEMENTATION_ROADMAP.md),
[repository audit](REPOSITORY_AUDIT.md), [architecture](ARCHITECTURE.md),
[verification evidence](audit/app01_verification.json),
[fingerprints](audit/app01_fingerprints.csv),
[data availability](audit/app01_data_availability.csv), [ML Core](ML_CORE.md),
[APP-02 evidence](audit/app02_verification.json), [Data Bootstrap](DATA_BOOTSTRAP.md),
[Geographic Data](GEOGRAPHIC_DATA.md), [APP-03 evidence](audit/app03_verification.json),
[Backend API](BACKEND_API.md), [APP-04 evidence](audit/app04_verification.json),
[Frontend foundation](FRONTEND_FOUNDATION.md), [APP-05 evidence](audit/app05_verification.json).

## Stage register

Statuses: `NOT_STARTED`, `IN_PROGRESS`, `IMPLEMENTED`, `VERIFIED`, `BLOCKED`.
An unimplemented stage is not marked blocked solely because it depends on future
work. The issue column records concrete constraints for that work.

| Stage ID | Stage | Status | Dependencies | Verification evidence | Remaining issues | Git commit |
| --- | --- | --- | --- | --- | --- | --- |
| APP-01 | Repository Audit & Application Foundation | VERIFIED | Completed Ottawa V2 research | Historical APP-01 audit/evidence; 62 hash checks and daily smoke | Release/geometry/platform limits recorded | `e163c39e26384f7225c8ba74b367914ffe70e8d6` |
| APP-02 | Reusable ML Core | VERIFIED | APP-01 | 62 passing Pytest cases; 727,938 loaded-artifact and 727,938 retrained rows; exact ranking/TOP-K; all 20 features on 971,028 rows; real temporal CV and four custom families | No APP-02 blocker; APP-03 now supplies data preparation/geometry. Cross-platform application checks remain future work | `79f29f3785e57df9e37b3571cc1f10d2e2d6f2b6` |
| APP-03 | Data Bootstrap & Geographic Data | VERIFIED | APP-01, APP-02 | Clean checkout: 16 official raw acquisitions, five byte-identical reconstructions, 666 WGS84 points; 727,938 row-reference comparisons in original workspace; CLI/idempotence/error tests | No local technical blocker. Layer-specific redistribution, current geometry continuity, provider availability and platform/application checks remain limited | `f39f7e52b14bf10f3362a9b551f9a179f0e4ac30` |
| APP-04 | Backend & REST API | VERIFIED | APP-02, APP-03 | Typed contracts on 24 paths; real 666-row HTTP predictions; 3,996 date-aligned API/reference rows; full 727,938-row standalone core regression; genuine Uvicorn/empty checkout/generated layout/performance checks | No APP-04 technical blocker. Full UI, jobs, launch/platform and publication review remain future work | `95c34e361e6d2d06b052455407b303ef1aae9189` |
| APP-05 | Frontend Foundation & Design System | VERIFIED | APP-01, APP-04 API contracts | Strict typed client on 24 paths; actual health/status/models; 49 Vitest and 3 real Playwright tests; three desktop layouts; fresh-browser outage/Retry recovery; backend 188 full / 54 targeted regressions | No APP-05 technical blocker; future map/analytics/jobs, full launch and cross-platform/release verification remain | Enclosing frontend commit; locator above |
| APP-06 | Risk Explorer | NOT_STARTED | APP-03, APP-04, APP-05 | Requirements and layout sources identified | Real map, historical prediction state, ranking synchronization, baseline, details, outcomes and export | — |
| APP-07 | Model Lab Analytics | NOT_STARTED | APP-04, APP-05 | Existing report sources mapped | Real metrics/curves, period distinctions, coefficients, calibration and diagnostics UI | — |
| APP-08 | Model Lab Training & Experiments | NOT_STARTED | APP-02, APP-04, APP-05, APP-07 | Research training sources mapped; isolation rules documented | One real subprocess job, cancellation/recovery, reproduction, four custom families and persistence | — |
| APP-09 | Quick Launch & Integration | NOT_STARTED | APP-03 through APP-08 | Target launcher/bootstrap contracts documented only | Implement commands, pinned installation, permitted data preparation and single local server entry point | — |
| APP-10 | Testing & Cross-Platform Verification | NOT_STARTED | APP-09 | Windows ML/API and frontend-foundation tests; no complete application/platform acceptance | Pytest/Vitest/Playwright, visual/performance acceptance, clean clone and actual Windows/macOS including Apple Silicon runs | — |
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
| AC-03 | Temporal Integrity | APP-02, APP-03, APP-08, APP-10 | PARTIAL | Real feature equivalence; strict boundary gap and temporal folds; future-event, lag/calendar/traffic tests; core rejects holdout tuning | APP-03 raw reconstruction also matches all original values/splits; APP-04 validates historical-only requests, target-free inference and cutoff history; APP-08 job integration remains to verify |
| AC-04 | Data Bootstrap | APP-03, APP-09, APP-10 | PASSED | Standalone CLI; external acquisition of all 16 raw snapshots in clean HEAD archive plus APP-03 changes; all five exact-hash reconstructions; retries/quarantine/missing-data/idempotence tests | Recheck future launcher integration, upstream availability and other platforms |
| AC-05 | Geographic Data | APP-03, APP-10 | PASSED | Official geometry outSR=4326 explicitly returned; 666 exact IDs, zero missing/duplicates/unexpected; GeoJSON/ranges/names/provenance validation | Layer-specific redistribution remains under review; contemporary geometry is not proof of historical continuity; future UI integration |
| AC-06 | Risk Explorer | APP-04, APP-06, APP-10 | PARTIAL | Backend validates actual dates and returns 666 reference-equivalent scores without fit, including boundaries/leap day | Actual page/map/user flow in APP-06/10 |
| AC-07 | TOP-K | APP-02, APP-04, APP-06, APP-10 | PARTIAL | Core independently verifies K=5/10/20/50/100 for every reference day; exact counts/coverage and separate selection | Backend K views now preserve scores/ranks without inference; actual UI synchronization remains future work |
| AC-08 | Ranking Synchronization | APP-04, APP-06, APP-10 | PARTIAL | Applied IDs bind all backend subresources; K-independent views, input invalidation, eviction/restart and concurrency verified | Actual map/list/details/search synchronization and stale frontend responses |
| AC-09 | Historical Baseline | APP-02, APP-04, APP-06, APP-10 | PARTIAL | Core count-based HistoricalRisk_365d, deterministic daily sorting, exact reference rankings/TOP-K and AP/AUC/lift | Backend count/probability separation and baseline without classifier verified; actual UI switching remains future work |
| AC-10 | Intersection Details | APP-02, APP-04, APP-06, APP-10 | PARTIAL | Fitted coefficient mapping and additive logit/calibration reconstruction verified on real reference periods | Backend real details/history/weather lag/missing values/additive explanation verified; actual details panel remains future work |
| AC-11 | Observed Outcomes | APP-04, APP-06, APP-10 | PARTIAL | Separate opt-in outcomes/CSV; positive intersection-days, captured/missed counts, null no-positive recall and unchanged ranking verified | Actual frontend opt-in/overlay behavior |
| AC-12 | Model Lab Metrics | APP-04, APP-07, APP-10 | PARTIAL | Core calibrated/raw probability metrics, TOP-K, curves/reliability bins match actual reports; period distinctions retained | Backend verified scorecard/reports and real curves with fallback provenance work; dashboard rendering and switching remain future work |
| AC-13 | Error Analysis | APP-04, APP-07, APP-10 | PARTIAL | Existing diagnostic reports preserved and interpretation sources mapped | Backend fixed TOP-20 slices and limitations verified; actual application diagnostics rendering remains future work |
| AC-14 | Official Model Reproduction | APP-02, APP-08, APP-10 | PARTIAL | Fresh cloned classifier fitted on 242,424 original 2017 rows; frozen calibration restored; all three reference periods match; artifact unchanged | Real training job lifecycle, user-facing stage reporting and isolated saved reproduction result |
| AC-15 | Custom Experiments | APP-02, APP-08, APP-10 | PARTIAL | Four supported families trained on real 2017 data and evaluated only on 2018; bounded parameters/features validated; raw outputs carry no official calibrator | APP-08 forms, jobs, persistence and experiment comparison/export integration |
| AC-16 | Training Job Management | APP-08, APP-10 | NOT_VERIFIED | Planned subprocess/storage conventions | One active job, responsiveness, actual cancellation, errors, restart recovery and durable history |
| AC-17 | Export | APP-04, APP-06, APP-08, APP-10 | PARTIAL | In-memory API CSV all=666/TOP-K=K/single=1; string IDs, applied dates/method, formula safety and explicit target opt-in verified | Frontend export action and future experiment export |
| AC-18 | Visual Acceptance | APP-05 through APP-10 | PARTIAL | APP-05 shell and shared components inspected at 1280×720, 1440×900, 1920×1080; no page overflow/header overlap; keyboard focus/dialog controls and actual readiness verified | Full Risk Explorer/maps/details and Model Lab dashboards/forms remain APP-06–10 |
| AC-19 | Error States | APP-04 through APP-10 | PARTIAL | CLI/readiness tests cover missing/hash/schema/source failures, partial/HTML transfers, unsafe archives and invalid geometry; independent analytics readiness | APP-04 structured errors plus APP-05 real partial/missing-model/offline UI and fresh-browser Retry without reload verified; basemap/prediction/training-specific UI states remain future work |
| AC-20 | Clean Clone Launch | APP-03, APP-09, APP-10 | NOT_VERIFIED | Data bootstrap, backend empty-checkout/generated-copy checks and APP-05 tracked-only readiness UI verified; full application launcher does not exist | Actual fresh dependency setup, server/frontend build/launch, analytics/training UI and platforms in APP-09/10 |
| AC-21 | Cross-platform Verification | APP-09, APP-10 | NOT_VERIFIED | Current Windows CPython 3.11.7 smoke and recorded ML environment only | Actual application training/load/inference on Windows and macOS/Apple Silicon with Python/Node versions recorded |
| AC-22 | Automated Tests | APP-02 through APP-10 | PARTIAL | APP-02 regressions plus APP-03 acquisition/temporal/readiness/geometry unit cases and real reconstruction/inference/idempotence integrations pass; exact totals in APP-03 evidence | APP-05: 188 full Python, 54 targeted, 49 Vitest, 3 real Playwright passed with zero failed/skipped; full later-stage application and independent platform checks remain |
| AC-23 | Documentation | APP-09, APP-11 | PARTIAL | Foundation documentation plus actual ML_CORE interfaces/examples, test commands, limitations and APP-02 evidence | Actual application README/Quick Start/screenshots, ethics/privacy, backlog and resume bullets |
| AC-24 | Final Repository Integrity | APP-01, APP-11 | PARTIAL | APP-02 scope/secret/link checks; no datasets or official results changed; separate pinned test dependencies; Git state inspected | Final release dependency/publication review; historical source-data permissions and source-code licence decision remain open |

Totals: 17 `PARTIAL`, 3 `NOT_VERIFIED`, 0 `BLOCKED`, 4 `PASSED`.
AC-04/05 certify the standalone APP-03 data/geography contracts. AC-20 remains
unverified because data-only clean-checkout success does not certify a full
application launch. Historical acquisition dates and redistribution review stay
separate from observed local technical readiness.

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
Detailed results/timing/environment are in [APP-02 evidence](audit/app02_verification.json), [Data Bootstrap](DATA_BOOTSTRAP.md),
[Geographic Data](GEOGRAPHIC_DATA.md), [APP-03 evidence](audit/app03_verification.json),
[Backend API](BACKEND_API.md), [APP-04 evidence](audit/app04_verification.json),
[Frontend foundation](FRONTEND_FOUNDATION.md), [APP-05 evidence](audit/app05_verification.json).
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


## APP-03 completion record

APP-03 is **VERIFIED**. All 16 raw snapshots were actually reacquired from official
endpoints in an isolated HEAD archive plus APP-03 changes, without copying local
raw/processed datasets. All five datasets were reconstructed from those inputs
with original hashes/schema/semantics: cohort 666; development and extended
485,514 each (23/31 columns); test 242,424; stress 243,090 (24 columns each).
The original-workspace reconstruction independently matches all 727,938 reference
observations, daily rankings and TOP-K values. Clean-checkout real inference
matches tracked metrics but correctly reports absent per-row reference files.

Official point geometry was independently obtained in both workspaces with
explicit returned WGS84; exactly 666 IDs match, without missing/unexpected or
duplicate IDs. Static source names, hashes, actual UTC timestamps and attribution
are recorded in ignored geographic metadata. Saved X/Y attribute CRS remains
unverified and those attributes were not used. OpenFreeMap Positron is selected
for the future frontend; no tile downloads, map UI or offline renderer exist.

Implemented: explicit bounded acquisition, safe ZIP handling, atomic missing-file
installation, quarantine without reference overwrite, exact raw-to-processed
reconstruction, generated-copy loading, workflow readiness, WGS84 acquisition/
validation and data-only CLI. Full regression and APP-03 checks are recorded in
[audit/app03_verification.json](audit/app03_verification.json); no required test
was skipped. Documentation covers actual commands, rights, repeatability and
error handling. No new dependencies, backend/frontend or model changes occurred.
The original 224-file engineering/research inventory has 223 identical files;
only the deliberate `data.py` generated-directory adapter changed. All scientific
inputs, notebooks, manifests, official artifacts/reports and original dependencies
retain their recorded bytes. The separate four supplied foundation inputs remain
unchanged as well.

Local data/geography interfaces are ready for APP-04. Remaining limits are source
service availability, layer-specific redistribution review, contemporary geometry
versus historical continuity, missing ignored row references in a fresh checkout,
full application/dependency/platform validation and existing publication/licence
release issues. No technical APP-03 data recovery blocker remains. All source and
generated datasets, detailed predictions, GeoJSON, caches and private evidence stay
outside Git. The standing user instruction authorizes commit/push for this stage.
Stop before APP-04 until separately assigned.


## APP-04 completion record

APP-04 is **VERIFIED**. `backend/` implements the FastAPI factory/lifespan, English
Pydantic schemas/OpenAPI, bounded thread-safe lazy resources, settings and local
Host/Origin/CORS boundaries, applied replay, details/history/explanation/outcomes,
verified research analytics and in-memory CSV exports on 24 distinct paths.
There are no frontend, training/job/experiment-management or general-launcher
endpoints. `ROAD_RISK_EXPERIMENTS_DIR` is a validated reserved boundary only;
APP-08 persistence is not claimed. Source/readiness and prepared-runtime overrides
are operational; canonical corruption is never masked by generated data.

Six HTTP API target dates cover 2019/2020 boundaries, interior dates and leap day:
2019-01-02, 2019-06-15, 2019-12-31, 2020-01-02, 2020-02-29, 2020-12-31. All 3,996
aligned rows match raw logit/probabilities and exact ranks/all five K. Additional
actual missing-weather/no-positive days, baseline without artifact, generated
layout, history cutoff, additive explanation, outcomes and CSV scopes pass.
The standalone core verifier checks all 727,938 references with unchanged
rtol=1e-9/atol=1e-10; existing full regression also exercises frozen retraining,
CV and four custom families. Actual final counts/commands are in
[audit/app04_verification.json](audit/app04_verification.json).

A genuine Uvicorn process was called over localhost TCP from outside checkout
CWD. Health/status/OpenAPI/models/dates/geography/predictions/details/analytics/
exports work. An isolated tracked HEAD without ignored datasets/references/
geography starts and serves verified aggregate analytics while replay explains
missing inputs. A separate generated-only layout supports replay/curves without
reference CSVs. This is backend-only verification, not AC-20 full application
launch. The smoke harness stopped owned Windows process trees and verified closed
ports. Warm uncached 666-row inference, TOP-K and details meet their measured
backend targets; actual hardware/timings and payload sizes are in evidence.

Backend requirements and transitive constraints are separate. A fresh
`.venv-backend` has the unchanged nine direct ML versions plus the pinned backend
stack and passes `pip check`; the research `.venv` is untouched and also passes.
The historical platform lock is not claimed to be freshly recreated. Starlette's
HTTPX TestClient deprecation warning remains documented; the compatible pinned
HTTPX tests pass. No telemetry SDK/exporter or hidden data acquisition is used.

The 239-file protected baseline has 235 identical files. Only four documented
hash-preserving adapters changed: confined prepared-runtime reads in storage,
readiness/geography, and generated cohort selection in daily inference. All
scientific inputs, official artifacts/config/manifests/datasets/reports, original
dependencies, notebooks, README/spec/roadmap/design remain unchanged. No research
outputs, geometry, detailed predictions, caches or private evidence are committed.

Remaining limits: unresolved publication/redistribution and source-code licence
review, contemporary geometry without historical-continuity proof, excluded
snapshots/detailed references absent after clone, no macOS/Apple Silicon check,
frontend/visual/user-state acceptance, training lifecycle and complete application
launch. UI-dependent criteria remain PARTIAL. The API contracts are ready for a
separately assigned APP-05. Stop before APP-05. The standing user instruction
requires commit/push after verification; the enclosing commit delivers this stage.

## APP-05 completion record

APP-05 is **VERIFIED**. The clean main baseline was APP-04 commit
`95c34e361e6d2d06b052455407b303ef1aae9189`. `frontend/` now contains the React
shell, strict TypeScript generated contracts/client for all 24 existing API
paths, adapted warm-neutral shadcn/Radix controls, hash navigation, both workspace
layouts and independent real readiness. Only health/status/models are requested
by mounted UI. Training input readiness is not presented as an implemented API;
NOT_LOADED is expected. Cancellation, stale responses, loading, missing inputs,
artifact integrity, offline errors and retry have explicit behavior.

The exact Node 26.13.0/npm 11.20.0 toolchain and dependency lock pass `npm ci`,
OpenAPI generation, typecheck, lint, 49 Vitest tests and production build. Real
Chromium checks pass all three scenarios: primary navigation/controls/layouts;
a separate new Chromium process with keyboard checks, owned-backend shutdown and
Retry recovery without reload; and tracked-only/missing-artifact fixtures with
independent aggregate readiness. There are zero final failed/skipped/flaky tests.
All six page/viewport combinations fit 1280×720, 1440×900 and 1920×1080 without
global overflow or header overlap; panel scrolling remains intentional. Private
screenshots, logs and network evidence are under `.runtime/verification/app05/`.
The deliberate backend outage produces the expected failed health/502 resource
message; normal scenarios have no console errors and all have no page errors.
No prediction/training request occurs; the original server stays NOT_LOADED.
Owned services are stopped and their listener ports checked closed.

Backend `pip check` passes. The unchanged backend's full suite has **188 passed**,
with **54 passed** in the separately required API/boundary suite. Both have zero
failed/skipped and the existing documented HTTPX TestClient deprecation warning.
All **258 protected files** are byte-identical to the APP-05 baseline, including
backend/core, official models/config/manifests/datasets/reports, Toronto modules,
notebooks, ML dependencies, README, specification, roadmap and both design PNGs.
No backend fixes or ML/environment changes were necessary.

AC-18/19/22 remain **PARTIAL** overall, with their foundation portions verified.
Full application/launcher, map and prediction state, actual analytical dashboards,
training jobs, platform checks and final release are unimplemented later stages.
Publication/redistribution and overall licence review remain open; geometry is
contemporary, and excluded datasets/geometry/detailed references are absent from
a clean clone. Tracked-only readiness is not full clean-clone application launch.
No excluded assets or runtime evidence are committed. The standing instruction
authorizes commit/push after verification. APP-06 prerequisites are ready; this
stage stops before APP-06. Commands, actual totals, hashes, screenshots and limits
are recorded in [the frontend guide](FRONTEND_FOUNDATION.md) and
[APP-05 evidence](audit/app05_verification.json).
