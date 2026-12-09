# Model Lab analytics — APP-07

Model Lab presents completed Ottawa research as read-only analytics. It does not
train, tune, recalibrate, repair inputs or manage user experiments. The approved
PNG supplies composition only; all displayed values come from the verified API
and reports. [API](BACKEND_API.md), [architecture](ARCHITECTURE.md),
[status](IMPLEMENTATION_STATUS.md), [verification](audit/app07_verification.json).

## Start and navigation

Use the existing separate `.venv-backend`, Node 26.13.0/npm 11.20.0 and unchanged
frontend lockfile. No new dependency or chart library is installed.

```powershell
# Repository root
.\.venv-backend\Scripts\python.exe -m backend
# Another terminal, from frontend/
npm ci
npm run dev
```

Open `http://127.0.0.1:5173/#model-lab/overview`. Existing hash routes also expose
`experiments`, `features`, `calibration` and `validation`. Both workspace subtrees
retain mounted state; hidden Model Lab releases pending resource subscriptions
and makes no analytical requests. Returning to Risk Explorer retains its actual
map instance/camera, applied prediction, selected ID, K and outcomes state.

## Views and scientific semantics

- **Overview:** actual frozen LR metadata, artifact integrity distinct from load
  state, calibrated scorecard KPI, PR/reliability curves, signed leading raw
  coefficients, period-appropriate model comparison and archive preview.
- **Features:** all 20 original inputs in registry order with descriptions,
  groups, units, preprocessing, temporal rules and original 2017/2019/2020
  missingness fields; all 37 transformed coefficients/odds ratios and sign/group
  filters; saved 2019/2020 group contributions in logit units.
- **Calibration:** period and Raw/Calibrated controls, original reliability bins,
  actual probability metrics and temporal calibration drift. The 2020
  overprediction is explicit; it is not interpreted causally.
- **Validation:** warm-up/training/development/holdout protocol, actual expanding
  window rules and saved four-family CV results, PR/ROC, temporal comparisons,
  all five K values, historical baseline, theoretical random expectation and the
  existing notebook-27 diagnostic dimensions.
- **Experiments:** official source-ordered archive records only. Source-file/row
  provenance is not a fabricated run ID. Unrecorded feature count, identifier,
  dates or status are N/A. Rows include repeated evaluations and metric records;
  their count is not a count of unique model-training experiments.

Default evaluation is 2019 Independent Test. 2018 is Development / Calibration;
2020 is Stress Test. The four main KPI are Average Precision (AP), Micro
Recall@20, Brier Score and ROC-AUC. Additional calibrated metrics retain AP Lift,
Precision@20, Macro Recall@20, Log Loss, prevalence, mean probability, calibration
bias/E/O and observation/positive counts. AP is not PR-AUC and micro recall is not
macro recall. Counts are not interpreted as probabilities.

The 2018 comparison contains the six actually researched LR/HGB/RF/DT/Historical/
Dummy records. Holdout comparisons use only reported raw/calibrated LR,
HistoricalRisk_365d and Constant_Training_Prior rows. They add no RF/DT/HGB
holdout results. The constant prior and the development DummyClassifier are
distinct. Historical count scores retain null probability metrics. No claim of
statistically established LR superiority is made.

## API and source mapping

| Resource | API | Verified report / semantics |
| --- | --- | --- |
| Metadata/readiness | `/models`, `/status` | Frozen 20/37-feature LR, training/calibration years; READY artifact hash does not imply LOADED |
| Calibrated KPI | `/evaluation` | `final/final_model_scorecard.csv`, all three small aggregate rows |
| Curves | `/evaluation/curves?period=…&probability_kind=…` | Actual PR/ROC arrays, exact reliability table, provenance/fingerprint |
| Coefficients | `/models/{id}/coefficients` | `error_analysis/final_model_coefficients.csv` |
| Registry | `/features` | `provenance/final_feature_registry.csv` |
| Group contributions | `/evaluation/group-contributions` | `error_analysis/final_model_feature_group_contributions.csv` |
| Development comparison | `/evaluation/comparison` | `final/final_development_model_comparison.csv` |
| Probability metrics / holdout comparisons | `/evaluation/probability-metrics` | `calibration_metrics_2018.csv`, `final_test_metrics_2019.csv`, `stress_test_metrics_2020.csv` |
| Archive | `/evaluation/experiments` | `final/experiment_archive.csv` |
| Protocol/CV/drift | `/evaluation/validation` | Four `*_extended_cv.csv` tables, temporal generalization/bias, `provenance/temporal_data_protocol.csv` |
| TOP-K | `/evaluation/top-k?period=…` | Actual saved official/historical results plus explicitly theoretical random expectation |
| Slices | `/evaluation/errors?period=…&dimension=…` | Fixed allowlisted notebook-27 reports; always evaluation K=20 |

