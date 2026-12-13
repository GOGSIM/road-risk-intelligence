# Application architecture

Decision date: 2026-12-07. Target: Application V1.0, local modular monolith.
Official model: `ottawa_v2_lr_01`. This document records the implemented local architecture; historical stage notes are retained;
APP-01 introduced documentation and ignore rules. APP-02 implements the reusable
Ottawa ML Core. APP-03 implements data acquisition/reconstruction, readiness and
official WGS84 geometry. APP-04 implements the local backend and REST API;
APP-05 implements the React frontend foundation and actual local readiness.
APP-06 implements historical Risk Explorer with a real MapLibre map and Plotly
history. APP-07 implements read-only analytics; APP-08 adds isolated local training/jobs and durable experiments. APP-09 supplies verified bootstrap and single-origin compiled frontend/API launch. APP-10 verifies the integrated product; platform acceptance is recorded separately from implementation.
See the [repository audit](REPOSITORY_AUDIT.md), [implementation status](IMPLEMENTATION_STATUS.md),
[specification](APPLICATION_SPEC.md) and [roadmap](IMPLEMENTATION_ROADMAP.md).

## Existing implementation

`src/road_risk/` is the installed package location declared by `pyproject.toml`.
Its two original data modules prepare Toronto data. `src/road_risk/ottawa/` now
extracts the reusable Ottawa computations from notebooks 17–31 without modifying
them. Public contracts and examples are in [ML_CORE.md](ML_CORE.md).
`scripts/verify_ottawa_artifact.py` remains the independent read-only reference;
`scripts/verify_ottawa_core.py` verifies the extracted core and frozen retraining.
`scripts/prepare_data.py` and the separate acquisition/preparation/readiness/
geography modules implement APP-03. Application data/basemap settings live under
`configs/application/`, with original manifests authoritative. See
[Data Bootstrap](DATA_BOOTSTRAP.md) and [Geographic Data](GEOGRAPHIC_DATA.md).
`backend/` implements the FastAPI factory/lifespan, typed schemas, routing,
dependencies, validated settings, bounded resource ownership, applied prediction
and verified report services. [BACKEND_API.md](BACKEND_API.md) records real
contracts/commands and [APP-04 evidence](audit/app04_verification.json) records
actual checks. `frontend/` now implements the APP-05 shell, adapted shared
components and typed boundary; APP-06 extends it with applied Risk Explorer.
The APP-08 experiment manager owns isolated local jobs and durable results. See
[FRONTEND_FOUNDATION.md](FRONTEND_FOUNDATION.md).

## Layers and dependency direction

```mermaid
flowchart LR
    UI[React frontend] -->|HTTP on localhost| API[FastAPI application layer]
    API --> Core[Framework-independent Ottawa ML Core]
    API --> Reports[Read-only official reports and provenance]
    Core --> Official[Read-only datasets, configuration and trusted artifact]
    API --> Runtime[Isolated runtime and user experiments]
    API -->|one subprocess| Worker[Training worker]
    Worker --> Core
    Worker --> Runtime
```

The ML Core, data bootstrap, geographic metadata, local backend, research storage
and verification scripts exist. The frontend foundation and Risk Explorer map,
applied replay, ranking/details/outcomes/CSV workflows exist. Model Lab
analytical dashboards exist; APP-08 implements durable job/runtime management and a
local child process within one product;
no queue service, database, container or public hosting is required.

| Layer | Responsibility | Boundary |
| --- | --- | --- |
| React presentation | Navigation, requested/applied settings, tables, MapLibre map, Plotly charts, polling, accessible controls | Calls typed REST contracts; never fits models or reads arbitrary local paths |
| FastAPI application | Readiness, request validation, report adapters, dataset/model lifecycle, exports, experiment persistence and job orchestration | Translates validated requests into core calls; no duplicate feature or probability calculations |
| `road_risk` ML Core | Dataset/feature contracts, temporal splits, preprocessing, training, calibration, inference, ranking, metrics and contributions | Accepts explicit data/configuration; returns Python data structures; imports no FastAPI, Pydantic API schemas or frontend code |
| Local storage | Preserve reference identity and persist user outputs | All writes routed to designated runtime/user roots; official paths are never training outputs |

Core errors should be domain errors that the backend translates into structured
API errors. The backend owns HTTP serialization and resource caching. Core
functions must be usable from Python and verification commands without a server.
APP-02 supplies functional interfaces and explicit context/model/result dataclasses
after reference equivalence checks. There are no empty framework abstractions.

