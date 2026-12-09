# Model Lab Training & Experiments

APP-08 implements local, fixed-protocol training. Verification is complete on observed Windows/Chromium;
the final audit records actual results. APP-09 launcher/release work is excluded.

## Scientific boundary

Official reproduction clones the trusted frozen pipeline, verifies that its
classifier and preprocessing have no fitted state, fits 242,424 observations
(2,470 positives) from 2017, then restores the exact frozen sigmoid slope and
intercept. Calibration is never fitted. Target dates are strictly before
2018-01-01. The 666 prediction-date 2017-12-31 boundary rows are excluded.
Development contains 242,424 observations in 2018.

This is frozen classifier retraining with restored calibration. It is not full
raw-to-report or calibrator reproduction. Results never overwrite official files.
The existing verifier compares aligned ID/date keys, logits, raw/calibrated
probabilities, exact ranks, all five TOP-K memberships, metrics and reliability
bins for 2018/2019/2020 (727,938 observations), using rtol=1e-9 and atol=1e-10.
Present reference files must pass their registered hashes. Missing reference
files use an explicitly labelled comparison to inference of the verified original
artifact plus registered aggregate reports; this is not direct saved-reference
verification. A failed verification produces FAILED, never reproduced success.

Custom models use only the verified extended development dataset. No custom
branch loads 2019/2020 datasets, predictions or targets. Four existing core
families are supported: Logistic Regression, Decision Tree, Random Forest and
Histogram Gradient Boosting. Features retain frozen order; nonlinear terms need
their Traffic/Collision History base group. Optional CV uses the existing three
expanding-window folds within 2017, with fresh preprocessing in each fold.
Custom probabilities and Brier/Log Loss are Raw; the official calibrator is not
applied. Development comparisons distinguish probability kinds.

`load_prepared` validates canonical or exact-hash generated copies. Minimal
optional `cohort_directory` adapters preserve all former defaults and permit
training/reference verification in generated or mixed layouts. A present damaged
canonical file is never masked by a generated copy. No scientific formula,
feature, split, tolerance or estimator implementation is replaced.

## API

All existing routes remain; OpenAPI has 31 paths. New typed contracts are in
`backend/training_schemas.py`; TypeScript is generated with `npm run api:generate`.

| Method | Route | Meaning |
| --- | --- | --- |
| GET | `/api/v1/training/options` | Actual defaults, parameter limits, feature registry, frozen config, prerequisites and protocol |
| GET | `/api/v1/experiments` | Durable local history and active ID |
| POST | `/api/v1/experiments` | Reserve and start one job; HTTP 202, does not await fit |
| GET | `/api/v1/experiments/{id}` | Actual lifecycle and complete result, if available |
| POST | `/api/v1/experiments/{id}/cancel` | Stop owned process tree before freeing slot |
| POST | `/api/v1/experiments/{id}/save` | Validate artifact fingerprint and confirm autosaved result |
| DELETE | `/api/v1/experiments/{id}?confirm=true` | Delete a terminal local result only |
| GET | `/api/v1/experiments/{id}/export?format=json&scope=result` | JSON/CSV result or configuration, in memory |

Official request: `{"mode":"official"}`. Custom example:

```json
{"mode":"custom","configuration":{"family":"decision_tree","parameters":{"max_depth":5,"min_samples_leaf":100,"class_weight":"balanced"}},"groups":["Calendar","Collision History","Traffic","Weather","Nonlinear Transformations"],"temporal_cv":false}
```

Unknown fields/families, non-finite numbers, boolean numerics, invalid weights,
empty/duplicate/unknown groups and invalid nonlinear dependencies return 422.
Concurrent starts/storage owners return structured 409 with active ID when known.
Missing inputs/artifact return 503. Unknown IDs return 404. IDs are server-created
`e_` plus 32 lowercase hex characters; APIs accept no filesystem path or command.
The official `/api/v1/evaluation/experiments` remains a separate read-only archive.

## Processes, limits and recovery

One backend process owns each experiment storage through a nonblocking OS file
lease held for its lifetime. A thread lock makes check/reserve/spawn atomic.
The worker holds a second lease. Another backend cannot submit or reclaim that
storage while it is owned; independent health/inference/analytics remain available.
Storage is initialized lazily; existing records are recovered on startup without
model loading or fitting. An absent storage directory is not created by import.

Workers use the running trusted Python interpreter and fixed
`backend.training_worker` entry point from the application code directory, with
`shell=False`. Environment limits OMP/OpenBLAS/MKL/BLIS/NumExpr/VECLIB threads to
one before ML import. RF and CV keep core `n_jobs=1`. Timeout is 1,800 seconds
including validation and verification. Parameter bounds are exactly the core
allowlist: C (0,1e6], LR max_iter 1–5000; depth 1–50 or None; leaf 1–100000;
RF estimators 1–1000; HGB learning_rate (0,1], max_iter 1–1000, leaf nodes 2–255,
L2 [0,1e6]. There is no promised hard memory limit.

Windows workers belong to a native Job Object with KILL_ON_JOB_CLOSE. The worker
waits for an ownership handshake before loading/fitting. Cancellation/timeout
terminates the owned tree, waits for process exit and zero active Job Object
members, then publishes CANCELLED/FAILED and frees the slot. Windows venv launcher
and actual interpreter can count as two processes in the same single worker job.
No persisted PID is used to kill a process. Native handle ownership avoids PID
reuse. Implementation follows [Microsoft Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects).

