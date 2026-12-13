# Integrated application verification — APP-10

APP-10 verifies existing functionality; it adds no model family or product feature.
The current platform boundary is **Windows AMD64 only**. No real macOS/Apple
Silicon execution host was available in this session; the user could not identify
one. This is a mandatory platform blocker, not evidence of incompatibility or
compatibility. APP-10 must not be labelled fully VERIFIED or delivered as a
completed stage while this remains unresolved. Final counts, measurements and
criterion-by-criterion results belong to [the audit](audit/app10_verification.json).
APP-11 has not started; this is verification evidence, not portfolio material.
The initial results below remain historical evidence. The continuation section
records subsequent measurements and supersedes only their current availability
and acceptance interpretation; it does not erase failed or slower runs.

## Environment and scientific boundaries

Use the existing separate `.venv-backend`, 64-bit CPython **3.11.7**, Node
**26.13.0**, npm **11.20.0**, nine original ML pins, application constraints and
unchanged frontend lock. The historical Windows lock is preserved rather than
silently treated as a universal application lock. Bootstrap verifies trusted
artifact compatibility and actual package/build identity. See
[Quick Start](QUICK_START.md) for setup modes and exit codes.

Official artifacts, datasets, reports, notebooks, manifests, design references,
specification/roadmap, README and original dependencies are read-only. The APP-10
baseline covers all tracked files plus the previously registered ignored research
inventory: **415 files**. Subsequent permitted test/documentation changes are
listed separately from scientific fingerprints. Before/after manifests and raw
logs are private under `.runtime/verification/app10/`.

The full existing verifier is executed with retraining:

```powershell
.\.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --output .runtime/verification/app10/core-verification.json
```

It checks the loaded artifact and a fresh frozen classifier on 2018/2019/2020:
242,424 + 242,424 + 243,090 = **727,938 observations per model**. It aligns
intersection/date keys and checks raw logits/probabilities, calibrated outputs,
exact ranks, all five TOP-K memberships, metrics and reliability bins at unchanged
`rtol=1e-9`, `atol=1e-10`. Restored frozen calibration is never called a new
calibrator fit. Full notebook/raw-to-report/calibrator reproduction is not run;
its distinct workflow is [documented separately](FULL_RESEARCH_REPRODUCTION.md).

## Automated layers

Run from the root using the application environment:

```powershell
.\.venv-backend\Scripts\python.exe -m pip check
.\.venv-backend\Scripts\python.exe -m pytest -q tests/test_backend_api.py tests/test_backend_boundaries.py
.\.venv-backend\Scripts\python.exe -m pytest -q tests/test_training_jobs.py
.\.venv-backend\Scripts\python.exe -m pytest -q tests/test_application_setup.py
.\.venv-backend\Scripts\python.exe -m pytest -q tests/test_application_verification.py
.\.venv-backend\Scripts\python.exe -m pytest -q
```

The actual compiled build must be prepared before the APP-10 production-asset
tests. If frontend source/test identities changed after the build, rerun
`python scripts/bootstrap.py --skip-data`; rejecting a stale build is intentional.
No assertion is weakened to accept it.

| Area | Existing primary checks |
| --- | --- |
| Dataset/hash/schema/cohort contracts | `test_ottawa_contracts`, `test_ottawa_bootstrap`, `test_ottawa_preparation_integration` |
| Features, inference, calibration, ranking, metrics, contributions | `test_ottawa_computations`, `test_ottawa_research`, core verifier |
| Temporal split/CV, four families, fresh preprocessing | `test_ottawa_training`, `test_training_jobs` |
| Typed API, resource independence, identity/caches/security | `test_backend_api`, `test_backend_boundaries`, `test_model_lab_reports` |
| Real jobs, concurrency, cancellation/timeout/recovery/storage | `test_training_jobs` |
| Bootstrap/build/static/launcher boundaries | `test_application_setup` |
| Actual compiled entries, private research paths, candidate stage confinement | `test_application_verification` (APP-10 gap coverage) |

From `frontend/`:

```text
npm ci
npm run typecheck
npm run lint
npm run test
npm run build
```

Vitest preserves requested/applied settings, dates, K, map/list state, formatting,
controls, errors/loading/empty states, job transitions, stale-response guards and
independent KPI loading. No new repetitive unit tests mirror production code.
The existing 103-test semantic coverage is retained; new gaps are covered by real
production E2E and real compiled-file checks.

## Confirmed production visual fixes

The first production browser pass found two defects that development-only
coverage had not exposed. Both retain their failure evidence privately:

- **New Experiment contrast:** the unlayered global anchor `color: inherit`
  overrode the layered primary-button foreground. The actual anchor was
  `rgb(41,41,39)` on `rgb(54,54,51)`. One scoped default anchor-button rule now
  applies the existing surface foreground. The visual matrix asserts actual
  rendered text/background contrast at every desktop size.
- **Readiness drawer position:** production CSS optimization removed the neutral
  `translate: 0`; the generic centered Dialog translate remained active. At
  1280×720 the drawer top was **−360 px**, making controls unreliable/inaccessible.
  A scoped `translate: none !important` retains the required override in compiled
  CSS. The original checkbox interaction remains, and the visual matrix adds
  actual viewport-bound assertions and checkbox interaction at all three sizes.

