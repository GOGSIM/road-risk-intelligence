# Local Ottawa backend API

APP-04 backend with APP-07 analytics and APP-08 local training, Application V1.0,
official model `ottawa_v2_lr_01`. The backend exposes historical replay and
research analytics. Risk Explorer and Model Lab analytics now use these contracts;
local training/jobs and durable user experiments are implemented. APP-09 supplies the integrated launcher; see [Quick Start](QUICK_START.md) for the current single-origin workflow.
[Architecture](ARCHITECTURE.md), [status](IMPLEMENTATION_STATUS.md),
[verification evidence](audit/app04_verification.json).

## Install and start

Verified on Windows AMD64, CPython 3.11.7, using a separate environment. The
original nine ML pins, historical lock and research `.venv` are unchanged.

```powershell
.\.venv\Scripts\python.exe -m venv .venv-backend
.\.venv-backend\Scripts\python.exe -m pip install -r requirements-ottawa.txt -r requirements-backend.txt -r requirements-dev.txt
.\.venv-backend\Scripts\python.exe -m pip install --no-deps -e .
.\.venv-backend\Scripts\python.exe -m pip check
.\.venv-backend\Scripts\python.exe -m backend
```

The final command starts only the backend at `http://127.0.0.1:8000`; it installs
nothing, prepares no data and builds no frontend. Run these relative commands
from the checkout root. The first command uses the existing verified CPython
3.11.7 interpreter; on a fresh checkout use your own CPython 3.11.7 interpreter
to create `.venv-backend`. To import the repository backend from another CWD:

```powershell
C:\checkout\.venv-backend\Scripts\python.exe -m uvicorn backend.app:create_app --factory --app-dir C:\checkout --host 127.0.0.1 --port 8000
```

All resource paths resolve from settings/repository location, not CWD. The package
installation above installs the existing `road_risk` source package; `--app-dir`
selects the repository's backend module. `/docs` and `/openapi.json` describe the
actual Pydantic schemas. No module-level app instance loads scientific resources.

Backend versions: FastAPI 0.165.2, Pydantic 2.14.4, Uvicorn 0.56.0, HTTPX 0.28.1,
Starlette 1.10.0. `requirements-backend-constraints.txt` records backend transitive
pins; it does not replace the original ML lock. HTTPX is in Starlette's declared
compatibility range. This Starlette release emits a TestClient deprecation warning
for HTTPX in favor of HTTPX2; the pinned HTTPX tests actually pass. No HTTPX2,
FastAPI standard extras, telemetry SDK or exporter was installed. No telemetry or
outbound request code is initialized by the application.

## Settings and startup

| Environment setting | Default | Actual semantics |
| --- | --- | --- |
| ROAD_RISK_REPO_ROOT | Checkout containing `backend/` | Trusted research checkout; relative values resolve from backend checkout |
| ROAD_RISK_RUNTIME_DIR | `.runtime` | Prepared generated-copy/geography read root, repository-relative; must remain inside ignored `.runtime/` |
| ROAD_RISK_EXPERIMENTS_DIR | `experiments/user` | Validated ignored local experiment storage; one owning backend process and one active worker per storage |
| ROAD_RISK_HOST | `127.0.0.1` | Backend entry-point bind address; only localhost/127.0.0.1/::1 accepted |
| ROAD_RISK_PORT | `8000` | Backend entry-point port and allowed local origin |

Explicit Uvicorn CLI bind flags control its socket; keep its port consistent with
`ROAD_RISK_PORT` when overriding defaults. There is no implicit `.env` loading.
Resolved paths reject traversal, symlink escapes and overlap with protected
research storage. Absent experiment storage stays absent until its API is used; existing records are recovered on startup without loading models/data. Runtime/experiment paths returned by status are repository-relative. APP-08 writes only confined user experiment records/artifacts.

Factory/lifespan startup supports partial readiness. It acquires nothing, fits
nothing and deserializes no Joblib. `/health` is independent of model/data health.
Context, model, datasets, reports and geometry load lazily when required. Artifact
SHA availability is distinct from successful trusted model loading. Status reports
`NOT_LOADED`, `LOADED` or `UNAVAILABLE`, reasons and next actions. Failed loads can
be retried; missing files are not cached forever.

