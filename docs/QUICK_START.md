# Local application launch

Updated 2026-12-13 for local portfolio preparation. APP-10 remains BLOCKED; this
guide describes implemented Windows behavior, not final release certification.
Read [portfolio readiness](PORTFOLIO_READINESS.md) and [data rights](DATA_USAGE_AND_RIGHTS.md)
before sharing this public repository or any demo content. The new documentation
does not clear historical notebook outputs, map imagery or dataset redistribution.

APP-09 integrates the existing Risk Explorer, Model Lab and local training jobs.
It does not run research notebooks or train a model during setup or launch.
See [verification](audit/app09_verification.json) for the observed platform and
the distinction between local import and fresh network acquisition.

## Prerequisites

The verified application toolchain is **Windows AMD64, 64-bit CPython 3.11.7,
Node.js 26.13.0 and npm 11.20.0**. Install these explicitly and put Python/Node
on PATH. No administrator access, system package installation or environment
activation is requested by these scripts. The broader Python range in
`pyproject.toml` is package metadata, not frozen Joblib compatibility evidence.
POSIX path/process support is an engineering implementation; macOS and Apple
Silicon have not been tested. `--allow-unverified-platform` acknowledges that
distinction and does not change the required Python/Node/npm versions.

From a clone, run:

```text
python scripts/bootstrap.py
python scripts/run_app.py
```

The first command creates/reuses `.venv-backend`, installs the existing ML/backend
stack and editable package, checks pip, installs frontend dependencies with
`npm ci`, builds same-origin assets and delegates missing data to APP-03. It prints
registered source identities before data acquisition. Network access is required
for package installation and, in this default mode, missing approved data sources.
External providers can be unavailable or change their snapshots; changed bytes
are rejected. Setup never changes registered hashes to accept a replacement.

The second command opens **http://127.0.0.1:8000** after its own server has
completed startup. UI, API, health, docs and OpenAPI share this origin; no Vite
or Node server runs. Use `--no-browser` to print the link without opening it.
Hash links include `/#risk-explorer` and `/#model-lab/experiments`. Refresh and
direct links work. Recognized path links such as `/model-lab/features` redirect
to the equivalent hash. Unknown API routes and missing assets remain JSON 404s.

## Setup modes and data rights

```text
python scripts/bootstrap.py --skip-data
python scripts/bootstrap.py --local-data "C:\path with spaces\verified research checkout"
```

`--skip-data` installs/builds the application without dataset/geometry acquisition
or reconstruction. Existing data are checked and reused. A tracked-only clone
can show aggregate Model Lab reports while replay, curves and training explain
their missing prerequisites. A partial exit does not prevent launching the UI.

`--local-data` imports only APP-03 registered, exact-hash raw snapshots from an
existing research checkout, reconstructs the five processed datasets, and imports
its validated geography. It does not import venv, node_modules, dist, experiment
history or detailed reference predictions. This is **local import**, not automatic
network acquisition. Datasets remain ignored; generated processed files go under
`.runtime/preparation/generated/ottawa/`, geography under `.runtime/geography/ottawa/`.
Canonical corruption is an error even if a correct generated copy exists.

Download/use permission is separate from permission to redistribute. Layer-specific
City of Ottawa rights, downstream ECCC obligations and publication review remain
open as documented in [Data Bootstrap](DATA_BOOTSTRAP.md) and
[Geographic Data](GEOGRAPHIC_DATA.md). Do not publish ignored snapshots, GeoJSON,
detailed predictions or user artifacts. Current geometry does not establish
historical continuity. The external basemap has no SLA; local verified points
and replay remain usable when tiles fail.

## Dependencies and repeat runs

The nine original ML pins and historical Windows research lock are preserved.
Application installation combines `requirements-ottawa.txt`, `requirements-backend.txt`,
`requirements-backend-constraints.txt` and the additional observed transitives in
`requirements-application-constraints.txt`. The historical lock is not installed
as a universal application lock. The small `requirements-application-build.txt`
pins fresh editable-build tools (setuptools/wheel); it does not alter ML versions.
Installation uses `pip install --no-deps --no-build-isolation -e .` and `pip check`.
`--dev` additionally installs the existing `requirements-dev.txt` for tests.

Repeat bootstrap rechecks actual package versions, editable source identity,
venv prefix, npm dependency tree and source/asset hashes. It reuses valid inputs
and completed data preparation; an existence-only marker never certifies readiness.
Frontend build identity covers source files and every built asset, and enforces
an empty `VITE_API_BASE_URL`. `--rebuild-frontend` explicitly rebuilds. A failed
build invalidates readiness. Direct `npm run build` remains supported for development;
rerun bootstrap to publish checked integrated-build identity afterward.