The production diff is confined to `frontend/src/styles/index.css`; it changes no
ML computations, component behavior, design palette, layout feature or dependency.
Typecheck/lint/Vitest/build, the original foundation assertions and production
visual/functional checks are repeated on the corrected build. Unsuccessful
development runs are recorded separately from final passing runs.

## Production browser execution

`npm run test:browser` now defaults to compiled UI/API served by
`scripts/run_app.py` on **127.0.0.1:8000**. There is no Vite process in this mode.
`ROAD_RISK_E2E_MODE=development` retains the previous explicit Vite workflow.
The existing scenarios and assertions are reused; fixed development URLs now
follow the actual test origin. Owned supervisors use the existing native process
ownership and stop/recovery policy. Experiment storage stays in an ignored test
subdirectory and never replaces the official model.

Controlled missing/corrupt-resource fixtures reuse a verified compiled UI copy
with the actual API under one origin. They use backend-only startup because their
purpose is partial-readiness/error isolation, not environment installation. They
are explicitly distinct from fresh clean-clone tests, which copy no build or venv.

For uncontaminated latency measurement, execute functional/scientific workloads
before the performance batch. From `frontend/`:

```powershell
npm run test:browser -- foundation.spec.ts model-lab.spec.ts lab-network.spec.ts risk-explorer.spec.ts training.spec.ts integrated.spec.ts application-verification.spec.ts
# After the separate Pytest/core workloads also finish:
$env:ROAD_RISK_E2E_BATCH = "performance"
npm run test:browser -- performance.spec.ts application-performance.spec.ts
Remove-Item Env:ROAD_RISK_E2E_BATCH
```

The two batches retain separate reports/traces; selecting explicit files does not
skip or remove the old performance assertions. A normal full run may also use
`npm run test:browser` with no arguments when the host is otherwise idle.

Existing flows cover both replay dates, all K, pending/applied state, map/list/card
synchronization, search/camera, ignored-abort races, baseline counts, histories,
weather lag/missingness, explanation reconstruction, outcomes opt-in and all CSV
scopes. Model Lab checks exact reports/chart inputs, three periods, probability
kinds, feature/coefficient counts, original bins, comparisons, theoretical random
selection, fixed TOP-20 slices and archive provenance. The held unchanged curve
body test proves visible KPI before release and a correct 2020/raw chart after a
late 2019 response. Real training checks conflict during RUNNING, concurrent
prediction, actual cancellation, durable history/actions and interruption recovery.

`application-verification.spec.ts` adds a production visual matrix for Risk
Explorer and all five Model Lab sections at **1280×720, 1440×900, 1920×1080**.
It captures actual screenshots, checks viewport/page bounds, keyboard focus,
real chart readiness and sampled text-token contrast (foreground/secondary/accent
against the actual background). These samples are not a complete WCAG audit.
Both approved PNGs are viewed directly; their illustrative values/models/points
are never scientific expectations. Manual comparisons are recorded in the audit.

## Performance interpretation

Keep APP-06's original two-of-six over-200-ms limitation and APP-09's four-of-six
over-200-ms samples. Functional K correctness is independent of latency acceptance.
The new trace-free test uses 1440×900, all **666 DOM ranking rows**, warm resources
and three full cycles of K=5/10/20/50/100/20, both idle and during a genuine
bounded RF fit. It records each UI/HTTP sample, median, maximum and exceedance count.
Scores/ranks/identity must stay unchanged, with zero inference POSTs for K.

It also measures response versus consistent-UI inference time, cached details,
selection response, frame intervals during keyboard map pan and owned-server
startup across new processes. Startup means the private owned readiness signal
plus health, not bootstrap or the cold lazy dataset audit. Actual model fitting
remains active during concurrent replay; cancellation and zero-active recovery
use the existing worker policy. Do not select only the fastest samples, infer a
hard FPS/SLA from one headless run or promote a failed latency target to PASSED.

## Clean clone and failure matrix

`integrated.spec.ts` uses a new source-only local Git clone of the current baseline
plus an explicit allowlist of candidate changes. `scripts/verify_candidate.py
--stage app10` records its exact tree/source identities and refuses existing,
cross-stage or protected destination paths. No ready environment, node_modules,
dist, runtime, datasets, geography, references or history are copied into scenario A.

A performs actual installation/build, runs the launcher and checks partial UI/
aggregate analytics without acquisition/fit. B uses documented exact-hash local
raw import, reconstructs all five tables and imports verified geography. It does
not import detailed references; official reproduction honestly uses the existing
verified artifact/report fallback. Separate original-workspace oracles check
HTTP rows. Repeat bootstrap must reuse valid work and preserve results. C retains
a controlled foreign listener, rejects occupied-port startup, uses another port,
stops owned workers on normal shutdown/supervisor failure and verifies restart
history without phantom jobs. Ctrl+C is checked separately on an owned terminal.