## Routes

Every JSON response has a Pydantic contract. Variable-schema report rows use typed
scalar dictionaries; report source and fingerprint accompany each table. Dates
are ISO calendar dates, IDs seven ASCII digits, undefined values null. NaN and
Infinity never appear in JSON; for example the infinite first ROC threshold is
represented as null. Scores are not rounded before ranking or serialization.

| Method | Route | Response / behavior |
| --- | --- | --- |
| GET | `/health` | Lightweight liveness |
| GET | `/api/v1/status` | Version/mode, complete APP-03 readiness, artifact and load states |
| GET | `/api/v1/models` | Frozen classifier metadata, 20/37 features, horizon and periods; baseline/custom-family distinctions |
| GET | `/api/v1/evaluation/group-contributions` | APP-07: `ReportBundle` of the verified notebook-27 feature-group contribution report; no model/data required |
| GET | `/api/v1/dates` | Validated target dates for 2019/2020, boundaries, day counts and independent availability |
| GET | `/api/v1/intersections` | Verified 666-point GeoJSON with source provenance, hash, attribution and basemap configuration |
| POST | `/api/v1/predictions` | Apply historical date/method, return full 666-row ranking and K view |
| GET | `/api/v1/predictions/{prediction_id}` | Retrieve applied result, optional `top_k` |
| GET | `/api/v1/predictions/{prediction_id}/top-k` | Full ranking with requested selection/coverage, no inference |
| GET | `/api/v1/predictions/{prediction_id}/intersections/{intersection_id}` | Applied details, optional `top_k` |
| GET | `/api/v1/predictions/{prediction_id}/intersections/{intersection_id}/history` | Applied one-intersection history, `days=7/30/90/365` |
| GET | `/api/v1/intersections/{intersection_id}/history` | Same history; requires query `prediction_id` |
| GET | `/api/v1/predictions/{prediction_id}/intersections/{intersection_id}/explanation` | ML-only additive logit explanation |
| GET | `/api/v1/predictions/{prediction_id}/outcomes` | Explicit historical outcomes opt-in, optional `top_k` |
| GET | `/api/v1/evaluation` | Frozen scorecard; optional `period=2018/2019/2020` |
| GET | `/api/v1/evaluation/curves` | PR/ROC/calibration arrays and exact reliability bins; `period`, `probability_kind=raw/calibrated` |
| GET | `/api/v1/evaluation/top-k` | All five K, ML/historical results and separately labelled theoretical random expectation |
| GET | `/api/v1/evaluation/errors` | Existing fixed TOP-20 slices; optional `period`, allowlisted `dimension` |
| GET | `/api/v1/evaluation/comparison` | Six-family development comparison, no invented holdout results |
| GET | `/api/v1/evaluation/experiments` | Read-only official research experiment archive, not user job management |
| GET | `/api/v1/evaluation/validation` | Four-family temporal CV, generalization, calibration drift and APP-07 verified temporal protocol (seven tables) |
| GET | `/api/v1/evaluation/probability-metrics` | Original raw/calibrated/constant probability-metric reports, preserving labels |
| GET | `/api/v1/features` | Ordered registry, descriptions, units, preprocessing, temporal rules and missingness |
| GET | `/api/v1/models/{model_id}/coefficients` | 37 verified transformed coefficient/odds-ratio rows; no model load needed |
| GET | `/api/v1/exports` | In-memory UTF-8 CSV of applied results |

There are 31 distinct OpenAPI paths. APP-08 adds six path identities (eight method/route operations) for local jobs; all prior paths remain. Official Model Lab history stays read-only under `/evaluation/experiments`. See the training contracts below.

## Applied replay example

```json
{
  "period": 2019,
  "target_date": "2019-01-02",
  "ranking_method": "model",
  "top_k": 20
}
```