## Repository layout

Keep the research layout and extend it only when each stage needs working code:

```text
src/road_risk/             existing package; preserve Toronto modules
  ottawa/                 implemented framework-independent Ottawa ML Core
backend/                  implemented APP-04 FastAPI layer; no job endpoints
frontend/                 APP-05 foundation, APP-06 Risk Explorer, APP-07 analytics
scripts/                  existing artifact/core verifiers; future bootstrap/launcher
tests/                    implemented Python unit/research integration tests
docs/                     requirements, design references, architecture and status
notebooks/                existing research, read-only from the application
data/{raw,interim,processed}/  existing snapshots; retain registered paths
configs/ottawa/            existing official model/environment/data contracts
configs/application/      implemented source acquisition/basemap settings
artifacts/ottawa/          existing trusted official model and metadata
reports/                  existing official research reports
.runtime/                 ignored verification outputs; future app cache/logs/jobs
experiments/user/         ignored persistent local experiments and reproductions
```

APP-01 added only `docs/` and ignore rules. APP-02 extends the existing source
package, adds Python tests and a core verifier, and uses `.runtime/verification/`.
APP-03 adds `configs/application/`, `scripts/prepare_data.py`, preparation tests
and isolated acquisition/generated/geography storage under `.runtime/`.
APP-04 adds `backend/`; APP-05 adds `frontend/` with pages, shared/UI components,
API contracts/client, hooks, styles, unit tests and owned-service browser tests.
Other proposed paths remain unscaffolded. Reusing `src` avoids a second ML package.
The Ottawa namespace distinguishes its collision target and string identifiers
from Toronto KSI logic without relocating historical code. Root `experiments/`
is reserved; only its `user/` subtree is ignored, leaving future reviewed research
summaries visible to Git.

## Path and configuration conventions

The backend discovers a repository root from its own file location
(as the existing verifier does), validated by `pyproject.toml` and the official
manifest. It must not depend on the caller's working directory. Core operations
receive resolved paths or data explicitly; notebook-relative paths are adapted
at the boundary without moving the original files.

APP-04 settings use code defaults followed by explicit environment variables:
`ROAD_RISK_REPO_ROOT`, `ROAD_RISK_RUNTIME_DIR`, `ROAD_RISK_EXPERIMENTS_DIR`,
`ROAD_RISK_HOST` and `ROAD_RISK_PORT`. No implicit `.env` loading exists.
The backend entry point honors localhost host/port settings. Runtime overrides
select generated data/geography within ignored `.runtime/`; experiment overrides
validate the ignored `experiments/user/` boundary; APP-08 writes confined local jobs/results there.
Relative overrides resolve from the checkout, not CWD; resolved traversal/symlink
escapes and protected-directory overlap fail validation. Do not copy model
parameters into application defaults; the frozen configuration is authoritative.

Relative overrides resolve against the repository root. Read overrides can point
to separately verified snapshots; they must never silently select a different
dataset. Resolve symlinks and path traversal before access. Runtime and experiment
write roots must not overlap any official research directory, even when settings
are overridden. API clients supply identifiers and validated settings, never
arbitrary filesystem destinations or shell commands. Persist relative paths in
portable metadata; avoid user-home paths in committed reports.

## Data preparation and inference flows

APP-03 inspects original source/schema/hash registries and minimal endpoint/rights
overrides. Explicit acquisition stages files in `.runtime/acquisition/`; only
complete original-hash/schema matches are atomically installed at missing raw
paths. Existing raw snapshots are never replaced. Changes go to quarantine.
All five raw-derived processed datasets are generated separately under
`.runtime/preparation/generated/ottawa/`; original processed snapshots remain
read-only. `load_prepared` selects original or exact-hash generated data, preserving
core validation. Workflow readiness separates inference periods, aggregate reports,
training/custom inputs, raw reproduction inputs and geography.

Official geometry queries request `outSR=4326`, join exactly 666 IDs and write
static GeoJSON plus source/CRS/hash/rights metadata under `.runtime/geography/`.
Saved coordinate attributes are not transformed or assigned an inferred CRS.
Coordinates remain visualization metadata outside the feature vector. The selected
future basemap is OpenFreeMap Positron; offline fallback is a documented frontend
contract, not an implemented map. No generated/source dataset is committed.

The implemented backend daily inference follows this sequence:

