# Frontend foundation — APP-05

This release implements the shared English desktop shell, accessible controls,
typed API boundary and actual local readiness. Risk Explorer is the default page;
Model Lab has Overview, Experiments, Features, Calibration and Validation routes.
Map rendering, prediction interaction, analytical dashboards and training remain
APP-06–08 work. Disabled replay controls and explicitly planned sections do not
display simulated data. Input readiness never implies an implemented training API.

## Verified toolchain and local development

Windows AMD64, Node **26.13.0**, npm **11.20.0**. Versions are enforced by
`frontend/.nvmrc`, `package.json` engines and `.npmrc`; exact dependencies are in
`package-lock.json`. React/React DOM 19.3.1, TypeScript 5.9.3, Vite 8.4.2,
Tailwind 4.3.5, Radix UI 1.8.4, Lucide 1.89.0, Vitest 5.1.2 and Playwright 1.65.2
are the tested versions. TypeScript 5.9 satisfies both openapi-typescript and
typescript-eslint peer ranges; installation uses neither force nor legacy peers.
The supported ESLint 10 release is pinned separately. No ML dependency changed.
These are observed Windows results, not a macOS/Apple Silicon certification.

From the repository root, start the already prepared backend environment:

```powershell
.\.venv-backend\Scripts\python.exe -m backend
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. Vite binds **127.0.0.1:5173**, refuses a different
occupied port and proxies `/health` and `/api` to **127.0.0.1:8000**. Backend local
Host/Origin checks remain unchanged. The optional `VITE_API_BASE_URL` accepts only
an HTTP localhost origin without a path, credentials, query or fragment; the
default empty value uses the proxy. The `.env.example` contains no secret.
This is the two-process development setup, not the future integrated launcher.
Vite's build output is not yet served by FastAPI.

## Structure and shared design system

- `src/pages`: Risk Explorer shell and Model Lab navigation/metadata.
- `src/components`: header, setup dialog, readiness drawer and shared composition.
- `src/components/ui`: 16 adapted shadcn source components, backed by Radix
  keyboard, selection, dialog, tooltip and focus behavior.
- `src/api`: generated contracts, aliases, runtime foundation checks and client.
- `src/hooks`: hash navigation and the cancellable readiness lifecycle.
- `src/styles`: tokens, application layout and component adaptations.
- `src/lib`: class composition and semantic formatting; no ML computations.
- `src/test`, colocated tests, `e2e`: explicit synthetic unit fixtures and real
  localhost browser integration, respectively. Test fixtures never enter the UI.

The two unchanged approved PNG references determine the warm neutral surfaces,
terracotta active states, compact typography, thin borders, small radii, toolbar,
sidebars and workspace proportions. Tokens follow specification §8.2; secondary
text is slightly darkened from `#77736D` to `#716D67` for readability. No external
font, map tiles, chart package or decorative transition is loaded. Source shadcn
components were installed by its pinned CLI, adapted to `@/lib/utils` and the
application tokens. The upstream MIT notice is retained in
`frontend/SHADCN_LICENSE.md`; it does not decide the repository's overall licence.

Controls include Button/IconButton, Input/Search, Select, ISO date control,
segmented radio group, Checkbox/Switch, Table, Tooltip, Accordion, Dialog/right
drawer, textual status indicators, skeleton/loading, empty/error/retry states,
Panel and Toolbar. They expose names, visible keyboard focus, disabled/selected
states and hover feedback. Dialogs trap focus, Escape closes them and focus
returns to the opener. The skip link focuses the main workspace without changing
the hash route. Small screens have fallback layouts; the verified visual scope
is the three specified desktop sizes, not a complete mobile acceptance claim.

## Routes and actual readiness

Hash routes: `#risk-explorer` and `#model-lab/{overview,experiments,features,
calibration,validation}`. Unknown hashes safely fall back to Risk Explorer. Main
navigation remembers the last Model Lab section. Changing sections does not
request analytical data.

Initial loading and manual refresh request `/health`, then `/api/v1/status` and
`/api/v1/models`. React StrictMode can cancel an initial development health
request. Automatic checks poll **only `/health` every 5 seconds** while connected;
the drawer switch disables polling. There is no automatic inference, model load,
data acquisition, GeoJSON, curves or experiment-history request. After a failed
probe, polling pauses and Retry explicitly refreshes all three resources.

