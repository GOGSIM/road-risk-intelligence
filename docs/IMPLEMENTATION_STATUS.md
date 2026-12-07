# Application implementation status

Last verification date: 2026-12-07.

| Field | Verified state |
| --- | --- |
| Application version | V1.0 target; no executable application released. Existing Python package metadata is 0.1.0. |
| Official model version | `ottawa_v2_lr_01` |
| Current stage | APP-01 — VERIFIED; stopped before APP-02 |
| Baseline repository | `main`, `6706e98a4327bf44bba3dbb6ba8d657ce44e552b`; initially no tracked differences; four requirement/design inputs untracked |
| Current repository state | Foundation documents/evidence and precise ignore rules prepared and verified for the requested local commit; no application, API or frontend |
| Stage commit identity | Not assigned when this document was authored. Locate the enclosing foundation commit using `git log -1 --format=%H -- docs/ARCHITECTURE.md`; later stages should record their already-existing commit hashes explicitly. |

Sources: [specification](APPLICATION_SPEC.md), [roadmap](IMPLEMENTATION_ROADMAP.md),
[repository audit](REPOSITORY_AUDIT.md), [architecture](ARCHITECTURE.md),
[verification evidence](audit/app01_verification.json),
[fingerprints](audit/app01_fingerprints.csv),
[data availability](audit/app01_data_availability.csv).

## Stage register

Statuses: `NOT_STARTED`, `IN_PROGRESS`, `IMPLEMENTED`, `VERIFIED`, `BLOCKED`.
An unimplemented stage is not marked blocked solely because it depends on future
work. The issue column records concrete constraints for that work.

| Stage ID | Stage | Status | Dependencies | Verification evidence | Remaining issues | Git commit |
| --- | --- | --- | --- | --- | --- | --- |
| APP-01 | Repository Audit & Application Foundation | VERIFIED | Completed Ottawa V2 research | Audit, architecture, status and evidence files; 62 registered hash checks; 214 files preserved; daily smoke; document/scope checks | No APP-01 blocker; release/geometry/platform limits remain recorded | Enclosing foundation commit; locator above |
| APP-02 | Reusable ML Core | NOT_STARTED | APP-01 | Sources mapped in repository audit; research verifier reused, core not extracted | Full 727,938-row equivalence, temporal/feature contracts, ranking, metrics, contributions; local verified snapshots required | — |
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
application. No application criterion is `PASSED` in APP-01.