1. Validate model identity, dataset identity, available date and ranking method.
2. Verify artifact and frozen-configuration fingerprints before trusted Joblib
   loading; check metadata, environment compatibility and feature order.
3. Select exactly the 666 cohort rows for the applied prediction date. Preserve
   seven-character string IDs and the next-day target-date relationship.
4. Apply the saved preprocessing and classifier without fitting. Compute raw
   logit, raw probability and `sigmoid(slope * raw_logit + intercept)` using the
   frozen calibration parameters.
5. Sort descending by score, ascending by string ID for ties. Historical baseline
   instead uses `collisions_365d`, labelled as a count. Define percentile semantics
   once in the core: `1 - (rank - 1)/(N - 1)`, with 1.0 for N=1.
6. Apply K to the stored complete ranking. Changing K does not rerun inference.
7. Return one coherent applied result, including model/dataset identity and dates.
   Outcomes are joined only for explicitly requested historical diagnostics/export;
   they never enter inference. Contributions reconstruct the raw logit, with
   calibration shown separately.

The backend caches validated resources and daily results in bounded, thread-safe
private LRUs (48 resources, 3 full periods, 32 applied days by default). Light
file signatures trigger cryptographic/schema revalidation on changes; failures
are not permanently cached. Context/model/data loads remain lazy; status audits
are reused while inputs stay unchanged. Keys include model
version **and artifact/config hashes**, dataset fingerprint, prediction date and
method. TOP-K and selected intersection are views over a full ranking. Frontend
requested settings remain separate from applied settings; request identity guards
against stale responses. Preserve selection, map viewport and active jobs across
navigation when the frontend exists. Basemap failure leaves local ranking and
analytics available. Applied IDs are session-scoped, exclude K and retain exact
dataset/cohort/model/config/artifact versions: eviction/restart gives 404; changed
inputs give 409. API subresources require the same applied ID and explicit K view.

Health is independent of readiness. Partial startup performs no acquisition,
fitting, deserialization or research writes. Status preserves all APP-03 workflows
and separately distinguishes artifact hash availability from successful model
loading. Aggregate analytics require only their verified reports. Curves use
verified detailed references or real inference on verified prepared data, with
explicit provenance and the original reliability binning. Original report access
has a fixed service-level allowlist. All HTTP JSON is typed and finite; undefined
research values become null. Exports are generated in memory with explicit outcomes
opt-in. Host/Origin checks and CORS restrict requests to allowed localhost origins.

APP-04's four narrow core/data adapter changes provide a confined optional
prepared-runtime read root and an original-hash generated cohort directory for
`predict_day`. They preserve canonical precedence and all frozen SHA/schema checks.
No scientific computation, target, feature, split, ranking or calibration changed.

## Training execution and persistence

APP-08 adds `training_schemas`, `training_routes`, `training`,
`training_storage`, `training_process` and the fixed `training_worker` entry point.
The framework-independent core receives optional validated cohort directories,
progress callbacks and an explicitly labelled reference table for fallback;
existing defaults/math/tolerances remain unchanged. `load_prepared` also supports
mixed canonical/generated cohort layouts without masking damaged canonical files.

A lazy manager owns storage through an OS file lease and reserves one active job
under a thread lock. Fit/CV/verification run in a separate trusted Python process
without holding the API resource cache lock. Windows native Job Objects own the
launcher and actual interpreter; the latter self-joins the random named job before
the handshake and fit, closing its local handle so backend death triggers tree
termination. Cancellation/timeout confirms tree exit before slot release. Records
use atomic writes, staged artifacts and checked publication; interrupted records
fail on recovery, while complete history survives. No PID from disk is killed.
One backend per storage is enforced; no DB, queue service or custom Joblib load.

`features/training` provides typed forms, durable-history polling, actual stage/
elapsed states, comparison, Save/export and confirmed deletion inside the existing
Experiments hash route. Polling stops outside the active view, while workers
continue. Risk Explorer retains its frozen model and state; APP-07 KPI requests
remain independent. See [training](MODEL_LAB_TRAINING.md) for all contracts, limits,
ownership/recovery details and evidence. APP-09 launcher remains out of scope.

## Official research protection

Treat original raw snapshots, historical cohort, processed reference datasets,
frozen configuration, calibration, trusted artifact/metadata, official reports,
requirements/manifests and notebooks as read-only inputs. Preserve Toronto V1.
Never run writing notebook pipelines as part of ordinary startup or inference.
Do not invoke the Toronto construction module on import: it performs file I/O
and exports at module scope.

