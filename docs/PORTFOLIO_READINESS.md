# Portfolio readiness — local preparation only

Review: **2026-12-13**, Europe/Moscow. **Portfolio Materials Prepared Locally**
is separate from **Final Release Readiness: BLOCKED**. APP-11 is PARTIAL local
preparation, not VERIFIED. APP-10 remains BLOCKED; the owner explicitly authorized
only documentation/material preparation despite that unmet stage dependency.
Application V1 is not declared fully complete.

## Materials prepared locally

- Main English [README](../README.md), parallel [Russian overview](../README-ru.md) and detailed [ML research document](../README-ml.md): actual application, verified metrics, launch modes, scientific methodology and reproducibility boundaries.
- Updated [Quick Start](QUICK_START.md) and [architecture](ARCHITECTURE.md).
- [Demo/capture plan](DEMO_SCENARIO.md), [ethics/privacy](ETHICS_AND_PRIVACY.md), [source rights inventory](DATA_USAGE_AND_RIGHTS.md), [future backlog](PRODUCTIONIZATION_BACKLOG.md) and [three resume bullets](RESUME_BULLETS.md).
- This acceptance matrix and [machine-readable preparation evidence](audit/app11_preparation.json).

The initial pass created no portfolio captures. The subsequent explicit README
request adds three real aggregate-only Model Lab screenshots and two saved-report
figures to the local draft; [provenance](portfolio/README.md) records their scope.
They are not cleared for public redistribution. No video or fake job result was
created; private APP-10 captures remain separate verification material.

## Current limited verification

Observed Windows AMD64, Python 3.11.7, Node 26.13.0/npm 11.20.0. pip check,
frontend typecheck/lint/build and integrated build identity pass. Existing commands
and flags were checked with bootstrap/run_app/prepare_data `--help`; no installation,
acquisition, clean clone or training was run. One real production-launch Chromium
smoke passes: UI/health/status/evaluation on a single localhost origin, actual
2019-01-02 prediction with 666 unique IDs/TOP-20 and correct dates/model, plus four
2019 Model Lab KPI matched exactly to the scorecard. No 5173 requests, screenshots,
video or page errors. The owned launcher was stopped normally.

This is not a full APP-10 regression rerun or new platform certificate. Retained
242 Pytest/105 Vitest and browser runs have their actual source scope. The four
recent targeted scenarios and 18 functional+2 performance runs are separate; no
single 23/23 pass is claimed. APP-09 clone A/B/C used exact local originals and
reconstruction, not new raw network acquisition.

## Unchanged performance/platform boundary

The latest untraced fit benchmark is 195.6 ms median/251.7 ms maximum, **7/18 over 200 ms**.
The single Chromium trace is 127.15/137 ms,0/18 over, with **INCONCLUSIVE** result
for the slow tail. Normal-sample command waits do not prove a fix or universal
latency compliance. TOP-K performance remains PARTIAL. No performance work was
repeated in APP-11. Actual macOS/Apple Silicon is NOT_VERIFIED; no environment
became available. Full raw-to-report execution/new-calibrator equivalence is
also unverified, distinct from successful frozen-classifier retraining.

## AC-01–24 matrix

Environment for PASSED technical rows: recorded **Windows AMD64**, with source
identity and limitations in [APP-10 evidence](audit/app10_verification.json).
No status is raised merely because documentation was written. AC-24 is explicitly
BLOCKED for publication-facing repository integrity by the confirmed history/rights
issue; the older partial engineering review remains historical evidence.

