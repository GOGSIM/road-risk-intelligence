# Application architecture — APP-01

Decision date: 2026-12-07. Target: Application V1.0, local modular monolith.
Official model: `ottawa_v2_lr_01`. This document specifies future implementation;
APP-01 introduces documentation and ignore rules, with no executable application.
See the [repository audit](REPOSITORY_AUDIT.md), [implementation status](IMPLEMENTATION_STATUS.md),
[specification](APPLICATION_SPEC.md) and [roadmap](IMPLEMENTATION_ROADMAP.md).

## Existing implementation

`src/road_risk/` is the installed package location declared by `pyproject.toml`.
Its two substantive modules prepare Toronto data. Ottawa logic remains in
notebooks 17–31. `scripts/verify_ottawa_artifact.py` provides read-only Ottawa
verification, including a daily smoke check. These paths remain in place.
No backend, frontend, experiment manager or application configuration loader exists.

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

All components in this diagram are planned except existing research storage and
the verification script. The worker is a local child process within one product;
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
APP-02 will settle function signatures after equivalence tests; no empty interfaces
are introduced here.

## Repository layout

Keep the research layout and extend it only when each stage needs working code:

```text
src/road_risk/             existing package; preserve Toronto modules
  ottawa/                 proposed APP-02 namespace for Ottawa components
backend/                  proposed APP-04 FastAPI layer and job integration
frontend/                 proposed APP-05 React/TypeScript/Vite project
scripts/                  existing verifier; future bootstrap/launcher
tests/                    future Python tests, with frontend tests near frontend code
docs/                     requirements, design references, architecture and status
notebooks/                existing research, read-only from the application
data/{raw,interim,processed}/  existing snapshots; retain registered paths
configs/ottawa/            existing official model/environment/data contracts
configs/application/      future committed application defaults only
artifacts/ottawa/          existing trusted official model and metadata
reports/                  existing official research reports
.runtime/                 future ignored cache, logs, jobs and preparation staging
experiments/user/         future ignored persistent experiments and reproductions
```

Only `docs/` and ignore rules are added in APP-01. The other proposed paths are
not scaffolded. Reusing the existing `src` package avoids a second ML package.
The Ottawa namespace distinguishes its collision target and string identifiers
from Toronto KSI logic without relocating historical code. Root `experiments/`
is reserved; only its `user/` subtree is ignored, leaving future reviewed research
summaries visible to Git.

## Path and configuration conventions

The future application discovers a repository root from its own file location
(as the existing verifier does), validated by `pyproject.toml` and the official
manifest. It must not depend on the caller's working directory. Core operations
receive resolved paths or data explicitly; notebook-relative paths are adapted
at the boundary without moving the original files.

Planned precedence: committed application defaults, ignored local `.env`, explicit
environment variables, then launcher arguments. Backend settings validation is
implemented with the approved backend stack in APP-04. Proposed setting names
are `ROAD_RISK_REPO_ROOT`, `ROAD_RISK_RUNTIME_DIR`,
`ROAD_RISK_EXPERIMENTS_DIR`, `ROAD_RISK_HOST` and `ROAD_RISK_PORT`.
They are conventions, not implemented settings. Do not copy model parameters
into application defaults; the frozen configuration is authoritative.

Relative overrides resolve against the repository root. Read overrides can point
to separately verified snapshots; they must never silently select a different
dataset. Resolve symlinks and path traversal before access. Runtime and experiment
write roots must not overlap any official research directory, even when settings
are overridden. API clients supply identifiers and validated settings, never
arbitrary filesystem destinations or shell commands. Persist relative paths in
portable metadata; avoid user-home paths in committed reports.

## Data preparation and inference flows

APP-03 preparation will inspect the source registry, rights and data manifest;
acquire permitted official files into `.runtime/preparation/<run-id>/`; validate
schema, identifiers and hashes; and construct datasets with the extracted core.
Promote a missing snapshot to its designated reference path only after validation.
An existing reference snapshot is never replaced automatically. A changed upstream
snapshot remains separately identified; it cannot be called exact reproduction.
Coordinates are metadata, excluded from the official feature vector.

Daily inference will follow this sequence:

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
   once in APP-02; they are not yet present in the verifier.
6. Apply K to the stored complete ranking. Changing K does not rerun inference.
7. Return one coherent applied result, including model/dataset identity and dates.
   Outcomes are joined only for explicitly requested historical diagnostics/export;
   they never enter inference. Contributions reconstruct the raw logit, with
   calibration shown separately.