Send this body to `POST /api/v1/predictions`. The response contains a session-scoped
`prediction_id`, target/prediction dates, period/method, score kind, model identity
where applicable, dataset/config/artifact fingerprints, 666 rows, K and coverage.
Risk Explorer supports only 2019/2020 replay: target dates January 2–December 31;
the 2020 leap day is available. Prediction date is target date minus one day.
Dates are verified from actual prepared tables, not guessed from year bounds.

Each ranking row contains string ID, full-precision score, daily rank, percentile
and selection state. Model rows include raw logit/raw/calibrated probability.
Historical rows use `collisions_365d`, `score_kind=count`, with null probability
fields. Historical mode needs no classifier artifact. Ranks descend by score and
break ties by ascending string ID. Percentile is relative rank, not probability.

Targets/outcomes never enter the inference inputs or default prediction response.
Changing K only changes selection and K/666 coverage. K is excluded from applied
identity and inference cache keys. Pass the current K explicitly to details,
outcomes and export; defaults are 20. No mutable global "last K" is shared among
clients. All subresources validate the same applied identity before use.

Applied IDs bind session nonce, period/date/method, dataset/cohort versions and
model/config/artifact identity. The daily cache retains at most 32 results.
Eviction/restart makes IDs unknown (404); changed inputs make retained IDs stale
(409). Reapply the requested historical result after either condition. Historical
IDs omit classifier artifact identity because baseline does not use it.

## Details, history, explanation and outcomes

Details use actual prepared feature values, preserving missing values as null.
They expose total and 7/30/90/365-day collision history, five traffic fields and
six weather fields. Traffic is historical 2015–2016; weather date is prediction
date minus two days, not a target-date weather forecast. Names come from verified
geography; if unavailable, details retain the ID fallback and mark geography false.
Prediction and analytics remain independent of missing map metadata.

History includes only available dates through the applied target date, selecting
one ID from validated prepared inputs across the required historical boundary.
Only that intersection's feature rows are inferred, without fit; baseline uses
counts. Missing days/periods produce an honest actual range and `partial_history`.
An existing damaged input is not silently omitted. Explanation uses the existing
four-group contributions and checks additive raw-logit reconstruction; calibration
is shown separately. Contributions/coefficients are diagnostic, not causal.

Outcomes return positive IDs, total/captured/missed intersection-days, precision
and recall. Multiple collisions at one intersection-day remain one positive.
No-positive-day recall is null. Explicit outcomes do not mutate scores or ranks.

## Analytics and source identity

All report access uses fixed route/service allowlists, original integrity
registries and `resource_statuses`; APP-01 preserved fingerprints cover older
aggregate reports absent from notebook 31's integrity table. Changed reports fail
with 503. No API accepts report filenames or arbitrary filesystem paths.

The frozen scorecard retains AP (not PR-AUC), AP Lift, ROC-AUC, TOP-20 precision,
micro/macro recall, Brier, Log Loss, prevalence, mean probability, calibration bias,
expected/observed ratio and counts. 2018 is Development/Calibration, 2019 an
Independent Test, 2020 a Stress Test. Historical counts have no probability metrics.
Raw and calibrated probability reports/curves retain their distinct labels.

Curve preference is verified detailed references when their registered cohort is
available; otherwise inference on verified prepared data, with explicit provenance
and no fit. If neither source is ready, return 503. Reliability uses raw-logit
quantiles in 2018 and calibrated-probability quantiles in 2019/2020, independent
of the raw/calibrated display choice. Empty/undefined curve values are not invented.

TOP-K adapters preserve original metrics for K=5/10/20/50/100. Original 2018 column
names are normalized and missing-positive/day counts derived transparently from
original totals. Mathematical random expectation is labelled separately from
observed Dummy/constant-baseline experiments. Diagnostic slices preserve notebook
27 definitions and fixed K=20; missing source periods are not synthesized.

## Export, errors and local security

`GET /api/v1/exports?prediction_id=<id>&scope=top-k&top_k=20` exports exactly K;
`scope=all` exports 666; `scope=selected&intersection_id=0012421` exports one.
`include_outcomes=true` explicitly adds target. Dates/method/score kind/rank/
percentile/selection accompany corresponding probabilities or historical counts.