Hash mismatches fail readiness with the observed and registered identities. Do not
repair hashes, overwrite files, retrain a replacement or silently accept new source
data. User artifacts remain explicitly distinct and never replace the official
model. Verify registered bytes before loading Joblib; external Joblib uploads are
outside the planned trusted artifact flow. These are architectural obligations;
core trust/contract checks and preservation tests exist in APP-02; application
runtime enforcement and job isolation arrive in APP-04/08/10.

## Dependency and local launch strategy

Keep the nine direct Ottawa pins and the Windows/Python 3.11 lock unchanged.
`pyproject.toml` currently contains package metadata without runtime dependencies;
it is insufficient to install the ML environment by itself. APP-02 reuses the
source package and original direct pins, with a separate `requirements-dev.txt`
for Pytest/iniconfig/pluggy. The active environment differs in 15 transitive/tool
versions from the historical lock; actual equivalence is verified without
upgrading that research environment. APP-04 adds separately pinned backend
requirements/constraints, freshly installed and tested in `.venv-backend` against
the unchanged nine direct ML pins. It does not claim an exact historical
transitive-lock installation or introduce another conflicting ML declaration.
Keep application testing dependencies separately recorded. A new compatibility
conflict requires investigation before changing the research environment.

APP-05 pins Node 26.13.0/npm 11.20.0 and compatible React, strict TypeScript,
Vite, Tailwind, shadcn/Radix, Lucide, Vitest and Playwright in the frontend lockfile.
APP-06 adds only MapLibre 6.21.0, Plotly basic 4.3.1 and Plotly type declarations;
previous direct/transitive dependency versions are preserved. The verified development
setup runs Vite on 127.0.0.1:5173 and the unchanged FastAPI backend on :8000;
Vite proxies only the API and health paths. There is no general launcher yet.
The generated client covers all 31 Pydantic OpenAPI paths (APP-08 adds six local training path identities); the mounted foundation
requests only health/status/models; active Risk Explorer additionally requests
validated dates and geography, with inference/outcomes/export only after explicit
actions. Cancellation, generation checks, bounded
request timeouts and independent workflow/model/artifact states live in the
frontend readiness provider. Lightweight health polling cannot cause inference.
No ML computation or data/model file access is duplicated in React. See the
[frontend guide](FRONTEND_FOUNDATION.md) for regeneration, controls and tests.

APP-04 provides `python -m backend` (backend only) or Uvicorn's factory command;
see [BACKEND_API.md](BACKEND_API.md). APP-09 targets
`python scripts/bootstrap.py` and `python scripts/run_app.py`.
These commands do not exist yet. Bootstrap checks interpreters, installs locked
dependencies, prepares permitted data, verifies the artifact and builds frontend
assets. The launcher binds to localhost and serves the compiled React application
from FastAPI in one process entry point, with clear readiness, occupied-port and
shutdown behavior. Development may use Vite plus API; demo usage should need one
launcher. Research reproduction has a separate command/workspace and outputs.
Windows is the only recorded verified ML platform; macOS/Apple Silicon requires
actual independent tests before support is claimed.

## Open decisions and gates

APP-02 demonstrates full 727,938-row equivalence for both the loaded artifact and
the separately retrained frozen classifier, exact daily rankings, percentiles,
metrics, reliability bins and contributions. Pure feature computations match
971,028 local prepared rows. APP-03 additionally reacquired all 16 raw snapshots
from official endpoints in an isolated clean checkout and rebuilt all five
processed snapshots byte-identically. Full inference on generated data matches
727,938 local reference rows; clean-checkout inference matches tracked aggregate
metrics but lacks ignored row references. All 666 official WGS84 points match.
Current geometry is not proof of historical network continuity. Saved attribute
CRS, layer-specific redistribution and wider publication review remain open;
local geometry preparation has no technical blocker. OpenFreeMap public service
requires network and provides no SLA. No GIS dependency or map UI was added.

Keep the existing historical notebook publication warning and missing source-code
licence decision visible. They affect release, not local core extraction. The
[audit](REPOSITORY_AUDIT.md) records factual discrepancies and stage-specific
blockers; the [status tracker](IMPLEMENTATION_STATUS.md) owns acceptance decisions.

## Implemented Risk Explorer boundary — APP-06