The backend may cache validated resources and daily results. Keys include model
version **and artifact/config hashes**, dataset fingerprint, prediction date and
method. TOP-K and selected intersection are views over a full ranking. Frontend
requested settings remain separate from applied settings; request identity guards
against stale responses. Preserve selection, map viewport and active jobs across
navigation. Basemap failure leaves local ranking and analytics available.

## Training execution and persistence

APP-08 will validate an allowlisted configuration and start one local subprocess
using the application interpreter and an argument list. Capture real stage
transitions, elapsed time and errors; poll via the API. No fabricated progress,
arbitrary executable or shell command is accepted. Bound CPU/thread settings and
retain one-active-job ownership until the child process has actually stopped.
Cancellation must terminate the child/process tree and record `Cancelled` only
after confirmation. On restart, inspect persisted running jobs and reconcile
interrupted execution instead of marking it completed.

Official reproduction fits preprocessing/classifier on the frozen 2017 rows,
restores the 2018 calibrator and compares reference predictions at the recorded
tolerances. Full calibration fitting/raw reconstruction is a separate workflow.
Custom models use the four investigated families and 2017/2018 development
protocol; 2019/2020 cannot become interactive tuning datasets. The official LR
calibrator is never automatically applied to a custom model.

Persist each result under `experiments/user/<experiment-id>/`, including frozen
input configuration, feature contract, source hashes, seed, environment, timings,
metrics, state and any generated artifact. Reproductions use their own IDs and
output directories. `.runtime/jobs/<job-id>/` holds execution state and temporary
logs; `.runtime/cache/` is disposable. Durable experiment records survive cache
cleanup and restarts. Use atomic metadata writes and finalize results only after
successful verification. Deletion is restricted to validated user experiment IDs
and requires UI confirmation; it cannot resolve into official storage.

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
runtime enforcement and isolation tests arrive in APP-02/04/08/10.

## Dependency and local launch strategy

Keep the nine direct Ottawa pins and the Windows/Python 3.11 lock unchanged.
`pyproject.toml` currently contains package metadata without runtime dependencies;
it is insufficient to install the ML environment by itself. APP-02 should reuse
the verified environment and existing source packaging. Add separately pinned
backend requirements/constraints in APP-04, tested in a separate environment
against the frozen ML pins; avoid inventing a second conflicting ML declaration.
Keep development testing dependencies separately recorded. A new compatibility
conflict requires investigation before changing the research environment.

APP-05 selects compatible React, TypeScript, Vite, Tailwind, shadcn/ui, Lucide,
MapLibre, Plotly and react-plotly versions, commits a frontend lockfile, and checks
the chosen Node engine requirements. Node and npm are present locally, but their
presence is not a certified frontend toolchain. Pin the supported Node version
at that stage. Add Vitest and Playwright with the frontend; add Pytest with
meaningful core/API tests. Do not install application libraries during APP-01.

APP-09 targets `python scripts/bootstrap.py` and `python scripts/run_app.py`.
These commands do not exist yet. Bootstrap checks interpreters, installs locked
dependencies, prepares permitted data, verifies the artifact and builds frontend
assets. The launcher binds to localhost and serves the compiled React application
from FastAPI in one process entry point, with clear readiness, occupied-port and
shutdown behavior. Development may use Vite plus API; demo usage should need one
launcher. Research reproduction has a separate command/workspace and outputs.
Windows is the only recorded verified ML platform; macOS/Apple Silicon requires
actual independent tests before support is claimed.

## Open decisions and gates

APP-02 must demonstrate full 727,938-row equivalence, deterministic ranking,
percentiles, metrics and contribution reconstruction. It can start with the local
verified data; a clean clone alone lacks that data. APP-03 must settle coordinate
attribute CRS or obtain official WGS84 geometry, join exactly 666 IDs, preserve
attribution and review source-specific redistribution/acquisition conditions.
Basemap provider and permitted usage remain open. No geometry conversion, GIS
dependency or map is introduced in APP-01.

Keep the existing historical notebook publication warning and missing source-code
licence decision visible. They affect release, not local core extraction. The
[audit](REPOSITORY_AUDIT.md) records factual discrepancies and stage-specific
blockers; the [status tracker](IMPLEMENTATION_STATUS.md) owns acceptance decisions.