CSV is generated in memory with UTF-8 and safe Content-Disposition filenames;
there is no destination-path parameter or temporary export file. String formula
prefixes are escaped. IDs remain seven-digit CSV text fields. Spreadsheet software
may infer numbers and strip leading zeros: import the ID column explicitly as
text. Export availability does not grant data redistribution permission.

Errors have `code`, `message`, `details`, `next_action`. Semantics: 422 validation,
404 unknown resources/evicted IDs, 409 stale identity or inapplicable explanation,
503 missing/integrity/environment prerequisites, 500 unexpected internal failure.
Invalid Host gets 400; disallowed Origin gets 403. Details contain no stack traces,
secret values or absolute server paths. Unknown HTTP routes/methods are structured.

Only localhost Host headers are accepted. CORS/Origin allow the configured local
port and future local Vite port 5173 on localhost/127.0.0.1/::1, without credentials.
Default binding is loopback. Responses disable browser caching and MIME sniffing.
There are no uploads, shell-command inputs, arbitrary URLs/paths, remote data
proxies, automatic setup, tile downloads or untrusted Joblib loading.

## Caching and readiness refresh

Private resource ownership uses a thread-safe lock and bounded LRU caches:
48 resource entries, three full periods, 32 applied days by default. Frames remain
private; operations take copies before adding targets/selection or returning JSON.
Concurrent same-day requests compute once. Light file stat signatures detect
creation/removal/replacement/mtime/size changes; cryptographic/schema validation
runs when loading a new input version. Context/provenance changes invalidate
dependent resources. Model identity is verified before deserialization. Status
does not repeat the full data audit on unchanged requests.

APP-03 workflows and inventory fields are preserved: independent period inference,
aggregate Model Lab analytics, retraining/custom input prerequisites, raw
reproduction inputs and geography. Training input readiness remains distinct from job completion; APP-08 now implements local job endpoints. Canonical files take precedence; a corrupt canonical file is never
masked by a valid generated copy. Prepared-runtime overrides work for generated
data and geography through narrow, hash-preserving APP-03 adapters. The core's
daily loader accepts an explicitly verified generated cohort directory. Model math,
feature rules, cohort, calibration and scientific tolerances are unchanged.

## APP-04 historical verification and limits

```powershell
.\.venv-backend\Scripts\python.exe -m pytest -q tests/test_backend_api.py tests/test_backend_boundaries.py
.\.venv-backend\Scripts\python.exe -m pytest -q -s --junitxml=.runtime/verification/app04_full_pytest.xml
.\.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --skip-retraining --output .runtime/verification/app04_core.json
```

API tests check six boundary/interior/leap target dates (3,996 aligned rows), all
five K, real missing-weather/no-positive days, baseline without artifact, generated
layouts and corrupt canonical precedence, details/history/explanation, metrics/
curves/bins, exports, concurrency, eviction/restart, settings and input changes.
Standalone core verification compares all 727,938 references. The full regression
suite also exercises the existing independent retraining/CV/custom-model tests;
those fits are tests, never API behavior. Exact counts and timings are in evidence.

A real Uvicorn TCP process was exercised from outside checkout CWD and stopped.
On Intel64 Family 6 Model 154 / 12 logical CPUs, Windows AMD64 / Python 3.11.7,
one recorded run measured the following full HTTP response timings (not an SLA):

| Operation | Seconds |
| --- | ---: |
| Startup to first health, prepared workspace | 3.218 |
| Startup to first health, empty checkout | 3.724 |
| Cold 666-row inference, uncached dataset/model | 1.191 |
| Warm resources, new uncached 666-row day | 0.224 |
| Cached 666-row response | 0.036 |
| TOP-K view | 0.072 |
| Details with loaded geography | 0.093 |
| Cold/warm full-period curves | 1.729 / 0.163 |

Cold status performs the full prerequisite audit (4.176 seconds in this run),
separately from lightweight health/startup. Full curve arrays are not downsampled;
the 2019 response is about 14 MB. The private smoke harness stopped each owned
Windows process tree and verified that its localhost port was closed.