`frontend/src/features/explorer/` contains typed contract admission, the shared
request gate/keyed resource lifecycle, applied replay controller, toolbar,
ranking, MapLibre adapter, details/history/Plotly adapter and server-CSV dialog.
The APP-05 API client/generated schema, shared controls, navigation, readiness
provider and approved tokens remain the foundation. The backend and ML Core did
not require compatibility changes.

Requested settings and applied snapshots are separate. One validated 666-row
snapshot binds rank/score/selection, date/method and model/data/config identity;
K views use the existing server contract and no prediction POST. Independent
resource keys/generations and AbortController prevent stale responses even if
abort is ignored. The map has additional upload/render ownership and Plotly
serializes rendering/cleanup for rapidly switched cached windows. Readiness
refresh/recovery revalidates session IDs; 404/409 require explicit reapplication.

Risk Explorer stays mounted under the hash-navigation shell while hidden in
Model Lab, preserving its actual MapLibre instance, camera, applied result,
requested settings, K and selection. Local GeoJSON/score uploads change only for
new scientific/geographic identity. K, selected ID and observed-positive overlays
use feature state. Promoted string IDs preserve leading zeros through vector
tiling. The MapLibre worker is bundled locally; the approved external basemap
has an independent failure boundary and cannot receive research feature tables.

Raw features, history and explanation use bounded, frozen, short-lived memory
caches with API revalidation and explicit identity keys. Raw details omit the
K-dependent ranking copy: the current applied ranking remains the sole source
of priority. Current K is sent to details/outcomes/export. Raw feature loading
precedes cold history; K cannot change its history key. Scores/ranks/calibration
are never recomputed by React. Outcomes and CSV targets have separate opt-ins.
No frontend state, experiment or user result is persisted to research storage.

See [RISK_EXPLORER.md](RISK_EXPLORER.md) and
[APP-06 evidence](audit/app06_verification.json) for actual routes, lifecycle,
timings, browser scenarios and remaining application/platform/release limits.


## Model Lab analytics boundary — APP-07

`frontend/src/features/lab/` separates request ownership/cache, source selection,
semantic formatting, shared table/source states, lazy Plotly lifecycle and the
Overview/Features/Calibration/Validation/archive views. Existing API client,
readiness, design controls, tokens, navigation and the local Plotly basic vendor
chunk are reused. No dependency or package-lock update is needed.

Each resource has independent loading/error/retry state. The lightweight
scorecard precedes curves to give KPI priority over the backend resource lock;
curve success is never required to show KPI. Only the active period/kind is
loaded when a chart needs it, and one response feeds PR/ROC/reliability. The
session cache deduplicates requests, bounds curves to two responses and aggregate
resources to twelve, and expires entries after 60 seconds. Readiness refresh and
resource identity keys invalidate cached views. Orphan requests are aborted;
late ignored-abort responses cannot commit into another period/kind. Plotly
render/cleanup is also serialized with explicit ownership.

Both workspace subtrees stay mounted. Inactive Model Lab subscribes to no
analytical requests; Risk Explorer retains its actual map, camera, applied result,
K, selection and outcomes. Model Lab period/kind/K controls survive navigation.

The backend change is limited to fixed read-only report exposure: a new
`/evaluation/group-contributions` ReportBundle and the existing verified temporal
protocol added to `/evaluation/validation`. Both pass through the existing report
allowlist, registered fingerprint checks and cache. No model/prediction/metric
adapter changes, new experiments, training endpoints or research writes occur.
The OpenAPI schema is regenerated rather than hand-edited.

Calibrated KPI, raw/calibrated probability reports, actual reliability bins,
period-appropriate model comparisons, 20 original features, 37 signed transformed
coefficients, per-observation group diagnostics, saved CV, fixed TOP-20 slices and
the read-only archive preserve their source definitions. Missing fields are N/A;
no browser ML metrics, smoothing, downsampling or hypothetical holdout rows are
introduced. See [MODEL_LAB_ANALYTICS.md](MODEL_LAB_ANALYTICS.md) for source mapping,
cache/loading behavior and boundaries, and [APP-07 evidence](audit/app07_verification.json)
for the final actual verification record. APP-06's all-row TOP-K performance
limitation remains unchanged and is not addressed by this stage.

## Integrated local setup and launch — APP-09