Fresh external raw acquisition is not claimed unless performed and independently
recorded. Live basemap requests and deliberate blocked-provider fallback are
reported separately. Missing data/model/geography/reports/curves, damaged hashes,
invalid requests, stale identity, backend outage/Retry, empty history, failed jobs,
partial builds and path/storage failures retain structured actionable errors.
Only safe isolated fixtures are corrupted; original research remains unchanged.

When the external provider blocks this host, `ROAD_RISK_BASEMAP_TEST_MODE=fixture`
is an explicit dependency-isolation run. The browser receives a labelled neutral
style with no external tiles; all 666 real local WGS84 points, predictions, reports
and training data remain genuine. Reports/trace directories include `fixture`
versus `live`, and clean-clone evidence records the mode. This is **not** a successful
live-map test, a provider acquisition or a comparable live-map latency certification.
The original live assertions remain unchanged. The separate blocked-basemap case
still aborts the provider and checks the actual warning/fallback behavior. A fixture
pass cannot erase live failures or promote performance acceptance to PASSED.

The first APP-10 production run after the CSS fixes recorded **11 passed, 5 failed,
7 skipped**: package-index TLS failure, live-provider failures and a new benchmark
timeout prevented a complete nominal run. These outcomes remain in private evidence.
The benchmark now journals actual stages, bounds the optional frame probe and uses
independent bounded job cleanup so a timed-out Playwright request context cannot
replace the original failure with a cancellation error. No latency assertion or
scientific tolerance is relaxed.

The first dependency-isolated full run recorded **16 passed, 3 failed, 4 skipped**.
Its traces identified three harness issues rather than a new scientific mismatch:
the next layout's startup window included a request from the previous Model Lab
document; the synchronous external reference oracle blocked Playwright routing
while real UI requests reached their 20-second timeout; and the outage assertion
expected Vite's 502 instead of the production listener's actual connection refusal.
The corrections start a fresh document before the startup window, await the same
independent Python oracle asynchronously, and allow only the observed owned-health
connection refusal plus the required stale-prediction 404. Original source checks,
reference assertions, client timeouts and numerical tolerances stay unchanged.
Fixture performance metadata now explicitly identifies the neutral map. Separate
correction reports preserve the earlier failed/skipped outcomes; final results
are recorded in the audit rather than presented as one uninterrupted green run.
The final correction run passed **16/16**, with zero failures, skips or flaky
retries. Together with the seven unaffected successful scenarios from the first
fixture run, all **23 distinct fixture scenarios** have a latest passing result.
This does not turn the initial live 11/5/7 or fixture 16/3/4 outcomes into a single
green run, and does not resolve current live-provider or macOS blockers.

## Observed Windows measurements

The new production benchmark uses a neutral basemap fixture because the live
style request returned HTTP 403. These are local UI/inference measurements, not
successful external-map certification. Trace-free, 1440×900, all 666 ranking rows:

| Operation | Observed result | Interpretation |
| --- | --- | --- |
| Daily inference | 1,499 ms trigger-to-response; 1,745 ms consistent UI | Warm sample meets 2 s |
| Concurrent inference | 1,542 ms consistent UI while real RF fit remains RUNNING | Responsiveness confirmed on this host |
| Cached details | 11 ms | Sample meets 200 ms |
| Map point selection | 80.2 ms | Real local points; neutral background |
| TOP-K idle, 18 samples | Median 301.9 ms; maximum 491.1 ms; 16/18 over 200 ms | PARTIAL |
| TOP-K during real fit, 18 samples | Median 256.9 ms; maximum 501.0 ms; 17/18 over 200 ms | PARTIAL |
| Prepared server starts | 13,882; 8,936; 8,933; 6,217 ms | First start exceeds 10 s; three following restarts meet it |

All recorded TOP-K UI samples and startup conditions are retained in the audit;
the correction rerun additionally retains separate HTTP samples. The second run
measured 695/890 ms response/UI inference, 915 ms concurrent UI inference, 6.9 ms
cached details and 80 ms local-map selection. Its idle TOP-K median/max was
212.75/374 ms (10/18 over 200 ms); during fit, 151.1/223.1 ms (1/18 over). Four
server starts were 3,095/3,812/4,111/3,826 ms. Both runs remain visible; faster
samples do not erase earlier exceedances. A headless frame probe completed 90 intervals (maximum 66.7 ms); this is not
a general smooth-map guarantee or a substitute for a real live-tile interaction.
The correction run's idle samples overlapped a 12.997-second, three-case compiled-
asset Pytest check (07:57:40–07:57:53 UTC). Its real-fit samples began afterward.
The original private benchmark condition string was too broad for that rerun;
the audit explicitly annotates this overlap. The first otherwise-idle fixture
series remains the primary comparison. The repeat frame-probe maximum was 83.3 ms.
No TOP-K optimization was attempted and no scores, rankings, cohort or mandatory
function was removed to alter the measurements.

