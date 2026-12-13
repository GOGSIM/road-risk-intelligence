# Application implementation status

Last local preparation/review: 2026-12-13 (Europe/Moscow). APP-10 scientific/regression/trace checks retain their December 10–11 scope; APP-11 limited smoke and documentation review are separate.

| Field | Verified state |
| --- | --- |
| Application version | V1.0 target; backend API 1.0 and frontend 0.1.0 with Risk Explorer and Model Lab analytics implemented; no complete application release. Python package metadata remains 0.1.0. |
| Official model version | `ottawa_v2_lr_01` |
| Current stage | APP-10 — BLOCKED: mandatory macOS/Apple Silicon unavailable and TOP-K latency PARTIAL; current Windows live basemap recovered and verified |
| Current stage baseline | `main`, `20b4227a8238455fb3074c1330762b9a4cd09630` (APP-09); clean before APP-10; upstream and real remote main checked. |
| Current repository state | APP-01–09 delivered. APP-10 work preserved and continued: two earlier CSS fixes, one minimal raw-details loader fix, full Windows regression/profiling/docs. APP-11 portfolio materials are now prepared locally under explicit authorization; no blocked-stage Git delivery. |
| Current stage commit identity | APP-10 has no delivery commit; changes remain local and unstaged under the explicit blocked-stage delivery condition. APP-09: `20b4227a8238455fb3074c1330762b9a4cd09630`. |