`scripts/bootstrap.py` starts with the Python standard library. The shared
`application_setup.py` checks the frozen Python/architecture, Node/npm engines,
venv prefix, installed pins and editable source identity. It creates only the
application `.venv-backend`, combines existing dependency declarations with
observed application transitive constraints, runs pip check and npm ci/build.
`backend/application_build.py` fingerprints actual sources and compiled assets;
the ignored build identity is invalidated on failed build and revalidated on reuse.
Research `.venv`, original ML pins/historical lock and frontend lock are preserved.

`scripts/application_data.py` runs in the prepared environment, using APP-03
acquisition, reconstruction, generated verification, readiness, trusted model
loading and geography validation. It adds orchestration and a documented local
raw/geometry import mode; it duplicates no feature engineering or inference.
Missing data may leave an installed partial application with usable aggregate
analytics. Canonical corruption remains an error. Data and experiments are never
deleted to repair setup. Existing runtime/experiment Settings boundaries remain.

`scripts/run_app.py` supervises one fixed `backend.integrated_server` subprocess.
The child owns an authoritative exclusive loopback socket and publishes a unique
private token only after Uvicorn startup. It shares the existing application
factory, resource caches, lifespan and training manager. The launcher never
accepts a foreign health response as its own readiness, installs dependencies,
acquires inputs or trains. An occupied/bind-race port fails without stopping its
owner. Windows native Job Object ownership and actual-interpreter self-join reuse
APP-08; graceful stop uses a private stop token and existing worker shutdown.
Supervisor failure closes owned backend/worker trees on tested Windows; restart
uses the original durable job recovery. POSIX behavior is not platform certified.

`backend/frontend.py` adds excluded-from-OpenAPI GET/HEAD static routes after all
API routers, serving only confined files under `frontend/dist`. It does not expose
repository roots, runtime, datasets or experiments. Missing assets and unknown API
routes are JSON 404; known direct page links redirect to current hash routes.
The same origin serves UI/API/health/docs/schema and retains all 31 OpenAPI paths
and localhost Host/Origin checks. Missing build does not break backend-only mode.
Development Vite remains available separately; Quick Demo uses no Node server.

See [QUICK_START.md](QUICK_START.md), [FULL_RESEARCH_REPRODUCTION.md](FULL_RESEARCH_REPRODUCTION.md)
and [APP-09 evidence](audit/app09_verification.json). The research workflow uses an
isolated copy because original notebooks write official relative paths. Its full
raw-to-report/new-calibrator execution is not claimed by the application smoke.

## Portfolio architecture overview — local preparation, 2026-12-13

Application functionality is implemented; APP-10 remains BLOCKED. This diagram
shows existing components, not a production deployment or platform certificate.

```mermaid
flowchart TB
    subgraph Local[Local machine / loopback boundary]
      UI[React + TypeScript / MapLibre + lazy Plotly] -->|same-origin HTTP| API[FastAPI factory / validated settings / resource caches]
      Launch[run_app.py owned launcher] --> API
      API --> Static[Confined frontend/dist static assets]
      API --> Core[Framework-independent Ottawa ML Core]
      API --> Reports[Hash-verified aggregate research reports]
      Core --> Official[Read-only frozen config / Joblib / validated snapshots]
      Setup[bootstrap.py + explicit APP-03 preparation] --> Official
      API --> Jobs[Atomic one-job manager / durable state]
      Jobs --> Worker[Trusted Python subprocess / native threads=1]
      Worker --> Core
      Worker --> User[Isolated experiments/user storage]
    end
    UI -. viewport tile requests / no research payload .-> Tiles[OpenFreeMap Positron]
```

API orchestration reuses the core for features, inference, calibration, ranking,
metrics and fitting. Canonical snapshots take precedence; corruption is rejected
rather than hidden by a generated copy. Setup and launch are separate: launch
installs/acquires/fits nothing. Official artifact loading is lazy and hash-checked;
Joblib is never accepted from an arbitrary API path. Training writes only local
user storage and never replaces the Risk Explorer model. Windows ownership,
shutdown/recovery and one-active-job enforcement retain their recorded APP-08/09
boundaries. No database, remote training, hosted deployment or monitoring stack
is implemented.

Verification has four boundaries: artifact loading; direct reference prediction
comparison; frozen-classifier fit with restored calibration; and the broader
raw-to-report/new-calibrator workflow. Only the first three have recorded Windows
execution evidence; the fourth is documented, not certified end to end. Partial
readiness, missing references, external map failure, TOP-K latency and unverified
macOS remain explicit. [Readiness](PORTFOLIO_READINESS.md), [rights](DATA_USAGE_AND_RIGHTS.md).
