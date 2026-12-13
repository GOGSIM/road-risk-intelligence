# Risk Explorer — APP-06

Risk Explorer implements historical Ottawa replay with the frozen
`ottawa_v2_lr_01` model and the count-based Historical Baseline. MapLibre displays
the verified 666-point WGS84 cohort; Plotly displays actual one-intersection
history. No model fitting, data acquisition or Model Lab analytics/training UI is
part of this stage. [API contracts](BACKEND_API.md),
[frontend setup](FRONTEND_FOUNDATION.md), [geography](GEOGRAPHIC_DATA.md),
[verification evidence](audit/app06_verification.json).

## Start and use

Use the existing separate backend environment and the pinned Node
26.13.0/npm 11.20.0 toolchain. From the repository root:

```powershell
.\.venv-backend\Scripts\python.exe -m backend
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. Vite and FastAPI retain their localhost bindings and
the existing proxy/Host/Origin checks. This is the two-process development setup;
the APP-09 production launcher is documented in [Quick Start](QUICK_START.md).

1. Select the evaluation period, an available target date and ranking method.
   Dates/bounds come from `/api/v1/dates`. The preferred default is 2019-01-02
   only when present. Previous/Next traverse actual available dates. Prediction
   issued date is the previous UTC calendar day, including leap/year boundaries.
2. Click **Run prediction**. The official ML mode returns calibrated probability;
   Historical Baseline uses collisions during the preceding 365 days and needs
   prepared data without requiring the classifier artifact.
3. Choose K=5/10/20/50/100. Selection uses the existing applied TOP-K endpoint.
   Scores, ranks and prediction ID remain unchanged; there is no new inference
   POST. Coverage is the backend's K/666 value.
4. Search the ranking by string ID or confirmed street name. Search preserves
   official ranks. Select a row or a real map point to open its details. Map
   selection outside TOP-K reveals the object in the all-intersections list.
5. Explicitly enable **Show observed outcomes** to request historical targets.
   This does not change predictions. Export has a separate outcomes opt-in.

## State and asynchronous identity

Requested period/date/method and desired K are separate from the applied API
result. Editing a date/method does not run inference. **Pending changes** and the
persistent applied bar identify the previous result's target/issued date, method
and K. A failed new request retains that result. Successful results commit one
validated 666-row applied snapshot; dependent panels hide mismatched-key data
while their new resources load. The map explicitly indicates pending layer work.

The Risk Explorer subtree remains mounted while Model Lab is active. Requested
settings, applied prediction, selected ID, K, history window, outcomes visibility,
list/search state and the actual MapLibre camera survive navigation. The hidden
map is resized on return, not recreated. No Model Lab dashboard or experiment
archive is loaded by navigation.

Prediction and K operations share a cancellable generation gate. Details,
history, explanation and outcomes have independent keyed gates. Keys bind
prediction ID, selected string ID, window and K as appropriate. Late responses
cannot write state even when a transport ignores AbortSignal. Export likewise
cancels on applied/selection changes and dialog closure.

Applied IDs are backend-session scoped. Readiness refresh/recovery revalidates
the applied identity; TOP-K and subresources also validate it on the server.
404 after restart/eviction and 409 after input changes produce an explicit stale
result state. The old ranking stays labelled, export/selection updates are
disabled and the user explicitly reapplies. No substitute prediction is hidden
behind an old ID. See the backend guide for its 32-result daily cache boundary.

## Map and data boundary

`GET /api/v1/intersections` supplies geometry, names, provenance, fingerprint,
attribution and basemap configuration. Frontend admission checks require 666
unique seven-digit IDs and finite WGS84 Points; prediction joins additionally
require exact membership. Source X/Y attributes are never transformed or used.

MapLibre owns one persistent map. Its v6 worker is an explicit **local Vite
asset**, not a runtime CDN script. `promoteId: intersection_id` preserves leading
zeros through vector tiling and feature-state lookups. A new applied identity
uploads the full source; K, selection and outcomes update feature state. Stable
scores and geometry are not uploaded again for those controls. Source completion
and render generations prevent old map uploads from claiming a new applied view.

Layers show all intersections, relative rank color, TOP-K outlines, selected
intersection emphasis and separate blue observed-positive symbols. Colors run
grey → yellow → amber → orange → terracotta → dark red. The legend describes
**relative rank**, not absolute safety or an alternative probability. Local point
data stays in the browser/worker; it is not sent to the basemap provider.

Controls provide zoom, north-up reset, fit all, fullscreen, centering and
All/TOP-K-only visibility. Hover shows verified names, string IDs and actual
scores. Selection can pan an obscured/off-screen point into view. Risk list
buttons support Up/Down/Home/End and Enter with a roving tab stop, avoiding 666
mandatory Tab presses. Controls have accessible labels and visible focus.

The basemap is OpenFreeMap Positron from the existing configuration. The client
requests only normal viewport resources on `tiles.openfreemap.org`; no bulk tile
collection, arbitrary source URL or dataset upload is supported. Tile cache size
is bounded. A neutral local style and the geographic source remain available
when the remote style/tiles fail. Missing geography is a separate state; ranking,
details and exports can still work without it. OpenFreeMap, OpenMapTiles,
OpenStreetMap contributors and City of Ottawa attribution remain visible on both
the basemap and neutral fallback. Provider availability has no SLA.

## Details, history and explanation

Details remain bound to the applied prediction and selected string ID. Primary
score/rank/percentile/priority come exclusively from its current ranking. Raw
features are distinct from that K-dependent selection state. History and
explanation use their existing applied subresources, never frontend ML math.

- ML mode displays calibrated next-day probability; baseline displays collision
  counts with no LR explanation or probability interpretation.
- Collision history exposes total and 7/30/90/365-day counts.
- Traffic exposes AADT, truck percentage, pedestrian/bicycle volume and
  measurement age **in days**, as specified by the verified feature registry.
  Measurements originate in 2015–2016.
- Weather exposes actual lagged values, freezing/missing indicators and weather
  date. The lag is two days before prediction issuance, i.e. three days before
  the target. Missing raw values display N/A and are not replaced with imputed
  feature values.
- Plotly's locally bundled basic distribution shows interactive bars for actual
  7/30/90/365-day history. Available start/end, point count and partial history are
  explicit; expandable values retain exact API scores. Missing dates have no
  invented observations. Target-date cutoff is inclusive.
- ML explanation displays raw intercept, Collision History/Traffic/Calendar/
  Weather contributions, reconstructed/actual raw logit and a separate frozen
  calibration transformation. Contributions are diagnostic, not causal.

Raw details, history and explanation have independent session-local LRU caches
(64 entries each, 30-second reuse lifetime). Cached JSON is deeply frozen. Hits
remain tied to applied identity and are revalidated with cancellable API requests;
cached features are labelled while checking. Failures remove entries; readiness
refresh/offline transitions and stale identity clear the caches. Raw-feature cache
entries contain no competing ranking copy. Current K is still explicitly sent to
details. K does not change the history key or cause a history inference request.
Cold history loading starts after raw details so it cannot unnecessarily delay
the first feature panel. Plotly and MapLibre release owned resources on unmount.

## Outcomes and CSV

Outcomes default OFF; no target request is made until opt-in. The endpoint receives
the current prediction ID and K and supplies positive intersection-days,
captured/missed positives and daily precision/recall. No-positive recall is N/A.
The overlay is a separate symbol layer, not a recalculation of risk.

Export uses `/api/v1/exports` and the current applied ID/K:

| Scope | Rows |
| --- | ---: |
| `top-k` | Exactly current K |
| `all` | 666 |
| `selected` | 1, with the selected intersection ID |

The CSV is a server response Blob with a safe filename. Each object URL is
revoked after initiating download; errors remain actionable in the dialog and
stale downloads cannot replace current results. Map outcomes visibility does not
enable CSV targets: the export checkbox defaults OFF on each opening. Import
intersection_id as text in spreadsheets to preserve leading zeros. There is no
destination-path API, local CSV regeneration or research-directory write.

## Verification and scope

From `frontend/`: `npm ci`, `npm run typecheck`, `npm run lint`, `npm run test`,
`npm run build`, `npm run test:browser`. Backend regression remains:

```powershell
.\.venv-backend\Scripts\python.exe -m pip check
.\.venv-backend\Scripts\python.exe -m pytest -q tests/test_backend_api.py tests/test_backend_boundaries.py
.\.venv-backend\Scripts\python.exe -m pytest -q
```

Vitest preserves APP-05 coverage and adds applied/requested separation, exact K,
ignored-abort races, cache bounds/expiry/revalidation and CSV cancellation/error/
URL cleanup. Chromium uses real Uvicorn/Vite and verified datasets for the two
required dates, all K, bidirectional selection, history/explanation, opt-in
outcomes/CSV, blocked basemap, backend restart, stale IDs and isolated layouts.
Controlled delays hold actual server bodies; a test-only transport ignores abort
to exercise generation guards. Failure injection never damages official files.
The canonical-identity conflict changes/restores only an ignored fixture copy.

Both shell pages and applied Risk Explorer/details are covered at 1280×720,
1440×900 and 1920×1080. Passing traces, screenshots, downloads,
aligned reference payloads and private logs stay under
`.runtime/verification/app06/`. Final counts, actual browser timings/conditions,
build warnings, hashes and acceptance decisions are in the machine evidence.
Browser timing uses resource timing and click-to-render observers, with separate
cold and already-loaded detail conditions; it is not a service-level guarantee.

Final verification on Windows: **74 Vitest**, **10 Playwright**, **188 full
Pytest** and **54 targeted backend tests** passed, with zero failed/skipped/flaky.
`npm ci`, typecheck, lint, production build and backend `pip check` passed.
The build retains the warning for lazy MapLibre/Plotly vendor chunks above
500 kB; it is not suppressed. The backend retains its existing HTTPX TestClient
deprecation warning. All 258 protected baseline files are byte-identical.

The primary browser comparison checks 1,332 aligned observations across
2019-01-02 and 2020-02-29. Maximum absolute differences are 4.45e-16 for raw
logit, 1.12e-16 for raw probability and 9.98e-17 for calibrated probability;
IDs, ranks and all K memberships match exactly. An additional warm 2019-01-03
comparison checks 666 rows with maximum raw-logit difference 8.89e-16.
No numerical tolerance, backend or ML adapter changed.

| Measured condition | Actual result | Target assessment |
| --- | --- | --- |
| Warm new-day ML inference, 666 rows, trace off | 464 ms | ≤2 s met |
| TOP-K HTTP, trace off, all-666-row list | 36.8–43.5 ms | ≤200 ms met at HTTP boundary |
| TOP-K click to committed map/UI, trace off, all-666-row list | 143.5–226.7 ms, six samples | Partial: two samples exceed 200 ms |
| Default TOP-K list, functional run with tracing | 136.8–187.4 ms, first six K changes | ≤200 ms met in this run |
| Cached details, trace off | 17.1 ms | ≤200 ms met |
| Actual map click to selected/list state, trace off | 125.7 ms | Recorded responsiveness |

The trace-free benchmark uses 1440×900, the real Positron basemap, loaded
datasets/model/extended history, no concurrent training, and all 666 ranking
rows. It deliberately retains the slower all-row condition: universal ≤200 ms
TOP-K UI latency is **not verified**. Cold details are also distinct from cached
details (the benchmark observed 187.4/419.5 ms for the first two feature panels).
The separate traced functional series includes deliberately delayed requests
and isolated cold layouts; its complete measurements are retained in the audit.

Only Windows AMD64 was tested. Tracked-only readiness and generated-copy fixtures
are not a complete clean-clone application launch. Excluded datasets, geometry and
detailed references remain absent after clone. Data publication/redistribution
and overall licence review remain open; current geometry does not establish
historical continuity. Fixed-cohort, historical-traffic, single-weather-station,
calibration-drift and selection-concentration limitations remain. APP-07 Model Lab
analytics, APP-08 jobs and subsequent launch/release stages are not implemented.