Sources: [specification](APPLICATION_SPEC.md), [roadmap](IMPLEMENTATION_ROADMAP.md),
[repository audit](REPOSITORY_AUDIT.md), [architecture](ARCHITECTURE.md),
[verification evidence](audit/app01_verification.json),
[fingerprints](audit/app01_fingerprints.csv),
[data availability](audit/app01_data_availability.csv), [ML Core](ML_CORE.md),
[APP-02 evidence](audit/app02_verification.json), [Data Bootstrap](DATA_BOOTSTRAP.md),
[Geographic Data](GEOGRAPHIC_DATA.md), [APP-03 evidence](audit/app03_verification.json),
[Backend API](BACKEND_API.md), [APP-04 evidence](audit/app04_verification.json),
[Frontend foundation](FRONTEND_FOUNDATION.md), [APP-05 evidence](audit/app05_verification.json),
[Risk Explorer](RISK_EXPLORER.md), [APP-06 evidence](audit/app06_verification.json),
[Model Lab analytics](MODEL_LAB_ANALYTICS.md), [APP-07 evidence](audit/app07_verification.json),
[Testing and Verification](TESTING_AND_VERIFICATION.md), [APP-10 evidence](audit/app10_verification.json).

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
| APP-05 | Frontend Foundation & Design System | VERIFIED | APP-01, APP-04 API contracts | Strict typed client on 24 paths; actual health/status/models; 49 Vitest and 3 real Playwright tests; three desktop layouts; fresh-browser outage/Retry recovery; backend 188 full / 54 targeted regressions | Foundation regression retained in APP-06; future analytics/jobs, full launch and cross-platform/release verification remain | `79f23ad82071e68d5c73b5e715d1736472dedc2a` |
| APP-06 | Risk Explorer | VERIFIED | APP-03, APP-04, APP-05 | Real 666-point map/replay; all five K; synchronized details/history/explanation/outcomes/CSV; 74 Vitest, 10 real Playwright, 188 full / 54 targeted backend tests; 258 unchanged protected files | TOP-K end-to-end target is partial in the all-666-row view (144–227 ms without trace); default TOP-K view, warm inference and cached details meet measured goals. Platform/release limits remain | `a51ca9ca132e230f108015e9849e062e7566577f` |
| APP-07 | Model Lab Analytics | VERIFIED | APP-04, APP-05, APP-06 regression | Real 2018/2019/2020 KPI, six period/kind views, exact PR/ROC/reliability inputs, 20 features/37 coefficients, 15 TOP-K checks/24 slice selections, independent KPI proof; 90 Vitest/16 Playwright/189 full and 54 targeted Pytest passed | APP-06 performance remains PARTIAL; cold readiness, unreported raw bias/E/O, platform/release limits documented | Enclosing Model Lab commit; locator above |
| APP-08 | Model Lab Training & Experiments | VERIFIED | APP-02, APP-04, APP-05, APP-07 | Actual official frozen fit/727,938 references; four real families/CV; native subprocess concurrency/cancel/crash recovery; durable UI/results/export; 35 APP-08, 224 full, 54 targeted, 103 Vitest, 18 Playwright passed | APP-06 performance remains PARTIAL; release/platform/data-publication limits remain | Enclosing training commit |
| APP-09 | Quick Launch & Integration | VERIFIED | APP-03 through APP-08 | New source-only Git clone, fresh dependency setup/build, partial analytics, 16 verified local raw imports/five reconstructions, real replay/analytics/reproduction, repeat setup, occupied-port/normal/crash recovery; 21 Playwright and regression checks | Local import is not fresh network acquisition; macOS/publication/full raw-to-report/calibrator run remain unverified; APP-06 performance remains PARTIAL | Enclosing launcher commit |
| APP-10 | Testing & Cross-Platform Verification | BLOCKED | APP-09 | Windows 242 Pytest/105 Vitest and prior 18 live functional + 2 performance passes retained; latest original benchmark, two bounded diagnostics and final four targeted browser scenarios pass separately; prior clone/equivalence retained | Mac unavailable; latest unchanged-source live TOP-K 0/18 idle and 7/18 fit over 200 ms; no proven residual bottleneck or new fix. Live provider works; no single current 23/23 claim | Local only; explicit follow-up forbids commit/push |
| APP-11 | Local Portfolio Preparation | PARTIAL — PREPARED_LOCALLY | APP-10 remains BLOCKED; explicit local-only scope authorized2026-12-13 | README/docs/demo plan/rights/ethics/backlog/resume/readiness prepared; limited Windows smoke | Final release BLOCKED; screenshots/rights/history, Mac and TOP-K acceptance outstanding | No commit/push/tag/release |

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
| AC-03 | Temporal Integrity | APP-02, APP-03, APP-08, APP-10 | PASSED | Real jobs retain 2017-only fit/three temporal folds, 2018-only custom evaluation and 666-row boundary gap; custom succeeds with holdout files absent; leakage/invalid requests rejected | Observed Windows integration passed; independent platform/release acceptance remains in APP-09/10 |
| AC-04 | Data Bootstrap | APP-03, APP-09, APP-10 | PASSED | Standalone CLI; external acquisition of all 16 raw snapshots in clean HEAD archive plus APP-03 changes; all five exact-hash reconstructions; retries/quarantine/missing-data/idempotence tests | Recheck future launcher integration, upstream availability and other platforms |
| AC-05 | Geographic Data | APP-03, APP-10 | PASSED | Official geometry outSR=4326 explicitly returned; 666 exact IDs, zero missing/duplicates/unexpected; GeoJSON/ranges/names/provenance validation | Layer-specific redistribution remains under review; contemporary geometry is not proof of historical continuity; future UI integration |
| AC-06 | Risk Explorer | APP-04, APP-06, APP-10 | PASSED | Current Windows actual live map and separate blocked-provider fallback; real 666-row 2019-01-02/2020-02-29, all K/details/outcomes/CSV/stale guards pass | Current provider restored naturally; no SLA implied. Actual Mac remains AC-21 |
| AC-07 | TOP-K | APP-02, APP-04, APP-06, APP-10 | PASSED | All five K, including 20→5→50; exact membership/coverage, identical scores/ranks/ID, no new prediction POST or history inference; map/list/card stay aligned | All-row UI performance target remains partial; cross-platform/release performance in APP-10 |
| AC-08 | Ranking Synchronization | APP-04, APP-06, APP-10 | PASSED | Real map/list/card selection including outside TOP-K; road/ID search preserves rank; pending settings/navigation/camera preserved; delayed real responses cannot overwrite newer prediction/K/selection/outcomes | Recheck later lifecycle changes and other platforms |
| AC-09 | Historical Baseline | APP-02, APP-04, APP-06, APP-10 | PASSED | Count-based replay/history/CSV, no probability/LR explanation; baseline works with missing classifier; switch back to LR matches references | Future platform verification |
| AC-10 | Intersection Details | APP-02, APP-04, APP-06, APP-10 | PASSED | Real raw features/N/A, weather date 2020-02-26 for leap target, traffic age in days, all four history windows/partial cutoff, actual Plotly data and exact additive logit reconstruction | Cold feature/history loads are distinct from the cached-details performance goal; platform verification remains |
| AC-11 | Observed Outcomes | APP-04, APP-06, APP-10 | PASSED | Default OFF/no target requests; separate actual overlay and counts; zero-positive recall N/A; rankings unchanged; CSV has a separate explicit opt-in; delayed outcomes guarded | Future platform/regression verification |
| AC-12 | Model Lab Metrics | APP-04, APP-07, APP-10 | PASSED | Actual Windows Chromium UI values match verified reports for 2018/2019/2020; raw/calibrated metrics, exact PR/ROC/reliability arrays/bins, period transitions, 20/37 feature/coefficients and independent KPI loading verified | Source definitions/limits retained; raw unreported bias/E/O N/A; independent platform/release regression in APP-10 |
| AC-13 | Error Analysis | APP-04, APP-07, APP-10 | PASSED | 24 actual period/dimension selections match all provided API metric values/segments; fixed TOP-20 labelling persists across all evaluation K; concentration, captured/missed positives and calibration-drift limitations explicit | Missing periods are not synthesized; platform/release regression remains |
| AC-14 | Official Model Reproduction | APP-02, APP-08, APP-10 | PASSED | Actual fresh frozen classifier fit, restored exact sigmoid, all 727,938 saved-reference rows/ranks/K/metrics verified; separate hashed result; missing-reference fallback explicitly distinguished | Observed Windows integration passed; independent platform/release acceptance remains in APP-09/10 |
| AC-15 | Custom Experiments | APP-02, APP-08, APP-10 | PASSED | Four real custom families, strict family parameters/groups, actual development metrics/raw labels/CV, durable history, load/compare/save/export/delete and restart verified | Observed Windows integration passed; independent platform/release acceptance remains in APP-09/10 |
| AC-16 | Training Job Management | APP-08, APP-10 | PASSED | One atomic active subprocess across requests/storage owners; real parallel frozen prediction; owned-tree cancel/timeout/failure/shutdown and actual server-only crash recovery; no phantom completion | Observed Windows integration passed; independent platform/release acceptance remains in APP-09/10 |
| AC-17 | Export | APP-04, APP-06, APP-08, APP-10 | PASSED | Existing applied CSV all/TOP-K/selected/outcome opt-in regressions preserved; actual local configuration JSON and result JSON/CSV downloads with protocol/fingerprints/raw labels; confirmed deletion separate | Observed Windows integration passed; independent platform/release acceptance remains in APP-09/10 |
| AC-18 | Visual Acceptance | APP-05 through APP-10 | PARTIAL | Current production live Risk Explorer/all Model Lab sections at 1280×720, 1440×900, 1920×1080; keyboard/focus/no overflow and corrected drawer/button contrast | Sampled contrast is not full accessibility certification; actual Mac remains unverified |
| AC-19 | Error States | APP-04 through APP-10 | PARTIAL | Current Windows live/controlled missing inputs, corrupted hashes, stale identity, invalid requests, outage/Retry, cancel/failure/crash/recovery/fallback retained | Actual Mac failure behavior remains unverified; provider best-effort limitation persists |
| AC-20 | Clean Clone Launch | APP-03, APP-09, APP-10 | PASSED | Observed Windows source-only clone: genuine venv/npm installation and build; A partial analytics, B documented exact-hash local import/reconstruction, one-port replay/Model Lab/training, C port/shutdown/recovery and repeat bootstrap | No fresh network acquisition claimed; provider availability and other platforms remain independently unverified |
| AC-21 | Cross-platform Verification | APP-09, APP-10 | NOT_VERIFIED | Windows AMD64 CPython 3.11.7/Node 26.13.0/npm 11.20.0 verified; available connections expose only local Windows; user could not identify a real Mac | Actual macOS/Apple Silicon is mandatory; no emulation or inspection substitutes. Exact follow-up commands in TESTING_AND_VERIFICATION.md |
| AC-22 | Automated Tests | APP-02 through APP-10 | PARTIAL | Continuation: 242 full Pytest, 105 Vitest, typecheck/lint/build/pip check, 18 live functional + 2 performance Playwright passed without failures/skips/flaky; prior clone3 retained | No single current 23/23 claim; latency samples exceed target despite successful functional tests. Real Mac suites unavailable; initial failed/skipped runs retained in audit |
| AC-23 | Documentation | APP-11 | PARTIAL | Actual README/launch/architecture/demo/ethics/rights/backlog/resume/readiness materials checked locally | Rights-approved actual screenshots and final documentation/release acceptance pending |
| AC-24 | Final Repository Integrity | APP-01, APP-11 | BLOCKED | Scientific hashes preserved; current sizes/history/pattern scan and Git reviewed | Source examples remain in public reachable history; source/code rights and owner-approved disposition unresolved |