| Criterion | Name | Status | Evidence | Remaining requirements / boundary |
| --- | --- | --- | --- | --- |
| AC-01 | Research Integrity | PASSED | APP-10 protected inventory/scientific; current APP-11 fingerprint check | Keep official research identity; no publication grant |
| AC-02 | Prediction Equivalence | PASSED | APP-10 scientific:727938 aligned rows per loaded/retrained model; original tolerances/ranks/all K | Other platforms require direct execution; no tolerance relaxation |
| AC-03 | Temporal Integrity | PASSED | APP-02/08/10 temporal split/folds,2017 fit/2018 calibration,666-row gap | Operational reporting-delay assumptions remain; no live claim |
| AC-04 | Data Bootstrap | PASSED | APP-03 exact 16 acquisition/five reconstruction; APP-09 import/partial workflows | Source-specific publication rights remain unresolved; current acquisition not rerun |
| AC-05 | Geographic Data | PASSED | APP-03/06/10 exact 666 WGS84 IDs, current layer/source provenance | Contemporary geometry is not historical continuity; layer redistribution REVIEW_REQUIRED |
| AC-06 | Risk Explorer | PASSED | APP-06/10 real map/replay; APP-11 one real 2019 replay smoke | Scope observed Windows; no final platform acceptance |
| AC-07 | TOP-K | PASSED | APP-06/10 exactfiveK, unchanged scores/ranks/identity, no new inference | Functional pass only; latency target remains PARTIAL |
| AC-08 | Ranking Synchronization | PASSED | APP-06/10 map/list/card/search/pending/navigation/stale response scenarios | Future changed builds/platforms need regression |
| AC-09 | Historical Baseline | PASSED | APP-06/10 count-based baseline/history and no LR explanation | Counts never interpreted as probability; other platforms pending |
| AC-10 | Intersection Details | PASSED | APP-06/10 raw missing values, lag/history cutoffs, additive logit reconstruction | Associative explanation; historical traffic/weather limitations retained |
| AC-11 | Observed Outcomes | PASSED | APP-06/10 outcomes explicit opt-in, undefined recall/null and ranking unchanged | No target leakage or default outcome disclosure |
| AC-12 | Model Lab Metrics | PASSED | APP-07/10 report/curve input checks; APP-11 four actual 2019 KPI match | Development/calibration not independent; no new full chart validation here |
| AC-13 | Error Analysis | PASSED | APP-07/10 actual slices, fixedTOP-20 labels, concentration and drift | No extrapolation to unavailable periods/K diagnostics |
| AC-14 | Official Model Reproduction | PASSED | APP-08/10 actual fresh fit/restored sigmoid and 727938 reference verification | Not full raw-to-report/calibrator refit; missing-reference fallback separately scoped |
| AC-15 | Custom Experiments | PASSED | APP-08/10 four genuine families, strict parameters/features,2017/2018/CV | No custom calibration or holdout model selection; no new training here |
| AC-16 | Training Job Management | PASSED | APP-08/09/10 concurrency 409/owned subprocess/cancel/recovery/durable history | Windows ownership observed; Mac lifecycle unverified |
| AC-17 | Export | PASSED | APP-06/08/10 CSV scopes/IDs/outcomes plus real experiment exports | Export functionality is not permission to redistribute |
| AC-18 | Visual Acceptance | PARTIAL | APP-10 Windows three desktop sizes, focus, real screenshots as private evidence | Final platform/visual acceptance and permitted portfolio images outstanding |
| AC-19 | Error States | PARTIAL | APP-10 missing/invalid resources, jobs, outage/retry and launcher errors | Cross-platform failures/final acceptance unverified |
| AC-20 | Clean Clone Launch | PASSED | APP-09/10 Windows clone A/B/C, exact local imports and no hidden fit; current launcher smoke | Historical candidate scoped; not fresh network acquisition or new APP-11 clone |
| AC-21 | Cross-platform Verification | NOT_VERIFIED | Observed Windows evidence only; no authorized real Mac arm64 host | Actual macOS/Apple Silicon bootstrap/inference/retraining/jobs/browser tests required |
| AC-22 | Automated Tests | PARTIAL | Retained 242 Pytest/105 Vitest; separately scoped 18 live+2 performance/four targeted; current limited smoke | Mac suites/final complete acceptance absent; no invented combined browser pass |
| AC-23 | Documentation | PARTIAL | APP-11 rewrittenREADME/QuickStart/architecture/demo/ethics/rights/backlog/resume/readiness | Local captures prepared; permission for public use and final documentation/release approval pending |
| AC-24 | Final Repository Integrity | BLOCKED | APP-11 read-only sizes/history/secret patterns/dependencies/integrity/Git review | BLOCKED by source examples in public reachable history, unresolved rights and owner licence decisions; no autonomous history rewrite |