Private reports are `.runtime/bootstrap/result.json` and `data.json`. Failed
setup preserves data and user experiments; fix the reported cause and rerun.
A nonempty interrupted venv without its interpreter must be inspected and renamed
explicitly before retry. Scripts never delete the research `.venv` or user results.
Symlink/reparse aliases for install/build roots and escaped assets are rejected.

## Settings and stopping

Existing `ROAD_RISK_REPO_ROOT`, `ROAD_RISK_RUNTIME_DIR`,
`ROAD_RISK_EXPERIMENTS_DIR`, `ROAD_RISK_HOST` and `ROAD_RISK_PORT` remain validated
by backend Settings. Relative paths resolve from the repository, independently
of the invoking working directory. Loopback-only Host/Origin checks remain.

```text
python scripts/run_app.py --no-browser --port 8018
python scripts/run_app.py --stop --port 8018
```

Ctrl+C requests graceful shutdown. `--stop` uses the private token record for the
configured owned launcher, never an arbitrary PID. Shutdown interrupts training
under the existing APP-08 policy: unfinished jobs become FAILED/BACKEND_SHUTDOWN;
completed results remain durable. A crashed supervisor on tested Windows closes
its native kill-on-close Job Object, terminating its owned backend and descendants.
Next startup records interrupted jobs as FAILED/BACKEND_INTERRUPTED, never COMPLETED.
It does not resume a fit. The nested APP-08 worker leases/identity checks remain.
POSIX process groups/parent observation are not platform certification and do not
claim Windows-equivalent uncatchable-parent-failure guarantees.

An occupied port yields an error and suggests `--port`/`ROAD_RISK_PORT`. The server
bind is authoritative, so a bind race also fails safely. No process occupying the
port is stopped and its `/health` is never treated as proof of this launch.
Startup uses a unique private readiness token from the owned Uvicorn process.
Logs stay under `.runtime/launcher/`; launcher/startup timeout defaults to 30 s
(`--startup-timeout` accepts 1–120 s). Graceful stop waits up to 35 s before stopping
only the owned tree. Application environment/build are prerequisites; launch never
installs, downloads or fits.

| Command | Exit | Meaning |
| --- | ---: | --- |
| bootstrap | 0 | Installation and requested application workflows ready |
| bootstrap | 2 | Application installed; data-dependent workflows partial |
| bootstrap | 3 | Unsupported/missing prerequisite; install specified tools |
| bootstrap | 4 | Install/build/integrity failure; inspect private report/log |
| run_app | 0 | Owned application stopped normally |
| run_app | 2 | Missing build/environment or invalid settings/storage |
| run_app | 3 | Occupied port, startup failure or timeout |
| run_app | 4 | Shutdown failure/timeout; owned tree stopped |
| run_app | 130 | Ctrl+C handled |

Argument syntax errors use argparse's exit 2. Backend-only development remains
`.\.venv-backend\Scripts\python.exe -m backend` without a required frontend build.
Existing Vite development scripts remain separate from Quick Demo.

A Windows terminal wrapper can report its own exit code after Ctrl+C (the tested
PowerShell PTY returned 1). The owned launcher record, stop acknowledgement,
application shutdown log and released socket independently confirmed graceful stop;
this wrapper value is distinct from Python's documented interrupt return.

Quick Demo uses the trusted official artifact. Local Experiments use APP-08 and
separate durable user storage. Full raw-to-report/calibrator reproduction is the
independent [research workflow](FULL_RESEARCH_REPRODUCTION.md); none of these
commands executes it automatically. APP-06's all-row TOP-K performance limitation
remains PARTIAL and unchanged.

## Choose the intended workflow

| Workflow | Scope | Required inputs |
| --- | --- | --- |
| Quick Demo | Frozen-model historical replay and read-only analytics; no automatic fit | Verified model; replay additionally requires prepared datasets and geography for the map |
| Local Experiments | Explicit APP-08 training jobs; autosaved local results | Valid development inputs; official reproduction has additional model/reference prerequisites |
| Full Research Reproduction | Separate isolated raw-to-report and calibrator-refit workflow | Original permitted snapshots, notebook environment and independent output verification |

A tracked-only installation can launch and show available aggregate reports. It
cannot promise replay, detailed curves or training without their inputs. Default
bootstrap may acquire missing approved sources; this is a network operation under
source-specific terms, not permission to redistribute. The APP-09 verified-data
clone imported local originals; it was not fresh automatic acquisition.

For an interview, follow [DEMO_SCENARIO.md](DEMO_SCENARIO.md). It separates the
short replay/analytics demonstration from potentially long training and withholds
portfolio images until content rights are resolved. No CLI command here publishes
or certifies the project. For current limited checks and the complete AC matrix,
see [PORTFOLIO_READINESS.md](PORTFOLIO_READINESS.md).