For KPI independence, the normal 2019/calibrated response body was **13,986,845
bytes**, transfer size **13,987,145 bytes** in Chromium. Cold KPI/chart appeared at
14,999.4/20,418.5 ms; warm at 563.1/1,607.4 ms. A separate controlled-delay capture
records real KPI visible at 503.6 ms while the unchanged curve body was still held;
after selecting 2020/raw and releasing late 2019, the graph remained 2020/raw with
the exact API inputs and original calibrated-probability bins. This is measured
evidence of independence, not a universal cold-start/chart latency promise.

An additional real terminal check delivered Ctrl+C only to the owned launcher
while RF was at `FIT_CUSTOM_CLASSIFIER`. Both recorded worker processes and its
listener disappeared. Restart retained the job as `FAILED/BACKEND_SHUTDOWN`, with
`active_id=null`; the owned `--stop` then exited successfully. The PowerShell
terminal wrapper reported exit 1 after the interrupt; it is recorded separately
from application recovery rather than represented as a clean zero-exit run.

## Observed isolated clone result

The corrected Windows source-only candidate passes A/B/C. Fresh application
installation/build took **347,607 ms** and returned documented exit **2** for
installed/partial data readiness. Scenario A's owned server startup was **8,609
ms**. Local preparation took **59,263 ms**, with **16 exact-hash local raw
imports**, five exact reconstructions, verified local geography and **zero raw
network downloads**. Original detailed references were not copied.

Both 2019-01-02 and 2020-02-29 HTTP results match 666 registered external-oracle
rows each (maximum raw-logit difference 4.440892098500626e-16; exact ranks/all K).
The separate fresh reproduction took **70,199 ms**, verifying **727,938** rows
against the verified original artifact/aggregate-report fallback, with **zero
registered reference rows** in that clone. No direct reference comparison is
claimed for its missing files.

Repeat bootstrap took **23,617 ms** and reused environment, frontend dependencies
and compiled build, with **no data events**; completed history survived restart.
The controlled foreign occupied-port listener remained alive. Owned shutdown and
supervisor-crash recovery retained `FAILED/BACKEND_SHUTDOWN` and
`FAILED/BACKEND_INTERRUPTED` respectively, with no remaining owned workers or
false completion; a subsequent genuine job completed. These recovery-plus-restart
measurements were **9,254 ms** and **22,431 ms** (the latter includes a fresh job),
not pure process-termination latency. The candidate tree/source identities and
later documentation-only differences are itemized in the audit.
The candidate retains its exact exported tracked-file byte manifest. Standard
Git autocrlf causes 184 engineering-text checkout files to differ only in CRLF/LF
from the original workspace. Registered Ottawa configs/artifacts/reports and
original ML pin files are separately compared as exact bytes under `.gitattributes`;
no line-ending normalization is used to waive scientific fingerprint checks.

Final original-workspace comparison: **397/415 baseline files unchanged**, with
18 explicitly reviewed test/harness/documentation/CSS changes; **245 critical
scientific/dependency/specification/design files are byte-identical**. New APP-10
files are outside that baseline. Detailed manifests remain private; the public
audit retains manifest digests, exceptions and critical before/after hashes.

## APP-10 continuation — measured TOP-K work

Before changes, all 18 modified and five new initial APP-10 files were copied
byte-for-byte into an ignored continuation backup with a binary Git patch,
manifest and a fresh 415-file local inventory. Earlier evidence was preserved.
The continuation adds no separate acquisition/reconstruction command or fresh
clone setup, and does not repeat the standalone scientific verifier: ML code,
environment, registered inputs and reference identities remain unchanged. The
required full Pytest still includes its existing preparation/integrity/training
integration checks and reuses valid prepared data through the existing recipe
checks. Current regression commands/results are added separately to the audit.

The historical 301.9 ms idle median **did not reproduce before any new fix**.
An otherwise-idle production-launcher run at 1440×900, all 666 DOM rows, warm
resources and trace off measured 18 samples: median **101.25 ms**, maximum
**129.3 ms**, **0/18** over 200 ms. This improvement predates the code change;
it must not be attributed to that change or used to erase the old measurements.

A separate CDP/CPU diagnostic captured six actual K updates:

| Stage | Observed diagnostic cost |
| --- | --- |
| HTTP request/response | 31.2–35.3 ms |
| JSON consumption/parsing | 0.8–1.2 ms |
| JSON ready → applied DOM commit | 4.3–5.9 ms; validation/state/React combined |
| Applied DOM → rendered map/selection marker | 34.7–44.2 ms |
| Full click → rendered map marker | 74.4–85.5 ms |
| Ranking component render body | 3.255 ms inclusive sampled CPU over six K updates, with all 666 rows retained |
| Details component render body | 10.98 ms inclusive sampled CPU over the same diagnostic interval |
| Map feature-state updates | 190 calls, 0.6 ms total synchronous JavaScript; zero GeoJSON uploads |

CPU sampling approximates component render bodies; it is not an exact React
commit/paint duration. The DOM and actual MapLibre render markers measure
completion separately. The selected card's applied K updates in the same DOM
commit as the applied prediction. A private wrapper of the unchanged FastAPI
factory additionally measured backend processing with Server-Timing/cProfile:
47.6–79.0 ms including instrumentation; 77 path/stat checks per K, with most
identity-check CPU in path resolution, plus record conversion/validation.
These instrumented numbers are not substituted for ordinary HTTP latency.
Integrity checks and backend contracts were not weakened or changed.