An isolated tracked HEAD checkout without ignored data/references/geography starts,
serves verified aggregates and explains missing replay prerequisites. Generated-only
layout is tested separately, including curve computation without detailed references.
This does not certify full clean-clone application launch: no frontend exists.
Windows sandbox denies even the internal event-loop socketpair; HTTP/API tests ran
with approved local socket access. This is separate from application readiness.

Data publication rights remain under review, geometry is contemporary and does not
prove historical continuity, and a fresh clone lacks excluded snapshots/references.
Basemap needs external network and has no SLA; backend only provides its verified
metadata. No macOS/Apple Silicon execution, application UI/visual acceptance or
training-job lifecycle is claimed. APP-05 may consume the contracts separately.


## APP-08 local jobs and current verification

[Training guide](MODEL_LAB_TRAINING.md) documents the actual state machine,
strict schemas/defaults/bounds, named native process ownership, leases, recovery,
storage format, scientific protocol and verification. Current evidence is
[APP-08 audit](audit/app08_verification.json); historical APP-04 statements above
describe that earlier stage, not the current frontend/training implementation.

| Method | Route | Response |
| --- | --- | --- |
| GET | `/api/v1/training/options` | TrainingOptions: frozen config, actual core defaults/bounds, groups/features, protocol/readiness, limits |
| GET / POST | `/api/v1/experiments` | Experiments durable history / HTTP 202 Experiment initial job |
| GET / DELETE | `/api/v1/experiments/{id}` | Experiment details / DeletedExperiment with explicit `confirm=true`; active deletion refused |
| POST | `/api/v1/experiments/{id}/cancel` | Actual terminal/confirmed stopped Experiment |
| POST | `/api/v1/experiments/{id}/save` | Validate autosaved artifact and timestamp confirmation |
| GET | `/api/v1/experiments/{id}/export` | In-memory UTF-8 JSON/CSV; `format=json|csv`, `scope=result|configuration` |

POST discriminates `mode=official` and `mode=custom`. Custom `configuration`
discriminates the four allowlisted `family` values, with family-specific strict
parameters. `groups` and optional boolean `temporal_cv` retain the fixed 2017/2018
protocol; unknown fields/splits/paths/commands are rejected with 422. One active
slot is atomic across concurrent starts; a second job or owning backend returns
409. Missing prerequisites are 503; missing IDs 404. Jobs never execute in request
threads. Existing localhost Host/Origin checks remain; DELETE CORS is allowed
only for the same existing local origins. No arbitrary model is loaded.

Terminal results are autosaved, not lost on browser close. Save confirms an
already durable checked result. Exports retain raw/calibrated labels, source SHA
versus selected-table identity, protocol, metadata and nulls; no estimator or
dataset JSON. CSV escapes spreadsheet formula prefixes; JSON retains numeric
types. A failed/interrupted fit/verification cannot become COMPLETED.

## APP-09 integrated frontend serving

`python scripts/bootstrap.py` prepares the application; `python scripts/run_app.py`
starts one owned loopback Uvicorn origin, default `http://127.0.0.1:8000`.
[Quick Start](QUICK_START.md) documents setup modes, actual toolchain, readiness,
exit codes, port handling and shutdown. Existing backend-only `python -m backend`
and Vite development remain available. No REST contract changed: all **31 paths**
remain in OpenAPI. Static GET/HEAD routes are excluded from the schema.

`/` and `/index.html` serve compiled same-origin React; `/assets/...` and public
build files use their actual content types. Existing `#risk-explorer` and Model
Lab hash links survive refresh. Recognized `/risk-explorer` and `/model-lab/{section}`
links redirect to hash equivalents. Unknown API paths, missing assets and escaped/
hidden/private paths return structured JSON 404, never an HTML fallback. Only
`frontend/dist` is exposed; `.git`, `.env`, runtime, data and experiments are not.
Host/Origin checks and validated storage settings are unchanged. Without a build,
backend API/health/docs still work and the UI root returns 404; integrated launch
requires a successfully fingerprinted build.