Totals: **18 PASSED**, **4 PARTIAL**, **1 BLOCKED**, **1 NOT_VERIFIED**. PASSED
means the stated observed technical scope, not full cross-platform release or
legal clearance. AC-18/19/22 retain their partial overall scope. AC-23 lacks
rights-approved screenshots; AC-24 cannot pass while source-data history and
publication obligations are unresolved.

## Repository and data review

Current review covers 366 tracked files,484 unique reachable historical blobs,
31 notebooks, dependency/official hashes and publication candidates. No
high-confidence private-key/GitHub/OpenAI/AWS credential pattern matches were found;
this is not proof of the absence of arbitrary secrets. The largest committed file
is notebook 13 at 601643 bytes; no tracked file exceeds 50 MiB. Historical notebooks
01–18 retain outputs, including source examples in 17–18; notebooks 19–31 have zero
outputs. No notebook output was cleared or rewritten here.

The repository is currently public and the remotely observed main matches local
APP-09 HEAD 20b4227a8238455fb3074c1330762b9a4cd09630. Registry/weather samples remain
in HEAD and reachable commit 0ba38ce. Existing visibility does not clear rights or
show that prior holds were resolved. Owner review of exposure/rights and any
separately authorized remediation plan is required. No history rewriting or new
publication occurred. See [rights inventory](DATA_USAGE_AND_RIGHTS.md).

Original model/config/data/reports/notebooks/ML code/pins/tolerances/specification/
roadmap/design remain unchanged. The previously protected inventory includes
README; its rewrite is a newly authorized documentation exception, not scientific
hash drift. All other 244 files in that 245-entry critical subset remain byte-identical.
Current before/after inventories and the existing APP-10 diff/new files are backed
up in ignored runtime storage. APP-10 source/tests, audit and verification report
remain unchanged; architecture/status receive explicit APP-11 documentation updates.

## Conditions before any future release

1. Resolve source-specific publication/derived-data rights, ECCC downstream obligations and layer-specific REVIEW_REQUIRED; review existing public notebook history and obtain owner-approved disposition/remediation decisions.
2. Obtain the owner's code-licence and third-party notice decisions; review the new local aggregate captures, any further images/results and approve specific public materials with attribution.
3. Complete mandatory real macOS/Apple Silicon checks and unresolved APP-10 visual/error/test/performance acceptance without weakening criteria or tolerances.
4. Review full research reproduction limits, final candidate documentation/content and all 24 criteria against actual evidence; obtain separate explicit authorization for any commit/push/tag/release/publication.

No delivery is authorized by this report. Source-code licensing, history changes,
external contact and publication remain owner decisions. No claim of production
safety, fairness or operational effectiveness is made. Local preparation ends
with these materials and registered blockers.

## Three-README follow-up — local draft

The English overview and Russian translation share section anchors, images,
commands, metric values and navigation. The detailed ML README adds target/data
contracts, temporal folds, all 20 inputs/37 coefficients, raw/calibrated metrics,
all five evaluation K, real error/concentration findings and exact reference
comparison boundaries. It starts with Ottawa V2, without a prior pilot narrative.
A separate real production capture test passed 1/1 without acquisition or fit.
Earlier APP-11 smoke/APP-10 results retain their original scope; no acceptance
status is raised. AC-23 stays PARTIAL pending approved public materials, AC-24
BLOCKED, AC-21 NOT_VERIFIED, TOP-K PARTIAL and APP-10 BLOCKED. No Git delivery.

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

## Visual-presentation follow-up — 2026-12-13

Centered mastheads, a local intersection mark, ten technology badges and a shared
seven-image English/Russian gallery now include actual live-map replay, details,
observed outcomes and experiment controls. Separate initial/refined capture runs
each pass 1/1; no new fit or performance investigation occurred. Map attribution
is retained and the asset provenance records the expanded derived-content scope.
Owner Git authorization remains in effect; rights/platform/performance acceptance
statuses are unchanged. Documentation polish is not final release certification.