The confirmed avoidable work was **one extra raw-details request for every K**:
six requests taking 44.8–53.7 ms each, despite the card already using the applied
ranking for scores/ranks/selection. The raw loader depended on K, causing redundant
resource updates (49 React commits in the diagnostic interval). The minimal fix
keeps that loader stable for the applied/selected identity and reads the latest
applied K when a genuine load/retry starts. Identity, selected ID, readiness and
geography changes still revalidate raw features. Existing cancellation/generation
guards remain; obsolete returned ranking fields are still discarded.

Two new unit checks verify K-only reuse, current selection/ranking updates,
current K on a new selection, and an in-flight raw response spanning a K change.
The real delayed-response E2E now delays a genuinely new selection instead of
expecting the eliminated redundant request; it retains all stale raw/history/
explanation/outcome checks and adds an assertion of zero K-only raw fetches.
No list virtualization, cohort reduction, score calculation, provider/configuration
change or new product feature was introduced.

Live provider access also recovered naturally. A normal browser, without route
fulfilment, custom headers, proxy or identity changes, received **13/13 external
HTTP 200** responses for the approved style, TileJSON, sprites, fonts and viewport
tiles. Actual Ottawa roads, the verified local points, all five K and CSV worked
without map warning or console errors. A live 18-sample pre-fix run measured
90.25/125.8 ms median/maximum, with zero exceedances. Earlier HTTP 403 remains
historical evidence, not a current response. Two diagnostic polls initially
failed because they waited for a warning element that had already disappeared;
their screenshots/network evidence show a loaded live map. The corrected probe
passed. Deterministic blocked-provider fallback remains a separate test, and no
basemap SLA or redistribution permission is inferred.

Only the existing local Windows execution host is exposed by available project
connections. No authorized real Apple Silicon host is available; AC-21 remains
NOT_VERIFIED. No dataset/artifact/credential transfer or new infrastructure occurs.

### Continuation final results

Final production-source checks passed: **242 Pytest**, **105 Vitest**, pip check,
typecheck, lint and build. The new unit fixture's initial two missing-provider
failures and the two live diagnostic polling failures are recorded separately;
their corrected checks passed. The current live browser batches passed **18/18
functional** and **2/2 performance scenarios**, with zero failed/skipped/flaky.
The performance tests record latency rather than treating every successful test
as a met latency target. No single current 23/23 run is claimed: the prior three
source-only clone scenarios remain explicitly scoped to their earlier candidate.
Current actual launcher/static/security and controlled missing/generated layouts
are checked; unchanged bootstrap/backend/data inputs were not reconstructed in a
new candidate just to repeat that evidence.

| Trace-free series, 1440×900/all 666 rows | Median / maximum | Over 200 ms |
| --- | --- | --- |
| Paired pre-fix neutral, 18 samples | 101.25 / 129.3 ms | 0/18 |
| Paired post-fix neutral, same clock/markers, 18 samples | 103.65 / 124.6 ms | 0/18 |
| Post-fix original benchmark, real live map, 18 idle samples | 173.1 / 291.8 ms | 7/18 |
| Post-fix original benchmark, live map during actual RF fit, 18 samples | 230.05 / 278.2 ms | 14/18 |

All individual samples, including the slower middle-cycle samples, remain in the
audit. **TOP-K acceptance remains PARTIAL.** The paired neutral run shows no
meaningful UI latency improvement; the confirmed fix reduces redundant work, not
all end-to-end delay. Post-fix CDP diagnostics show zero raw-details fetches per
six K updates, versus six before; React commits fall from 49 to 34 in those
diagnostic intervals. Incremental map behavior remains 190 feature-state calls
and zero GeoJSON uploads. These are diagnostic counts under different basemap
conditions, not a causal explanation for the original historical 301.9 ms median.

The post-fix live profile records HTTP 30.1–59.2 ms, JSON 0.7–1.1 ms, JSON-ready
to applied DOM 4.4–7.6 ms and applied DOM to rendered map marker 58.9–88.2 ms.
A separate unchanged-factory Server-Timing wrapper without cProfile measures
backend processing median **31.865 ms**, maximum **43.134 ms** over 18 requests,
including response serialization and excluding wire transfer. The largest
remaining primary interval is HTTP completion to coherent rendered map marker,
which includes validation, React, rendering and event-loop scheduling. The worst
primary samples did not reproduce under the profiler. An additional diagnostic
with the original role-lookups also stayed below 200 ms, so neither the 666-row
render body nor one specific locator/GPU operation is claimed as the sole cause.
No speculative broader refactor or weakened integrity check was introduced.