Paths in the table are relative to `/api/v1`. The sole new API route returns the
existing typed `ReportBundle`; validation adds the existing temporal protocol
table to its bundle. Both additions use `Resources.report_table`, the fixed
allowlist, `resource_statuses` and registered SHA-256 checks. No report path is
accepted from the user. Backend analytics/inference/ML calculations are unchanged.
OpenAPI now has 25 paths; `npm run api:generate` regenerates the client schema.

Reliability plots use the returned **reliability table**, with 2018 raw-logit
quantiles and 2019/2020 calibrated-probability quantiles. Raw/Calibrated changes
the displayed mean-probability field, not the original bin membership. The
generic calibration array in the response does not replace those research bins.
PR/ROC inputs retain every API point; no smoothing, downsampling or frontend
metric computation is applied. Calibration axes follow actual data extent;
the perfect-calibration diagonal is a reference line, not new model output.

Raw metric reports do not publish calibration bias/E/O fields. Their UI values
remain N/A, explicitly labelled as unreported; calibrated values come from the
scorecard. Nothing is silently derived in the browser. Display rounding is four
decimals for most metrics/coefficients, two decimal percent for rates, integers
for observation counts; source values remain available in cell titles. Original
reliability values are available without display rounding.

Group contributions retain signed mean, mean absolute per-observation
contribution, SD and within-day ranges. They are not sums of absolute
coefficients. The frozen additive model's shared calendar/weather inputs can
change absolute probabilities without changing within-day ranking when other
inputs stay fixed. Diagnostics are not causal effects. No 2018 group report is
invented. Expanding-fold boundaries cite the existing `temporal_folds` algorithm:
training targets precede July/September/November 1, validation prediction starts
on those dates, and validation targets precede the following September/November/
January 1. This is training-year CV, separate from independent evaluation.

All diagnostic dimensions preserve source segments, metrics, observations,
periods and limitations. Selection concentration includes captured/missed
positives and intersection shares. Reports remain **Fixed TOP-20 Analysis** when
the separate TOP-K evaluation control changes. K selects existing rows and makes
no prediction POST, training request or new metric calculation.

## Request lifecycle and lazy loading

`features/lab/use-lab.ts` owns each resource independently. The small scorecard
request starts first; curves start after its success **or failure**, giving KPI
priority over the existing backend resource lock. KPI never waits for a curve
promise. Metadata, coefficients, charts, archive, comparisons and diagnostics
have separate loading/error/retry boundaries; no screen-wide Promise.all gates
their rendering.

Only the active section's resources are requested. Curves use the active period
and probability kind, never all variants in advance. One response feeds PR/ROC/
reliability views as needed. Features/archive screens do not request curves.
Plotly rendering and its existing basic distribution are lazy local imports;
APP-06 and APP-07 share the same vendor chunk without another chart library.

The session cache deduplicates subscribers and retains at most two large curve
responses and twelve lightweight resources, with a 60-second lifetime. Keys bind
resource, period/kind and readiness/model refresh identity. Verified payloads
carry source fingerprints into rendered chart identities. Orphan requests are
aborted; errors are removed rather than permanently cached. Readiness refresh/
failure invalidates the cache. Period/kind changes synchronously hide old-key
values. AbortController and subscription generation/ownership checks reject late
responses even if the transport ignores cancellation. Plotly updates and cleanup
are serialized and guarded by render ownership, preventing an old render from
claiming a newly labelled graph.

Missing raw/processed data or artifact does not gate aggregate report requests.
Curves show actual `verified_reference_predictions` or
`inference_on_verified_prepared_features` provenance. If both prerequisites are
absent, chart errors remain independent of available KPI. No acquisition,
preparation, training or repair is initiated. Cold readiness and curve/body/render
timings are recorded separately; no unmeasured latency target is promised.