Totals: 4 `PARTIAL`, 1 `NOT_VERIFIED`, 1 `BLOCKED`, 18 `PASSED` (scoped criteria; APP-10 and final release remain BLOCKED).
AC-04/05 certify registered data/geography contracts. AC-20 passes the documented
Windows local-import launch workflow; it does not certify fresh network acquisition
or macOS. Historical acquisition dates and redistribution review stay separate
from observed local technical readiness. Current APP-10 evidence supersedes older
future-stage statements in the historical completion records below.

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

## APP-06 completion record

APP-06 is **VERIFIED**, with the all-row TOP-K performance goal explicitly
**PARTIAL**. The clean main baseline was APP-05 commit
`79f23ad82071e68d5c73b5e715d1736472dedc2a`. Risk Explorer now has real 666-point
MapLibre geography, historical requested/applied replay, all five TOP-K views,
synchronized ranking/map/details, Plotly history, additive ML explanation,
count-only baseline, opt-in observed outcomes and server-generated CSV.
Navigation preserves the actual map/camera and applied state. Independent
generation guards reject late real responses even when abort is ignored.
Backend contracts, generated client, ML adapters and scientific files are unchanged.

Final checks: `npm ci`, typecheck, lint, **74 Vitest**, production build and
**10 real Playwright tests** pass; backend `pip check`, **54 targeted** and
**188 full Pytest tests** pass. There are zero failed/skipped/flaky tests.
The build's large lazy vendor-chunk warning and the backend's existing HTTPX
TestClient deprecation remain documented. The previous 49 Vitest/three browser
foundation scenarios retain their coverage, with only the expected active Risk
Explorer dates/geography requests added to the no-hidden-inference assertion.