Other live measurements: response/consistent-UI inference **436/648 ms**, real
concurrent-fit inference UI **1,130 ms**, cached details **6.6 ms**, map selection
**164.7 ms**; prepared startup samples **2,950/3,482/4,018/3,004 ms**. Live map
availability and deterministic fallback are separately confirmed. All 245
critical scientific/dependency/design/spec files remain byte-identical; the
415-file inventory has **396 unchanged** and **19 reviewed engineering changes**,
with six new APP-10 files outside the baseline. The original 727,938-row-per-model
scientific equivalence evidence remains valid.

APP-10 stays **BLOCKED**: actual macOS/Apple Silicon is unavailable and the full
TOP-K target is unmet. AC-06 passes the current Windows live/fallback checks;
AC-18/19/22 remain PARTIAL overall and AC-21 NOT_VERIFIED. No APP-10 commit/push is
made under the user's blocked-stage delivery condition. APP-11 has not started.

## Bounded TOP-K follow-up — 2026-12-11

This follow-up preserves all 25 starting changes (19 modified, six new) and the
previous evidence. The binary diff, source copies, starting inventory, temporary
diagnostic sources and reports are private in
`.runtime/verification/app10/continuation-1797004432686813200/`.
No additional production fix was justified. The previous raw-details loader fix
is retained; all six temporarily instrumented source files were restored to their
exact starting bytes and both temporary diagnostic files were removed.

The **single uninstrumented original production benchmark** uses the unchanged
click-to-rendered-generation endpoint, real live Positron, 1440×900, all 666 rows,
warm resources and trace off. Each row contains three complete
5/10/20/50/100/20 cycles. The actual RF1000 fit was RUNNING, and its durable worker
event remained `FIT_CUSTOM_CLASSIFIER` until confirmed cancellation.

| Original live benchmark | UI median / maximum | Over 200 ms | HTTP median / maximum |
| --- | --- | --- | --- |
| Current uninstrumented idle | 131.55 / 160.5 ms | 0/18 | 45.35 / 66.8 ms |
| Current uninstrumented active fit | 195.6 / 251.7 ms | 7/18 | 53.45 / 83.1 ms |
| Previous continuation idle, retained | 173.1 / 291.8 ms | 7/18 | Recorded in prior audit |
| Previous continuation fit, retained | 230.05 / 278.2 ms | 14/18 | Recorded in prior audit |

All individual samples are in `topk_followup.baseline` in the audit. The improved
idle series happened before any instrumentation or source change; it is not an
optimization result. **Performance remains PARTIAL.** No post-fix acceptance
series exists because no new fix was made, and no benchmark was repeated merely
to obtain favorable samples. The same final source produced this baseline.

One bounded diagnostic series uses opt-in `performance.now()` marks, at most 64
transactions per case and four occurrences per phase. It records no per-marker
marks, console output or disk writes in the hot path. Tokens bind request, K,
applied identity and map generation. The matching render consumes an advanced
cohort feature-state revision with no pending changes; no K change uploads
GeoJSON. The original acceptance endpoint is unchanged. This establishes the
relevant submitted draw, not an arbitrary render/idle/rAF event; an independent
GPU/compositor presentation timestamp was not captured. Screenshots and final
functional checks confirm the actual visible result separately.

| Normal live diagnostic interval | Idle median / maximum | Active-fit median / maximum |
| --- | --- | --- |
| ResourceTiming responseEnd → accepted result | 2.3 / 4.5 ms | 2.0 / 4.3 ms |
| Accepted state → applied/list/card React commit | 5.7 / 7.8 ms | 4.3 / 7.0 ms |
| React commit → map effect | 1.5 / 10.5 ms | 5.8 / 7.5 ms |
| Map update end → draw-command start | 9.75 / 16.1 ms | 10.5 / 15.3 ms |
| Draw-command submission | 1.1 / 4.3 ms | 1.05 / 2.7 ms |
| Matching render → marker React commit | 65.35 / 83.6 ms | 67.25 / 73.7 ms |

These are separate interval distributions, not additive median components.
HTTP transfer, response-body reading/JSON parsing, validation, list/card commits,
feature-state calls, style/source/placement/cohort preparation and marker commits
are retained individually in the audit. The previous separate backend-only
measurement (31.865 ms median, 43.134 ms maximum over 18 requests, including
serialization but excluding wire transfer) remains historical evidence; it was
not remeasured or combined with this frontend clock.

Two specific hypotheses were tested. Installed MapLibre 6.21.0 does invalidate
the whole style after each unchanged paint setter. Skipping those two calls
removes the style evaluation, but its normal cost is only 0.2 ms median/0.3 ms
maximum. Interleaved normal/skipped UI medians are 135.25/140.05 ms idle and
131.2/128.2 ms during fit. That is not a consistent end-to-end benefit.

The long post-render interval then justified **one additional diagnostic series**
around `recordView` and its visible-feature query. The normal live query costs
2.05 ms median/3.1 ms maximum idle and 2.4/3.9 ms during fit; the entire callback
stays at or below 4 ms. Temporarily skipping it yields normal/skipped UI medians
136.95/154.4 ms idle and 132.9/110.05 ms during fit. The inconsistent result and
small saved CPU time do not establish it as the primary cause. Both diagnostic
controls were removed. All 666 rows, selected ID, camera, exact scores/ranks/K,
zero new inference and zero redundant raw-details requests were checked.