| Criterion ID | Criterion name | Responsible stages | Current status | Evidence | Remaining verification |
| --- | --- | --- | --- | --- | --- |
| AC-01 | Research Integrity | APP-01, APP-02, APP-10 | PARTIAL | Registered hashes match; existing research files/notebooks preserved; trusted daily smoke passes | Extracted ML Core equivalence and ongoing application write-isolation checks |
| AC-02 | Prediction Equivalence | APP-02, APP-10 | PARTIAL | Actual one-row/666-row smoke; historical full verification CSVs preserved | Newly extracted core against all 727,938 raw-logit/raw-probability/calibrated references at recorded tolerances |
| AC-03 | Temporal Integrity | APP-02, APP-03, APP-08, APP-10 | PARTIAL | Frozen split/calibration inspected; notebook masks/history/weather rules mapped | Extracted feature/split tests, bootstrap equivalence and prevention of holdout tuning/outcome leakage through the application |
| AC-04 | Data Bootstrap | APP-03, APP-09, APP-10 | NOT_VERIFIED | Local/clone availability and fingerprint inventories exist; no bootstrap | Implement permitted acquisition, schema/hash checks and missing/changed snapshot handling without source edits |
| AC-05 | Geographic Data | APP-03, APP-10 | BLOCKED | 666 unique IDs matched, finite coordinate pairs; saved attributes lack verified CRS; no WGS84 GeoJSON | Authoritative CRS or official WGS84 geometry, exact ID matching, valid geographic ranges and attribution |
| AC-06 | Risk Explorer | APP-04, APP-06, APP-10 | NOT_VERIFIED | Approved layout inspected; page/API absent | Working historical date flow, 666 real scores without fit, map and backend agreement |
| AC-07 | TOP-K | APP-02, APP-04, APP-06, APP-10 | NOT_VERIFIED | Research ranking sources identified; verifier checks TOP-20 only | Application K=5/10/20/50/100, exact counts/coverage and no score mutation or unnecessary inference |
| AC-08 | Ranking Synchronization | APP-04, APP-06, APP-10 | NOT_VERIFIED | Requested/applied state conventions documented | Real map/list/details synchronization, search ranks and stale-response handling |
| AC-09 | Historical Baseline | APP-02, APP-04, APP-06, APP-10 | NOT_VERIFIED | `collisions_365d` baseline sources identified | Core/API/UI deterministic count ranking and correct method switching/labels |
| AC-10 | Intersection Details | APP-02, APP-04, APP-06, APP-10 | NOT_VERIFIED | Registry names and notebook interpretation sources inspected | Actual detail values, bounded history, string IDs, annotations and contribution reconstruction |
| AC-11 | Observed Outcomes | APP-04, APP-06, APP-10 | NOT_VERIFIED | Specification only | Default off, correct targets, immutable scores/ranks, daily metrics and N/A recall on no-positive days |
| AC-12 | Model Lab Metrics | APP-04, APP-07, APP-10 | PARTIAL | Official scorecard/config/metadata agree; report sources identified; macro/micro ambiguity documented | Real dashboard values and curves by period, correct AP terminology, honest missing results |
| AC-13 | Error Analysis | APP-04, APP-07, APP-10 | PARTIAL | Existing diagnostic reports preserved and interpretation sources mapped | Application slices, TOP-20 labels, unchanged definitions and visible drift/concentration limitations |
| AC-14 | Official Model Reproduction | APP-02, APP-08, APP-10 | NOT_VERIFIED | Historical notebook 30 retraining evidence only | Real application fit with frozen settings/calibrator restoration, stage reporting, reference comparisons and isolated output |
| AC-15 | Custom Experiments | APP-02, APP-08, APP-10 | NOT_VERIFIED | Four researched model families identified | Actual fitting, valid hyperparameters/features/protocol, separate persistence and protected official reports |
| AC-16 | Training Job Management | APP-08, APP-10 | NOT_VERIFIED | Planned subprocess/storage conventions | One active job, responsiveness, actual cancellation, errors, restart recovery and durable history |
| AC-17 | Export | APP-04, APP-06, APP-08, APP-10 | NOT_VERIFIED | Export requirements retained | Actual CSV content, leading zeros, applied date/method, exact K and explicit outcomes opt-in |
| AC-18 | Visual Acceptance | APP-05 through APP-10 | NOT_VERIFIED | Both 1280×720 reference images inspected; no application screenshots | Working UI at 1280×720, 1440×900, 1920×1080; keyboard/status accessibility, overflow and real actions |
| AC-19 | Error States | APP-04 through APP-10 | NOT_VERIFIED | Future failure boundaries documented | Missing data/model/basemap, invalid inputs, training failure and empty states through real API/UI |
| AC-20 | Clean Clone Launch | APP-03, APP-09, APP-10 | NOT_VERIFIED | HEAD file inventory proves datasets/references are absent after clone | Actual clean setup/build/launch/prediction/analytics/training; investigate original snapshot reacquisition and record any unavailable source as blocker |
| AC-21 | Cross-platform Verification | APP-09, APP-10 | NOT_VERIFIED | Current Windows CPython 3.11.7 smoke and recorded ML environment only | Actual application training/load/inference on Windows and macOS/Apple Silicon with Python/Node versions recorded |
| AC-22 | Automated Tests | APP-02 through APP-10 | NOT_VERIFIED | Existing read-only verifier passed; no tests directory or application suites | Meaningful Pytest, Vitest and Playwright core/API/state/workflow/isolation tests |
| AC-23 | Documentation | APP-09, APP-11 | PARTIAL | Specification, roadmap, audit, architecture, tracker and approved references available | Actual application README/Quick Start/screenshots, test instructions, ethics/privacy, backlog and resume bullets |
| AC-24 | Final Repository Integrity | APP-01, APP-11 | PARTIAL | Scope-limited changes reviewed; research preserved; no datasets added; new-text scan and Git checks | Final application dependency/release review; historical source-data publication issue and source-code licence decision remain open |

Totals: 7 `PARTIAL`, 16 `NOT_VERIFIED`, 1 `BLOCKED`, 0 `PASSED`.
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