Real Chromium/Uvicorn comparisons on 2019-01-02 and 2020-02-29 align **1,332**
observations: raw-logit difference ≤4.45e-16, raw-probability ≤1.12e-16,
calibrated-probability ≤9.98e-17, exact IDs/ranks/all five K memberships.
An extra warm 2019-01-03 comparison aligns 666 rows, raw logit ≤8.89e-16.
Real missing-weather/no-positive dates, all history windows and partial ranges,
zero-difference logit reconstruction, CSV scopes/target opt-in/URL cleanup and
actual Plotly graph data are checked. All **258 protected files** are unchanged.
No standalone core-verifier rerun was needed because no ML adapter changed;
the full regression still covers the existing full-reference/retraining tests.

Browser checks cover normal/fallback maps, all three desktop sizes, keyboard and
focus, bidirectional selection including outside TOP-K, pending settings,
navigation, stale races, backend outage/Retry without reload, real restart 404,
fixture-only 409, missing model/datasets/geography and exact generated copies.
The neutral fallback retains 666 local WGS84 points, selection, details and CSV.
Normal scenarios have no page/console errors; deliberate outage, basemap block,
missing geography and identity conflict have only their explicitly expected
network errors. Owned test services are stopped; no foreign process is stopped.
Private screenshots, traces, detailed responses and logs are not committed.

Trace-free warm inference takes **464 ms**, cached details **17.1 ms**, and map
selection **125.7 ms**. All-row TOP-K HTTP takes **36.8–43.5 ms**, while complete
UI/map updates take **143.5–226.7 ms**; two of six samples exceed the 200 ms goal.
Default TOP-K-list changes in the traced functional run take **136.8–187.4 ms**.
This verifies the measured warm/default conditions, not universal ≤200 ms
latency or a cold-history SLA. Performance evidence preserves both series.

AC-06–11 pass the current Windows Risk Explorer checks. AC-17/18/19/22 remain
PARTIAL overall because later experiment/dashboard/platform work is not done.
Data publication/redistribution and overall licence review remain open; modern
geometry does not prove historical continuity, and excluded datasets/geometry/
detailed references remain absent after clone. Isolated readiness/generated-copy
checks do not certify a complete clean-clone launch or macOS/Apple Silicon.
See [Risk Explorer](RISK_EXPLORER.md) and [APP-06 evidence](audit/app06_verification.json).
The standing instruction authorizes commit/push after verification. APP-07
prerequisites are ready, but APP-07 is not started. Stop here.

## APP-07 completion record

APP-07 is **VERIFIED** on the observed Windows AMD64/Chromium environment.
Baseline: clean main `a51ca9ca132e230f108015e9849e062e7566577f`.
Overview, Features, Calibration, Validation and official read-only archive use
verified reports and existing typed APIs. Metadata/scorecard, coefficients,
curves, tables and slices have independent states and retry. Only active
period/kind curves are requested; bounded deduplication/cache, cancellation and
generation/render ownership reject stale responses. Plotly objects are isolated
from shared styles/cached sources; actual rendered coefficient bars/axes are
checked after navigation. Risk Explorer keeps its map/camera/applied state,
selection, K, outcomes and correct server CSV through analytical navigation.

Scientific checks cover all three periods and both probability kinds, all 20
original registry entries, all 37 transformed coefficients/odds ratios, original
reliability bins, full chart-input hashes, all five K on three periods, 24 actual
slice selections and official archive/CV/protocol sources. AP, micro/macro recall,
counts/probabilities, development/holdout and theoretical random/Dummy distinctions
remain explicit. No synthetic holdout model results or causal claims are added.
Unreported raw bias/E/O remain N/A. Fixed TOP-20 diagnostics do not follow the
separate evaluation K. All scientific tolerances and arrays are unchanged.

Final checks: npm ci, generated OpenAPI, strict typecheck/lint, **90 Vitest**,
production build and **16 real Playwright tests** pass; backend pip check,
**54 targeted** and **189 full Pytest** pass. Final failed/skipped/flaky counts
are zero. Large lazy vendor chunks and the existing HTTPX TestClient warning
remain documented. Cold readiness is observed before unchanged UI assertions;
actual elapsed startup remains measured. No inference/K/details performance
threshold or numerical tolerance was relaxed. Deliberate external basemap block,
missing resources, outage and identity conflict have only expected network errors;
development provider connection resets are recorded separately from final checks.

The separate unchanged-real-response proof shows KPI while curves are still held;
after rapid period/kind changes and release of the old body, the actual graph
matches **2020/raw**. Ordinary trace-free measurements are separate: cold KPI
9.963 s / chart 15.726 s;
warm backend with fresh browser context KPI 0.861 s /
chart 2.872 s. The 2019 calibrated body is
13,986,845 bytes; encoded/decoded/transfer sizes and request counts
remain distinct in evidence. No universal cold-start/chart latency is promised.

The 258-file baseline is rechecked: **255 unchanged**, with only
backend/catalog.py, backend/routes.py and BACKEND_API.md changed to expose the
existing verified group/protocol reports. All protected scientific inputs,
artifacts/config/manifests/datasets/reports, Toronto/Ottawa core, dependencies,
notebooks, README/spec/roadmap/PNGs are byte-identical. Additional frontend
fingerprints confirm unchanged package lock and APP-06 production/performance
test modules. No ML/inference/curve computation changes or standalone-verifier
rerun occurred; existing full-reference/retraining regressions still pass.