Lifecycle: QUEUED → RUNNING → COMPLETED/FAILED, or RUNNING → CANCELLING → CANCELLED.
Cancellation owns the manager lock through confirmed stop, so a late completion
cannot overwrite CANCELLED. Shutdown stops owned workers and records
BACKEND_SHUTDOWN. Abrupt backend death closes its native Job Object; restart
checks the worker lease before marking unfinished records FAILED with
BACKEND_INTERRUPTED. Completed history is retained. Active training is not resumed.
The POSIX process-group branch is engineering code, not macOS certification.

The actual Windows interpreter also self-joins the parent's random named Job
Object before the lease/handshake. This closes the venv-launcher child-creation
race. Its temporary native handle is closed immediately; only the backend retains
the owning handle. A failed native assignment rolls back the reservation safely.
The crash test stops the observed owned server alone, without fixture tree-kill,
so termination of workers proves native ownership rather than test cleanup.

Stages reflect actual core operations. Custom CV and final fitting have honest
compound stages; there are no invented progress percentages. Timestamps record
stage transitions. Fit duration and full job duration are distinct.

## Storage and frontend

`ROAD_RISK_EXPERIMENTS_DIR` retains the validated default `experiments/user/`.
Settings, IDs and every storage path reject traversal and symlink escapes.
Each job directory contains atomic JSON records/request/events, private worker
log, a staged model and staged result. A successful worker exits before the
manager validates result schema/hash, renames the artifact and atomically publishes
COMPLETED. Incomplete staging is never exposed as a ready result. No API loads
user Joblib. Completed results are autosaved even if the browser closes; Save
only confirms and timestamps a checked durable result.

Metadata records effective parameters/features, protocol, gap/CV, source-file
registered SHA and resolved source separately from the core selected-table
fingerprint, environment/seed, timings, artifact hash and verification evidence.
Exports contain configuration/results/provenance, never datasets, fitted estimator
JSON or secrets. CSV uses UTF-8, safe server-generated filenames, in-memory
responses and formula-prefix escaping; JSON preserves exact numeric types/nulls.
Spreadsheet CSV import can change types; use JSON for exact machine exchange.

Experiments has frozen reproduction, bounded custom form, active job, local
history, details/config load, up to three-result comparison, Save/export and
confirmed local deletion. Official archive is visually separate. One owned polling
loop uses 1 second while active and 5 seconds while idle/error, with no overlapping
polls. It stops outside Experiments; jobs continue on the backend. Returning/reload
reads durable state. Abort and generation guards reject ignored-abort late replies.
Risk Explorer state and independent analytics KPI loading are preserved.

## Verification and limitations

The final audit lists actual commands/counts, live Chromium lifecycle, four real
families, CV, canonical/generated/missing-reference cases, failures, timeout,
concurrent starts, cancellation, abrupt restart, exports and research fingerprints.
Private logs, screenshots/traces and detailed outputs live under
`.runtime/verification/app08/`; user artifacts stay ignored.

The APP-06 TOP-K limitation remains PARTIAL: two of six all-666-row UI samples
exceeded 200 ms; APP-08 does not repair it. Data publication/redistribution and
licence review remain open; modern geometry does not establish historical
continuity. Excluded datasets/geography/detailed references are absent after clone.
Neither full clean-clone application launch nor macOS is certified. APP-09 and
later release/platform work are not implemented here.
Official verification additionally needs verified 2019/2020 feature datasets;
preflight and the reproduction form report these prerequisites separately from
2017/2018 training readiness. Custom jobs still run when holdouts/artifact are
missing. Registered source hashes are checked again before result publication.

Atomic rename retries Windows reader-sharing conflicts for at most one second;
JSON is never overwritten in place. Orphan staging directories created before
the first accepted record are retained but are not listed as ready jobs. Invalid
durable records make training history unavailable with a structured error while
health/inference/aggregate analytics remain independent.

## Final observed verification

103 Vitest, 18 Playwright, 224 full Pytest, 54 targeted backend and 35 APP-08 tests
passed, zero failures/skips/flaky. Build/typecheck/lint/npm ci/pip check passed.
The standalone read-only verifier checks 727,938 original reference observations;
real worker reproduction separately fits and verifies all 727,938 rows.
Native threadpool introspection records actual BLAS/OpenMP limits of one.

Real browser reproduction: 40.461 s total.
Parallel Risk Explorer replay: 3.519 s UI flow;
health: 15 ms; cancellation: 2669 ms.
The first real RF job remains RUNNING before conflict and after the 666-row
reference-equivalent prediction. The server-only crash test kills the observed
owned Uvicorn process without tree deletion; native ownership stops the worker
tree, and restart produces FAILED/BACKEND_INTERRUPTED before a fresh successful job.
See the audit for conditions, actual cold/warm analytics sizes/timings and separate
live-provider/fallback evidence. No universal latency or hard memory claim is made.

Development tests exposed Windows rename sharing contention and absolute hidden
form inputs escaping the scroll container. Bounded atomic-rename retry and a local
positioned form container resolve those cases without weakening assertions.