## Verification and boundaries

Run the existing frontend commands from `frontend/`: `npm ci`,
`npm run typecheck`, `npm run lint`, `npm run test`, `npm run build`,
`npm run test:browser`. Backend checks use `.venv-backend`: `python -m pip check`,
`python -m pytest -q tests/test_backend_api.py tests/test_backend_boundaries.py`
and `python -m pytest -q`. The new read-only adapter also has an isolated
missing/hash-mismatch/recovery test with model loading/acquisition/fit forbidden.

Private evidence is under `.runtime/verification/app07/`. Separate
`kpi-before-curves.json` and `kpi-visible-curves-still-pending.png` document KPI
visibility while an unchanged real response remains held. A second JSON/screenshot
documents the selected chart after a late previous-period body is released.
Ordinary cold/warm runs are measured separately from controlled delays and
distinguish HTTP body bytes, transfer bytes, encoded bytes and decoded bytes.
Final actual commands/counts, hashes, screenshots and measurements belong to
[the verification JSON](audit/app07_verification.json).

Nominal map regressions use a test-only live-provider transport with at most two
ECONNRESET retries. Responses remain the real approved provider's original bytes;
HTTP error statuses are not retried or replaced with success. Controlled blocked
basemap tests explicitly omit this transport. Production map code, the original
performance test and its thresholds remain unchanged. This separates external
connection resets from application assertions without fabricating a basemap or
relaxing the normal zero-error/fallback/performance checks.

The APP-06 TOP-K limitation is preserved: two of six trace-free all-666-row UI
updates exceeded 200 ms; performance acceptance remains PARTIAL. No Risk Explorer
performance fix is included here. Only observed Windows/Chromium is verified;
macOS/Apple Silicon and complete clean-clone launch remain unverified. Publication/
redistribution and overall licence review remain open; current geometry does not
prove historical continuity; excluded datasets/geometry/detailed references are
absent after clone. Fixed cohort, historical traffic, one weather station,
unverified reporting delays, calibration drift, selection concentration and
unproven geographic generalization remain research limitations. APP-08 training,
jobs, custom experiments and persistence are not implemented. Stop before APP-08.

## Final verification

APP-07: **VERIFIED**, observed Windows AMD64/Chromium only. Final totals: 90
Vitest, 16 Playwright, 189 full Pytest and 54 targeted backend tests passed;
zero failed/skipped/flaky. npm ci/typecheck/lint/build and pip check passed.
All 74 previous unit tests and ten browser scenarios retain their coverage.
Actual report-table equality, original-bin/curve-input hashes, coefficient bars
and axes, missing resources/generated layouts, ignored-abort transitions and
cross-workspace outcomes/CSV are verified. The read-only adapter does not load
models, acquire data or fit. Full details are in the audit.

| Trace-free condition | Visible KPI | Curve HTTP duration | Rendered PR chart | Curve requests |
| --- | ---: | ---: | ---: | ---: |
| Cold backend report/curve cache | 9.963 s | 4.576 s | 15.726 s | 1 |
| Warm backend cache, fresh browser context | 0.861 s | 0.687 s | 2.872 s | 1 |

2019/calibrated body: **13,986,845 bytes**;
encoded body **13,986,845**,
decoded body **13,986,845**,
transfer **13,987,145 bytes**. These measurements
use 1440×900, actual API arrays and the existing local Plotly bundle, with no
concurrent owned training. They include readiness and browser render costs as
separate measurements, not an asserted latency SLA. The direct cold /status
diagnostic took 16.204 s, independently of curves. Large-body test capture uses a
bounded CDP buffer (128 MiB total/32 MiB resource), without a duplicate HTTP fetch.

The held-response proof and the late-2019/current-2020-raw graph proof have
separate private JSON/screenshots. Actual time stamps establish independence,
not subjective visual timing. Development failures exposed inspector-buffer and
readiness-observation races and shared Plotly axis mutation; resolved checks
retain the original scientific/performance assertions. Basemap provider resets
are separate external observations; the application fallback is verified and
the APP-06 performance limitation remains PARTIAL.