APP-06's original two-of-six all-row TOP-K samples over 200 ms remain a **PARTIAL**
performance acceptance, without repair in APP-07. Publication/redistribution and
licence review remain open; modern geometry is not historical continuity;
excluded datasets/geometry/detailed references are absent after clone. Isolated
fixtures are not full clean-clone launch or macOS/Apple Silicon verification.
AC-12/13 pass current Windows checks; AC-18/19/22 stay PARTIAL overall. See
[the guide](MODEL_LAB_ANALYTICS.md) and [APP-07 evidence](audit/app07_verification.json).
Only owned test services are stopped; private evidence is excluded from Git.
The standing instruction authorizes commit/push after verification. APP-08
prerequisites are ready, but APP-08 is not started. Stop here.

## APP-08 completion record

APP-08 is **VERIFIED** on observed Windows AMD64/Chromium. Actual official
retraining uses 242,424 rows / 2,470 positives, restores frozen calibration and
verifies 727,938 registered reference observations with original tolerances.
Four custom families use only development data; real three-fold CV, generated/mixed
cohort layout, missing-reference artifact fallback, corrupted canonical/reference
rejection and custom training with missing artifact/holdouts are verified.

Final checks: **103 Vitest, 18 Playwright, 224 full Pytest, 54 targeted backend
and 35 APP-08 tests passed**, no failed/skipped/flaky. Typecheck/lint/build/npm ci/
pip check passed; the read-only core verifier also checks 727,938 reference rows.
Actual live training/cancel/restart/persistence/compare/export/delete, all previous
Risk Explorer/analytics regressions, independent KPI proof and desktop layouts
are recorded in [APP-08 evidence](audit/app08_verification.json).

The original 258-file inventory now has **251 unchanged** and seven explicitly
reviewed engineering/core adapter/API-doc changes; all protected scientific
artifacts/configs/manifests/datasets/reports/notebooks/dependencies/README/spec/
roadmap/design remain unchanged. The expanded 338-file baseline and detailed hashes
are in ignored evidence. APP-06 production/performance modules remain untouched.

AC-03/14/15/16/17 pass current Windows integration; AC-18/19/22 remain PARTIAL
overall. Milestone II is functionally verified on this environment; full clone
launch, macOS/platform/release and publication/licence review remain open. The
APP-06 two-of-six all-row TOP-K samples over 200 ms remain PARTIAL, without repair.
Contemporary geometry does not establish historical continuity; excluded data/
geography/detailed references remain absent after clone. APP-09 prerequisites are
ready, but APP-09 is not started. Stop here.


## APP-09 completion record

APP-09 is **VERIFIED** on observed Windows AMD64/Chromium. The standard-library
bootstrap creates/reuses only the application environment, verifies actual pins,
editable package, npm tree and source/asset identities, delegates data work to
APP-03, and never trains. The launcher owns one exclusive loopback UI/API server,
uses private startup identity instead of foreign health, and retains APP-08
training ownership, shutdown and durable recovery. All 31 OpenAPI paths remain.

The final source-only Git candidate has no copied environment, dependencies,
compiled assets, runtime, datasets, geography, references or experiment history.
Scenario A installs/builds from scratch and shows aggregate analytics with honest
missing replay/training. B imports 16 exact-hash raw snapshots and verified
geography locally, reconstructs all five processed datasets, runs real 2019-01-02
and 2020-02-29 replay, all K/details/CSV, Model Lab and fresh official reproduction.
The 727,938-row reproduction compares to the verified original artifact and saved
aggregate reports because detailed references are absent. Separately, 1,332 HTTP
rows match external registered references. No fresh official-source acquisition
is claimed. Repeated bootstrap reuses environment/dependencies/build, has no data
events and preserves completed history. C leaves a controlled foreign listener
alive, stops only owned backend/workers, and checks normal shutdown plus supervisor
failure/restart without phantom jobs or false completion. New jobs remain possible.

The initial development browser failure identified Windows classifying `.mjs` as
text/plain under nosniff. Explicit JavaScript module MIME fixes static serving;
the final fresh candidate includes this regression assertion. Production Explorer,
ML Core/math, nine ML pins, historical lock and frontend lock are unchanged.
Full suite counts, timings, basemap live/fallback distinction and protected-file
before/after hashes are in [APP-09 audit](audit/app09_verification.json). Private
screenshots/traces/process logs remain excluded from Git.

See [Quick Start](QUICK_START.md) and [Full Research Reproduction](FULL_RESEARCH_REPRODUCTION.md).
The full notebook/raw-to-report sequence and calibrator refit were not executed.
AC-20 passes the documented Windows local-import workflow; AC-21 remains unverified
without macOS/Apple Silicon, and AC-18/19/22/23 remain PARTIAL overall. Publication/
redistribution review, contemporary geometry, missing ignored data/references after
clone, calibration drift/fixed cohort/geographic-generalization limits remain.
APP-06's original two-of-six all-666-row TOP-K samples over 200 ms remain PARTIAL,
without repair. APP-10 prerequisites are ready; APP-10/11 are not started.
The APP-09 trace-free warm run measured inference 1.194 s, cached details 20.1 ms
and all-row TOP-K UI 180.7–393.9 ms (four of six samples over 200 ms). This is
additional evidence for the unchanged PARTIAL performance acceptance.