Instrumentation changes the observed conditions: normal live diagnostic median
is 146 ms idle versus 131.55 ms without instrumentation (+14.45 ms), while fit is
131.4 versus 195.6 ms (−64.2 ms). The diagnostic includes live/neutral contexts,
layout marks and coarse wrappers; host scheduling and fit timing also vary.
These differences are **not an isolated CPU overhead estimate**. The slow tail
does not reproduce, so passing diagnostic samples do not certify acceptance.
The remaining delay is bounded to after the matching render and before the
marker React commit; CPU scheduling, browser layout/compositing and GPU
presentation are not individually attributed. Neutral controls are not live-map
acceptance evidence.

After restoration: typecheck, lint, **105/105 Vitest**, production build and build
identity, and pip check pass. **Four of four targeted production Playwright
scenarios pass**, zero failed/skipped/flaky: both reference-aligned replay dates,
all K/map/list/card/navigation, details/history/explanation/outcomes/CSV, stale
responses and separate blocked-provider fallback. The original benchmark and
each of the two private diagnostic scenarios pass separately (one each). They
are not a new whole-suite 23/23 claim. The previous 242 Pytest, 18 live functional
and two performance scenarios retain their actual source scope. No backend/ML,
scientific inputs, dependency versions or existing test sources changed in this
follow-up, so no expensive scientific/clone reconstruction was repeated.

The approved live provider worked in these real browser runs, with actual roads
and local points; the previous 13/13 HTTP 200 restoration evidence remains.
Fallback is a separate controlled failure test. All 245 critical files remain
byte-identical and the 415-file inventory still has 396 unchanged/19 reviewed
engineering changes. Only the three requested documentation files differ from
the follow-up's starting source snapshot.

Next specific investigation: capture a bounded browser scheduler/compositor
timeline around the first real >200 ms K sample on the uninstrumented final
source. Correlate the existing click/response/current-generation endpoint with
long main-thread tasks, style/layout, React callback scheduling and actual frame
presentation before choosing a fix. Avoid layout-effect diagnostics in that
capture. Do not select only fast samples.

APP-10 remains **BLOCKED**, TOP-K **PARTIAL**, AC-21 **NOT_VERIFIED**, and overall
AC-18/19/22 **PARTIAL**. No Mac environment became available. No commit/push is
performed under the explicit follow-up prohibition; APP-11 is not started.

## Single Chromium trace — inconclusive for the over-target tail

The next authorized investigation performed **one actual trace capture**, with
production source/build unchanged. All 19 modified/six new starting files were
backed up first. The harness/config, binary diff, source backup, full trace and
offline analysis are ignored private evidence under
`.runtime/verification/app10/continuation-1797007887493692300/`.
No React hooks/marks, per-marker wrappers, CPU sampling or in-capture screenshots
were added. One test-level User Timing anchor aligns the trace and existing
`performance.now()` clock. The original `setK`/click-to-rendered-K endpoint and
three 5/10/20/50/100/20 cycles are unchanged.

A preparatory harness run failed before any trace or fit: Chromium's category
enumeration returned an empty list. Its failed report/error context are retained
separately. Explicit standard category filters then enabled the single capture;
this is not a second diagnostic series. Final capture harness: **1 passed**,
zero failed/skipped/flaky. Preparatory run: **1 failed**, not hidden or counted as
an application failure. No successful whole-suite rerun is claimed.

Actual Chromium **159.0.8154.6**, real integrated localhost production origin,
live Positron, 1440×900, 666 rows, warm resources and one actual RF1000 fit were
used. `FIT_CUSTOM_CLASSIFIER`/RUNNING was checked before and after the samples;
the durable worker event remained at that stage until confirmed CANCELLED.
The native thread limits remain one. The capture ended after the three cycles,
**4.688 s** from start acknowledgement to `tracingComplete`, within the 20 s limit.
It uses a 32 MiB bounded continuous buffer, no system tracing or sampling, and
the ten categories listed in `chromium_trace` in the audit. The 23,880,999-byte
JSON has 109,428 events and reports **no data loss**. Private raw trace SHA-256
and bounded-buffer usage are recorded; no raw trace is published.

| Actual active-fit series | UI median / maximum | Over 200 ms | HTTP median / maximum |
| --- | --- | --- | --- |
| Previous uninstrumented baseline | 195.6 / 251.7 ms | 7/18 | 53.45 / 83.1 ms |
| Single traced series | 127.15 / 137 ms | 0/18 | 38.6 / 46 ms |

All 18 traced measurements remain in the audit. The observed median difference
is **−68.45 ms** (about −35%); it is not negative tracing overhead or a speedup.
Run-to-run/host conditions and tracing perturbation are not separated. No real
>200 ms sample reproduced, so there is no traced slow group to compare against
normal samples. For description only, the lower/upper six normal samples have
UI medians 112.1/132.7 ms, HTTP 38.6/41.75 ms and command waits 53.032/56.297 ms.
Those groups are not acceptance failures, and their association proves no cause
for the missing slow tail.