The interface separates connectivity, seven APP-03 workflows, dataset identities,
geography, official artifact integrity and backend model load state. `NOT_LOADED`
is normal and appears as “Ready to load” / “Not loaded · expected”; it does not
trigger inference. `LOADED` and `UNAVAILABLE` remain separate. Partial readiness
can retain aggregate analytics while replay/geography are missing. Actual raw
and processed file statuses can be searched and filtered in the drawer, as can
workflows and outstanding issues. Training-ready resources are labelled as
inputs with a planned interface. Missing connectivity hides stale ready labels.

Every refresh aborts its predecessor, increments a generation and discards late
responses even if a transport ignores cancellation. Unmount aborts outstanding
requests. A synchronous in-flight guard prevents health probes racing a refresh.
The client uses a bounded 20-second timeout through response consumption and
distinguishes cancellation, network/timeout, HTTP and structured backend errors
(`code`, `message`, `details`, `next_action`). No arbitrary error object is shown.

## Typed contracts for subsequent stages

All **24 existing backend paths** in [BACKEND_API.md](BACKEND_API.md) have client
methods: health/status/models/dates/geography, prediction and applied selection,
details/explanation/outcomes/history, evaluation and its read-only report
subresources, features, coefficients and CSV export. Pydantic OpenAPI is the
contract source. `src/api/schema.generated.ts` is generated, not manually edited:

```powershell
cd frontend
npm run api:generate
npm run typecheck
```

Generation calls the trusted local factory's `openapi()` using `.venv-backend`;
it starts no server and does not download data, load the estimator or fit a model.
The input JSON stays under ignored `.runtime/verification/app05/`. A 24-path check
requires explicit review if backend routes change. The future client methods are
compile-time typed against those contracts; the three currently rendered
foundation responses also have runtime checks. OpenAPI's extensible JSON values
remain `unknown`; no `any` suppresses a mismatch.

IDs stay strings (including leading zeros); query/path values are encoded. ISO
calendar dates are validated and formatted in UTC without local-date shifts.
Undefined/non-finite values display `N/A`. Probabilities use percent formatting,
counts are integer counts, AP remains a decimal and percentiles are explicitly
ordinal ranking labels, never probabilities. The client preserves raw scores and
does not rank or calibrate them. CSV is returned as a Blob with a safe server
filename only when explicitly requested by a future caller; no auto-download,
destination path or outcomes opt-in is added by the foundation UI.

## Verification

Run all frontend commands **from `frontend/`**:

```powershell
npm ci
npm run typecheck
npm run lint
npm run test
npm run build
npx --no-install playwright install chromium
npm run test:browser
```

The browser suite requires the documented `.venv-backend`, free ports 8000/5173
and the local prepared inputs for its first scenario. It starts the real
`python -m backend` and `npm run dev`, records API requests and stops only the
process trees it owns. It refuses to kill an existing listener. The tracked-only
fixture archives trusted HEAD under ignored runtime storage, never overwriting
official inputs. The missing-model scenario removes only that fixture's artifact.
These browser fixtures require Windows `taskkill` and are not claimed portable.

Vitest covers navigation, accessible controls, disabled/loading/error states,
partial readiness, retry, cancellation/stale responses and semantic formatting.
Playwright checks both workspaces and all five Model Lab sections, keyboard focus,
dialog trapping/return, drawer controls, and both layouts at 1280×720, 1440×900,
1920×1080 with no page overflow or header overlap. A **separate Chromium process**
repeats navigation/keyboard checks, stops the owned backend, verifies unavailable
UI, restarts it and recovers via Retry **without reload**, comparing time origin
and URL. During this intentional outage a failed `/health` proxy request/502 in
the browser console is expected; unhandled JavaScript errors are not.

Real tracked-only and missing-artifact scenarios show missing replay/geography
with independent aggregate-analytics readiness. All observed page API requests
must be GETs to the three foundation endpoints, and the original model must stay
`NOT_LOADED`. Private logs, traces and screenshots stay in
`.runtime/verification/app05/`. Actual final counts, evidence hashes, backend
regression and protected-file comparison are recorded in
[APP-05 evidence](audit/app05_verification.json).

## Remaining boundaries

AC-18/19/22 have verified **foundation portions** only. The project still needs
APP-06 prediction/map/selection/details/outcomes/export UI, APP-07 analytics,
APP-08 jobs, launcher, complete application acceptance and independent platform
checks. A tracked-only fixture is not a full clean-clone application launch.
Publication/redistribution rights remain under review, geometry is contemporary,
and ignored datasets, geometry and detailed reference predictions are absent in
a fresh clone. No excluded data is bundled or fetched by this UI. The standing
user instruction authorizes the reviewed APP-05 commit and normal push.