## APP-10 verification record — blocked complete acceptance

The Windows work verifies the integrated production application and preserves all
scientific tolerances. Full core verification compares the official artifact and
fresh frozen retraining to 727,938 registered reference rows each. Exact daily
ranking/all five K/metrics/reliability match; maximum raw-logit difference is
1.3322676295501878e-15. The classifier restores frozen calibration; full
raw-to-report execution and calibrator refit were not performed.

Two minimal production CSS corrections repair the actual optimized drawer
translation and primary anchor-button contrast. Everything else is test harness,
coverage or documentation. No ML Core/backend/official result/dependency/schema
change occurred. New tests verify actual compiled MIME/API priority/private paths,
source-only candidate boundaries, visual layouts and repeated idle/concurrent
performance. Existing functional/scientific assertions remain.

Automated Windows results are 242 full, 54 backend, 35 training, 15 setup and 3
APP-10 Pytest cases, all passed without skips/failures; 103 Vitest, npm ci,
typecheck/lint/build and pip check pass. Production Chromium evidence distinguishes
initial live failures, explicit neutral-fixture runs and corrected harness runs;
see the audit for exact browser counts and source identities. Real official fit,
four custom families/three folds, concurrency, frozen replay during fit,
cancellation, crash/shutdown recovery and durable history/actions are exercised.
Additional active-job Ctrl+C leaves no owned worker/listener and recovers as
FAILED/BACKEND_SHUTDOWN with an empty active slot.

Final correction batch: **16/16 Playwright passed**, zero failed/skipped/flaky;
the seven unaffected successful fixture scenarios give 23 distinct latest passing
fixture scenarios across recorded runs. Initial live 11/5/7 and first fixture
16/3/4 outcomes remain separate. The new source-only Windows clone passes A/B/C,
including actual installation/build, 16 local raw imports/five reconstructions,
both replay dates, separate 727,938-row artifact/report fallback reproduction,
repeat reuse/history and owned-process/foreign-port recovery. This is not fresh
raw network acquisition or current live-tile certification.

Final protected comparison: 397/415 baseline files unchanged; 18 reviewed
engineering/docs/CSS changes, no unexpected changes. All 245 critical scientific,
dependency, README/specification/roadmap/design files are byte-identical. Original
official model SHA remains `4ddcab1db1c91ce3e74c2c92f426f9c74ffff7bd51b98e30c20aa723cbdd145b`.

Performance remains PARTIAL. The first 18-sample all-666-row UI series has idle
median/max 301.9/491.1 ms (16/18 over 200 ms), concurrent 256.9/501 ms (17/18 over).
The second series has idle 212.75/374 ms (10/18 over), concurrent 151.1/223.1 ms
(1/18 over). Both are retained; APP-06's original two-of-six and APP-09's
four-of-six over-target samples remain. The first prepared server start was
13.882 s; subsequent starts and the repeat batch are recorded separately.
No performance optimization or scientific change hides these results.

APP-10 is **BLOCKED** for full mandatory acceptance. Actual macOS/Apple Silicon
is unavailable; AC-21 stays NOT_VERIFIED. Current approved live basemap access
returned HTTP 403; successful real local-point/neutral-fixture and explicit
fallback tests do not certify live tiles. Milestone III is not fully accepted and
APP-11 has not started. Exact Windows evidence and the real-Mac follow-up runbook
are in [Testing and Verification](TESTING_AND_VERIFICATION.md) and
[the audit](audit/app10_verification.json).

The APP-10 prompt explicitly forbids automatic final delivery as a successfully
completed stage when mandatory checks are blocked. Consequently no APP-10 commit
or push is made; baseline main remains the delivered APP-09 SHA and APP-10 files
remain local for review. Private logs/screenshots/traces, datasets/geography,
references, environments, builds and user experiments stay excluded from Git.
Publication/redistribution/layer/ECCC review, contemporary geometry continuity,
missing ignored inputs after clone, calibration drift/fixed cohort/geographic
limitations, large chunks and Starlette/HTTPX warning remain open. No PC shutdown,
PC restart or power-setting change occurred.

## APP-10 continuation — remaining blockers audited

The complete initial local diff/new files and evidence are preserved in an ignored
recoverable backup before further edits. A minimal DetailsPanel loader correction
removes confirmed K-only raw-feature reloads while retaining latest K on actual
load/retry, all identity/generation guards, 666 rows and authoritative applied
ranking. Two semantic unit checks and the real delayed-response scenario cover it.
Backend/ML code, contracts, frozen data/model/config/pins and tolerances are unchanged.

Current Windows checks pass: 242 Pytest, 105 Vitest, pip check, typecheck/lint/build;
18 functional live browser scenarios and two performance scenarios (zero final
failed/skipped/flaky). Prior source-only clone A/B/C and standalone 727,938-row
artifact/retraining equivalence are retained with their actual source scope;
no new full-clone or single 23/23 claim. No extra acquisition/reconstruction or
standalone verifier command was run; existing full Pytest integration checks remain.