The trace does add a bounded observation about the normal post-map interval:

| Renderer interval, all 18 samples | Median | Maximum |
| --- | --- | --- |
| Largest main-thread task, wall time | 63.150 ms | 72.879 ms |
| Same task, thread CPU time | 9.109 ms | 14.503 ms |
| `GLES2::ReadPixels` | 55.331 ms | 62.359 ms |
| Nested `ImplementationBase::WaitForCmd` | 54.797 ms | 61.614 ms |
| Risk-map asset RAF callback | 4.378 ms | 6.826 ms |
| That callback end → original rendered-K DOM endpoint | 62.635 ms | 68.243 ms |
| Command wait end → original DOM endpoint | 6.729 ms | 8.545 ms |

All 18 windows contain the post-callback command wait. Sixteen contain a
main-thread task longer than 50 ms. In the longest task, the chain is
`ProxyMain::BeginMainFrame` → `LayerTreeHost::DoUpdateLayers` →
`GLES2::ReadPixels` → `WaitForCmd`/`Finish`/`WaitForGetOffset`. It holds the
renderer thread while using little local CPU. The matching GPU-process window
also contains a long `WebGL`/command-buffer flush with little thread CPU. This
locates a synchronous browser command wait in these normal samples; it is not
proof of a removable application operation, hardware/software rendering choice,
driver defect, or fit-induced CPU contention. JavaScript FunctionCall union is
14.526 ms median/16.907 ms maximum per UI window (including test execution);
style/layout is 3.831/5.926 ms, and the maximum GC event inside a UI window is
2.043 ms. These nested distributions must not be added together as CPU totals.

Compositor submit/receive/draw/swap/presentation stages are present. Paired
submit-to-presentation stage spans have 4.477 ms median/23.777 ms maximum, but
are general frame reporters, not independent labels of a specific TOP-K marker
generation. The trace has no marker-specific pixel verification; a first
`DrawFrame`, RAF or presentation event cannot replace the original endpoint.
The actual final screenshot separately confirms real roads/markers and the
selected card. No exact visible-marker presentation latency is invented.
Likewise, Chrome thread wall/CPU time does not include Windows kernel scheduling
or Python worker CPU timelines; waiting versus GPU/driver/OS competition cannot
be causally separated here.

**Result: INCONCLUSIVE for the over-200 ms tail.** No production fix or new
untraced control benchmark is justified. The trace was not repeated. The one
capture still checks all 666 rows, all five K, unchanged ID/scores/ranks/exact
membership, map/card K, selected viewport, zero inference POSTs and zero
redundant raw-details requests. The active fit was cancelled and owned
services stopped. Existing 105 Vitest/four targeted browser and earlier full
backend/scientific evidence remain valid for identical production source; those
suites were not rerun without a code change. Build identity and protected hashes
were rechecked. Only the three requested documentation files changed.

APP-10 stays BLOCKED, TOP-K PARTIAL, AC-21 NOT_VERIFIED (no real Mac arm64), and
overall AC-18/19/22 PARTIAL. No commit/push or APP-11. The bounded investigation
ends with this evidence, without proposing another repetition of the same trace.

## Required follow-up on a real Mac

No emulation, WSL, Docker, mocked POSIX run or code inspection replaces macOS.
Obtain an authorized real macOS arm64 host, record OS/CPU/browser and install the
exact prerequisite toolchain. In a separate clone with legally supplied originals:

```sh
uname -m
sw_vers
python3.11 --version  # must be 3.11.7, arm64
node --version       # 26.13.0
npm --version        # 11.20.0
python3.11 scripts/bootstrap.py --allow-unverified-platform --skip-data --dev
python3.11 scripts/bootstrap.py --allow-unverified-platform --local-data "/path/to/verified research checkout" --dev
.venv-backend/bin/python -m pip check
.venv-backend/bin/python scripts/verify_ottawa_core.py --output .runtime/verification/app10/macos-core.json
.venv-backend/bin/python -m pytest -q
python3.11 scripts/run_app.py --no-browser
```

Record any wheel/artifact/numerical incompatibility without changing pins or
tolerances. Test real inference, official and four-family training/CV, cancellation,
Ctrl+C/stop/crash recovery and durable history. The current browser process fixtures
still contain Windows interpreter paths/PowerShell ownership instrumentation;
port and validate that instrumentation on the actual Mac before treating its
`npm run test:browser` run as meaningful platform evidence. A failed Mac prerequisite
or harness command is a blocker to investigate, not a reason to report a platform
PASS. Run frontend checks and all real-browser/clean-clone/visual/performance
scenarios there, saving platform-specific private evidence separately.

Publication/redistribution and ECCC/layer-specific obligations remain open.
Contemporary geometry does not establish historical continuity. Ignored snapshots,
geography and detailed references are absent after clone. Fixed cohort/historical
traffic, single weather station, reporting delays, calibration drift, selection
concentration and unverified geographic generalization/causality remain limitations.
Large lazy chunks and the Starlette/HTTPX warning are not silently removed.