The approved live provider recovered naturally: style, TileJSON, sprites, fonts
and viewport tiles returned 13 HTTP 200 responses in an ordinary browser, with
real Ottawa roads/points, no warning or console errors. Deterministic blocked
fallback passes separately. Earlier 403 and failed diagnostic polls are preserved.

TOP-K remains PARTIAL. The historical 301.9 ms median did not reproduce before
any fix. Paired neutral median/max is 101.25/129.3 ms before and 103.65/124.6 ms
after, no exceedances. The unchanged original live benchmark after the fix still
has idle 173.1/291.8 ms (7/18 over 200 ms) and concurrent-fit 230.05/278.2 ms
(14/18 over). Removed requests fall 6→0 and diagnostic commits 49→34; these counts
are not a claim that the fix explains historical latency variability. The largest
remaining interval is HTTP completion→coherent map marker; profiles do not isolate
the worst cases to one component/locator/GPU cause. All samples and caveats remain.

The 415-file baseline now has 396 unchanged/19 reviewed engineering changes;
all 245 critical files are byte-identical. Six new APP-10 files are outside that
baseline. Main remains the delivered APP-09 SHA, with APP-10 changes local and
unstaged under the explicit blocked-stage delivery rule. AC-21 NOT_VERIFIED
(no authorized real Mac); AC-18/19/22 PARTIAL. APP-10 BLOCKED, Milestone III not
fully accepted, APP-11 NOT_STARTED. Publication/licence, contemporary geometry,
ignored clone inputs, full raw-to-report/calibrator refit, drift/fixed cohort,
large chunks and Starlette/HTTPX limitations remain. No PC/power changes occurred.

## APP-10 TOP-K follow-up — bounded investigation, no speculative fix

All starting 19 modified/six new files and previous evidence were backed up before
the follow-up. The single unchanged original live-map benchmark (1440×900, 666
rows, warm, trace off, 18 samples per condition) has idle median/max
**131.55/160.5 ms, 0/18 over 200 ms**, and real-fit **195.6/251.7 ms, 7/18 over**.
HTTP median/max is 45.35/66.8 ms idle and 53.45/83.1 ms during fit. The idle
improvement precedes any change; previous slower samples remain registered.

Temporary generation-correlated timing confirms redundant whole-style
invalidation but only 0.2 ms median style work; skipping it does not consistently
improve UI latency. The largest measured interval is matching MapLibre render
to marker React commit (idle 65.35/83.6 ms median/max; fit 67.25/73.7 ms). One
additional targeted recordView/query experiment finds only 2–4 ms synchronous
work and no consistent benefit from skipping it. No primary CPU/GPU/scheduling
cause is established. The slow tail does not reproduce under diagnostics; its
different timing cannot certify the unchanged acceptance target.

No new production fix was made. Six instrumented source files were restored
byte-for-byte, two temporary files removed, and the previous noK raw-details
loader fix preserved. Final typecheck/lint/build/build-identity, pip check and
105 Vitest pass. Four targeted production browser scenarios pass without
failures/skips/flaky, covering real 2019/2020 replay, all K, synchronization,
details/outcomes/CSV/stale guards/navigation and separate basemap fallback.
The original benchmark and two diagnostic scenarios pass separately. Earlier
242 Pytest, 18 live functional/two performance and clone/scientific results retain
their real scope; no new whole-suite 23/23 or standalone scientific run is claimed.

Actual live roads/points work; the previous 13/13 HTTP 200 evidence is retained
separately from controlled fallback. All 245 critical files remain byte-identical;
396/415 baseline files unchanged, 19 reviewed engineering changes. Only the three
requested documentation files changed relative to this follow-up's starting
snapshot. The next concrete step is a bounded scheduler/compositor capture around
the first real >200 ms sample, without React layout marks, correlating current
generation and actual frame presentation before selecting any fix.

TOP-K remains PARTIAL; macOS/Apple Silicon remains unavailable, AC-21 NOT_VERIFIED,
AC-18/19/22 PARTIAL, APP-10 BLOCKED and Milestone III not fully accepted. Main/HEAD
stays at APP-09 `20b4227a8238455fb3074c1330762b9a4cd09630`, 19 modified/six new,
unstaged. No commit/push under the explicit follow-up prohibition; APP-11 not
started. Publication/licence, contemporary geometry, ignored clone inputs,
raw-to-report/calibrator-refit and platform/performance limitations remain.

## APP-10 Chromium trace — single capture, inconclusive slow tail

Starting changes/evidence were backed up again. One actual bounded trace used
unchanged production source/build, Chromium 159.0.8154.6, live basemap,
1440×900/all 666 rows/warm resources and genuine RF1000 fit. Category enumeration
preflight failed before trace/fit (one failed harness run, retained); explicit
filters then produced the one successful capture (one passed, no skips/flaky).
Capture wrapper: 4.688 s, 32 MiB buffer/20 s limit, no data loss, no React marks
or CPU sampling. No further diagnostic series was run.

All 18 traced samples are below 200 ms: median/max **127.15/137 ms**, HTTP
38.6/46 ms. The uninstrumented active-fit baseline remains **195.6/251.7 ms,
7/18 over**. The −68.45 ms median difference is not an isolated overhead estimate
or an optimization. There is no reproduced slow sample; upper/lower normal
subgroups cannot establish the historical tail's cause.

Normal samples show a real browser command wait after the risk-map RAF callback:
`GLES2::ReadPixels`/`WaitForCmd`, median/max wait54.797/61.614 ms. The largest
main-thread task has 63.150/72.879 ms wall versus 9.109/14.503 ms CPU. GC/layout
are small in these windows. This identifies waiting in normal browser rendering,
not a proven removable application bottleneck or a cause of >200 ms outliers.
Compositor frame events lack marker-generation pixel labels and cannot replace
the unchanged acceptance endpoint. GPU/driver/OS scheduling and actual fit CPU
competition are not individually attributed.

Result **INCONCLUSIVE**; production code unchanged, no fix/control benchmark,
no repeat of the same experiment. One capture checks exact full-cohort/all-K
ranking, no inference/raw-detail reloads, map/card/viewport consistency. Real
roads/markers are visible; owned fit cancelled and services stopped. Previous
regression/scientific evidence is retained; no redundant full-suite/data work.
The 415-file inventory remains at 396 unchanged/19 reviewed changes; all 245
critical files are byte-identical. Only the three requested documents changed in
this pass. APP-10 BLOCKED, TOP-K PARTIAL, macOS AC-21 NOT_VERIFIED; no commit/push,
APP-11 NOT_STARTED. All publication/data/geometry/platform limitations remain.

## APP-11 — portfolio materials prepared locally, final release blocked

On 2026-12-13 the owner authorized local material preparation despite APP-10's
unmet prerequisite. This supersedes older NOT_STARTED statements only for that
restricted scope. README now reflects the implemented app, verified calibrated
metrics and four distinct reproducibility levels. Quick Start/architecture and
new demo/rights/ethics/backlog/resume/readiness documents are prepared in English.
The initial pass created no promotional images. A subsequent explicit README
request adds three local aggregate-only Model Lab captures and two saved-report
figures; publication rights remain unresolved. No video was created.

Limited Windows checks pass: pip check, frontend typecheck/lint/build/build
identity and one real integrated Chromium smoke (same-origin UI/health/API,
2019-01-02/666 rows, exact 2019 Model Lab KPI). No new fit, acquisition, clone,
performance investigation or full-suite rerun. Earlier APP-10 evidence is retained
with its original scope. Untraced fit 7/18 over 200 ms and trace INCONCLUSIVE remain;
TOP-K PARTIAL, macOS AC-21 NOT_VERIFIED, APP-10 BLOCKED. No acceptance target or
scientific tolerance changed.

Read-only review confirms public GitHub visibility and main at the APP-09 SHA;
source samples in notebooks 17–18 remain in HEAD/reachable0ba38ce. This is a
publication-facing AC-24 BLOCKED condition, not resolved by public visibility.
AC-23 remains PARTIAL without publication-approved actual screenshots. No licence was chosen,
source removed, history rewritten, external contact made or dataset uploaded.

The earlier APP-10 source/tests and audit/verification report are intact. Only
portfolio/technical documentation is changed; the authorized README rewrite is
an explicit exception to its older protected hash. All official scientific
artifacts/inputs/reports/notebooks/pins/specification/roadmap/design are preserved.
See [Portfolio Readiness](PORTFOLIO_READINESS.md) and [APP-11 preparation evidence](audit/app11_preparation.json).
Portfolio Materials Prepared Locally: PARTIAL; Final Release Readiness: BLOCKED.
No commit, push, tag or release; working changes stay local for owner review.

### APP-11 three-README follow-up — 2026-12-13

Prepared README.md (English), README-ru.md (parallel Russian translation) and
README-ml.md (detailed English ML study), with reciprocal navigation, quick launch,
actual metric tables and local image provenance. Three real production Model Lab
screens were captured in a separate passing 1/1 browser test; two additional
figures re-express existing aggregates without new fits or scientific changes.
No map/individual prediction/user-result content is included. This is local
preparation only; it does not resolve publication, APP-10, TOP-K or macOS blockers.
All prior APP-10 edits/evidence are preserved. No commit/push/tag/release.

## Subsequent Git delivery authorization — 2026-12-13

After reviewing the three-README preparation, the owner explicitly requested
commit/push of all accumulated reviewed changes. This supersedes the earlier
local-only delivery restriction for the current candidate, including its draft
aggregate screenshots/figures. It does not declare APP-10 or APP-11 VERIFIED,
resolve source/derived-content rights, authorize a release/tag, certify macOS,
or close TOP-K performance acceptance. Earlier no-delivery statements describe
the preparation phase; its evidence and limitations are retained. Raw datasets,
geography, detailed predictions, local experiments, logs and runtime backups
remain excluded from Git.
