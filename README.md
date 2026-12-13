<a id="road-accident-risk-intelligence"></a>
<div align="center">

<img src="docs/portfolio/brand/intersection-mark.svg" alt="Road Accident Risk Intelligence intersection mark" width="88" height="88">
<h1>Road Accident Risk Intelligence</h1>
<p><strong>From historical collision data to an interactive ML application</strong></p>
<p>Ottawa V2 · Next-day risk · Temporal validation · Local analyst application</p>

<p>
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white" alt="Python" height="28">
  <img src="https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&amp;logo=scikitlearn&amp;logoColor=white" alt="scikit-learn" height="28">
  <img src="https://img.shields.io/badge/pandas-150458?style=for-the-badge&amp;logo=pandas&amp;logoColor=white" alt="pandas" height="28">
  <img src="https://img.shields.io/badge/NumPy-4D77CF?style=for-the-badge&amp;logo=numpy&amp;logoColor=white" alt="NumPy" height="28">
</p>
<p>
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&amp;logo=fastapi&amp;logoColor=white" alt="FastAPI" height="28">
  <img src="https://img.shields.io/badge/React-087EA4?style=for-the-badge&amp;logo=react&amp;logoColor=white" alt="React" height="28">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&amp;logo=typescript&amp;logoColor=white" alt="TypeScript" height="28">
</p>
<p>
  <img src="https://img.shields.io/badge/MapLibre-396CB2?style=for-the-badge&amp;logo=maplibre&amp;logoColor=white" alt="MapLibre" height="28">
  <img src="https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&amp;logo=plotly&amp;logoColor=white" alt="Plotly" height="28">
  <img src="https://img.shields.io/badge/Tailwind_CSS-0F766E?style=for-the-badge&amp;logo=tailwindcss&amp;logoColor=white" alt="Tailwind CSS" height="28">
</p>

<p>
  <strong>English</strong> · <a href="README-ru.md">Русский</a> · <a href="README-ml.md"><strong>ML deep dive →</strong></a>
</p>
<p>
  <a href="#quick-start"><strong>Quick start</strong></a> · <a href="#screenshots">Explore the app</a> · <a href="README-ml.md">Read the research</a>
</p>
</div>

---

[Overview](#overview) · [Screenshots](#screenshots) · **[Quick start](#quick-start)** · [Project journey](#journey) · [Features](#features) · [Results](#results) · [Structure](#structure) · [Architecture](#architecture) · [Reproducibility](#reproducibility) · [Applications](#applications) · [Status](#status) · [Documentation](#documentation)

<a id="overview"></a>
## At a glance

| 666 intersections | 20 → 37 features | 727,938 reference observations | One local origin |
| --- | --- | --- | --- |
| Fixed Ottawa cohort | Engineered inputs → transformed inputs | Verified separately for loaded and retrained models | Compiled React UI + FastAPI API |

**The question:** with limited review capacity, which intersections should an analyst inspect first for the next day's reported collision risk?

This project combines rare-event classification, deterministic ranking and probability calibration with an actual application. It supports historical investigation and human review; it is not a live accident-prediction service or evidence that collisions were prevented.

<a id="screenshots"></a>
## The application in action

Real screens from the running application, using verified historical inputs and reports.

### Risk Explorer · Ottawa on the map

[![Live Ottawa map with real 2019 historical predictions, ranked intersections and TOP-20 outlines](docs/portfolio/screenshots/risk-explorer-map.png)](docs/portfolio/screenshots/risk-explorer-map.png)

*2019-01-02 historical replay · 666-intersection cohort · Calibrated LR · TOP-20. Colors show relative rank, not absolute safety.*

Map credits: [OpenFreeMap](https://openfreemap.org/) · [OpenMapTiles](https://www.openmaptiles.org/) · [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · City of Ottawa. Attribution is also retained in each map screenshot.

<table>
<tr>
<td width="50%" align="center">
<strong>Intersection details &amp; risk history</strong><br><br>
<a href="docs/portfolio/screenshots/risk-explorer-details.png"><img src="docs/portfolio/screenshots/risk-explorer-details.png" alt="Actual intersection details, 30-day probability history and selected map point" width="100%"></a>
<p><sub>2020-02-29 · Applied probability, rank and actual 30-day history.</sub></p>
</td>
<td width="50%" align="center">
<strong>Model Lab &amp; research diagnostics</strong><br><br>
<a href="docs/portfolio/screenshots/model-lab-overview.png"><img src="docs/portfolio/screenshots/model-lab-overview.png" alt="Actual 2019 KPI, precision-recall, calibration, coefficients and model comparisons" width="100%"></a>
<p><sub>2019 Independent Test · Real metrics and curves from verified sources.</sub></p>
</td>
</tr>
</table>

*Click any screenshot to inspect it at full resolution.*

<details>
<summary><strong>Explore four more screens: outcomes, experiments, calibration and features</strong></summary>

#### Observed outcomes · explicit opt-in

![Actual observed positives over the live map, captured/missed counts and daily precision/recall](docs/portfolio/screenshots/risk-explorer-outcomes.png)

*2020-02-29 · Seven observed positive intersection-days; two captured and five missed at TOP-20. Outcomes are off until explicitly enabled.*

#### Experiments · real controls, no staged training result

![Actual official reproduction and custom-experiment configuration forms](docs/portfolio/screenshots/model-lab-experiments.png)

*Frozen-model reproduction and configurable custom training share the existing local job manager. No training was launched for these captures.*

#### Calibration · show the drift

![Real 2020 reliability and temporal overprediction on the Calibration page](docs/portfolio/screenshots/model-lab-calibration.png)

*2020 Stress Test · Predicted/observed positives = 1.815; the interface exposes this limitation.*

#### Features · inspect all coefficients

![Features page displaying all 37 signed transformed model coefficients](docs/portfolio/screenshots/model-lab-features.png)

*All 37 transformed coefficients. Signed coefficients are diagnostics, not causal importance.*

</details>

Seven actual UI captures; no mockups, invented jobs or fabricated metrics. Map frames include contemporary geometry and historical derived predictions, with credits preserved. Source files, detailed prediction exports and user results are not bundled. Publication/content rights remain under review. [Image provenance](docs/portfolio/README.md) · [Data rights](docs/DATA_USAGE_AND_RIGHTS.md).

<a id="quick-start"></a>
## Quick start

**Observed toolchain:** Windows AMD64, 64-bit **CPython 3.11.7**, **Node.js 26.13.0**, **npm 11.20.0**. Install these prerequisites first. No manual environment activation or notebook execution is needed.

```bash
git clone https://github.com/GOGSIM/road-risk-intelligence.git
cd road-risk-intelligence
python scripts/bootstrap.py
python scripts/run_app.py
```

Open **http://127.0.0.1:8000**. FastAPI serves the production frontend and API on one origin; no separate Vite terminal is required. Ordinary launch never trains a model.

| Setup mode | Command | What it does |
| --- | --- | --- |
| Environment/UI only | `python scripts/bootstrap.py --skip-data` | No dataset acquisition/reconstruction; available aggregate analytics work with partial readiness |
| Verified local originals | `python scripts/bootstrap.py --local-data "C:\path to\verified research checkout"` | Exact-hash local import and reconstruction; not fresh network acquisition |
| Full local preparation | `python scripts/bootstrap.py` | Prepare dependencies/build and acquire missing approved inputs through the existing data workflow |

**Data are not bundled.** A clone excludes raw/processed snapshots, geography, detailed references and user results. Exact historical snapshots and provider availability are prerequisites; changed bytes are rejected. Default bootstrap cannot guarantee that every original snapshot remains available. It never silently retrains the official model.

```bash
python scripts/run_app.py --no-browser --port 8018
python scripts/run_app.py --stop --port 8018
```

Ctrl+C stops the owned application normally. An occupied port is reported; its process is not terminated. [Complete setup, exit codes and troubleshooting](docs/QUICK_START.md).

[↑ Back to top](#road-accident-risk-intelligence)

<a id="journey"></a>
## From historical data to a usable ML system

The documented journey starts with **Ottawa V2**:

1. **Define the decision unit.** A fixed cohort of 666 intersections and a binary next-day reported-collision target.
2. **Make data auditable.** Register 16 source snapshots, schemas and SHA-256 identities; reconstruct five processed datasets without silently replacing changed originals.
3. **Engineer as-of features.** Collision histories, historical traffic, target-date calendar and lagged weather; 20 final inputs with explicit availability/missingness rules.
4. **Validate in time.** Expanding-window folds within 2017, development/model selection in 2018, independent evaluation in 2019 and stress evaluation in 2020.
5. **Freeze and verify.** Select interpretable LR, calibrate its raw logit on 2018, preserve the artifact/config and check exact prediction/ranking equivalence.
6. **Extract reusable computation.** Move notebook computations into a framework-independent ML Core, with typed API contracts and validated resource loading.
7. **Build the analyst workflow.** Risk Explorer, Model Lab, explicit outcomes, CSV and isolated training jobs with real cancellation/recovery.
8. **Make launch repeatable.** Bootstrap, a single-origin launcher, partial readiness and separately recorded scientific/browser/platform checks.

The research is recorded in Ottawa notebooks **17–31**. Application engineering used **AI-assisted tooling**; verification supports actual behavior, not a claim that every application line was written manually.

<a id="features"></a>
## What you can do

| Workspace | Implemented capabilities |
| --- | --- |
| Risk Explorer | Historical 2019/2020 replay; calibrated LR or 365-day count baseline; complete ranking; TOP-5/10/20/50/100; synchronized map/list/card and search |
| Intersection details | Raw features/N/A, four history windows, collision/traffic/weather context, logit contributions and separate calibration |
| Outcomes and export | Outcomes off by default; captured/missed positives and daily metrics; CSV all/TOP-K/selected with separate outcomes opt-in |
| Model Lab | Actual reports, PR/ROC/reliability curves, coefficients, temporal validation and fixed TOP-20 diagnostic slices |
| Reproduction and experiments | Fresh frozen-classifier fit with restored calibration; four custom families, optional temporal CV, one owned subprocess, cancellation/recovery and isolated durable history |

Requested settings and the applied result are separate. Changing K reuses the ranking; custom models never replace the frozen Risk Explorer artifact. Missing datasets/model/geography/curves have independent actionable states. [Demo walkthrough](docs/DEMO_SCENARIO.md).

<a id="results"></a>
## Real results, including the difficult parts

Official model: **Calibrated Logistic Regression · `ottawa_v2_lr_01`**. Rounded from the [verified scorecard](reports/ottawa/final/final_model_scorecard.csv). Probability metrics are calibrated; AP is Average Precision, not PR-AUC. **2018 is development/in-sample calibration evaluation, not independent testing.**

| Metric | 2018 Development / Calibration | 2019 Independent Test | 2020 Stress Test |
| --- | ---: | ---: | ---: |
| Average Precision | 0.051825 | 0.056418 | 0.043150 |
| ROC-AUC | 0.837184 | 0.838782 | 0.844720 |
| Micro Recall@20 | 21.62% | 21.98% | 25.64% |
| Precision@20 | 6.99% | 7.61% | 5.48% |
| Brier score · calibrated | 0.009390 | 0.010027 | 0.006327 |

In 2019, TOP-20 reviews **3.003%** of intersections daily and captures **554 of 2,521** positive intersection-days. Historical risk captures **548**; the extra capture is modest despite LR's higher AP (0.056418 versus 0.051851). A positive observation is not a count of crashes.

In 2020, the mean predicted rate is **1.815×** the observed rate. Lower Brier under lower prevalence does not prove better calibration. The full scientific story—data/missingness, baselines, all K values and concentration—is in **[README-ml.md](README-ml.md)**.

<a id="structure"></a>
## Repository guide

```text
backend/                    FastAPI, resource validation, analytics, local job manager
frontend/                   React/TypeScript UI, typed client, MapLibre and Plotly
src/road_risk/ottawa/        Features, inference, ranking, evaluation and training
notebooks/                  Research; Ottawa V2 is documented in notebooks 17–31
configs/ottawa/             Frozen scientific configuration and manifests
configs/application/        Approved data-source and basemap decisions
artifacts/ottawa/           Trusted official model and metadata
reports/ottawa/             Aggregate reports, figures and provenance
scripts/bootstrap.py        Prepare application environment/assets/requested inputs
scripts/run_app.py          Start/stop one owned local application
scripts/verify_ottawa_core.py
                            Scientific equivalence and frozen retraining verifier
tests/                      Scientific/backend/data/job/launch tests
docs/                       Contracts, setup, methodology, ethics and evidence
docs/portfolio/             Actual aggregate-only UI captures and report figures
data/ · .runtime/ · experiments/user/
                            Local inputs/evidence/user results; ignored
```

<a id="architecture"></a>
## Architecture and trust boundaries

```mermaid
flowchart LR
    UI[React / TypeScript / MapLibre / Plotly] -->|same-origin localhost HTTP| API[FastAPI + compiled frontend]
    API --> Core[Ottawa ML Core]
    Core --> Frozen[Read-only artifact / config / validated data]
    API --> Reports[Verified read-only reports]
    API --> Worker[One local Python training subprocess]
    Worker --> Core
    Worker --> Store[Isolated local experiments]
    Prepare[Explicit data preparation] --> Frozen
```

The backend orchestrates existing ML computation; the frontend does not recalculate scores/metrics. Official research inputs are read-only and user artifacts live separately. Startup supports partial readiness and lazy loading. Browser basemap requests contain viewport resources, not research datasets. [Architecture](docs/ARCHITECTURE.md) · [REST API](docs/BACKEND_API.md).

<a id="reproducibility"></a>
## Reproduce and verify

| Boundary | What is established |
| --- | --- |
| Load frozen model | Trusted artifact/config/environment identities; no fit during normal inference |
| Verify predictions | Recorded comparisons over 727,938 aligned 2018–2020 observations per loaded/retrained model; original tolerances, exact daily order and all five K |
| Reproduce classifier training | Fresh 2017 preprocessing/classifier fit, restored frozen sigmoid, separate saved artifact and verification |
| Full raw-to-report research | Documented isolated workflow with calibrator refit; complete end-to-end execution/equivalence not verified |

With the required local inputs, inspect the verifier before running it:

```powershell
.\.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --help
.\.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --skip-retraining
```

The second command checks references/metrics, not a new training run. Saved-reference comparison and missing-reference artifact/aggregate fallback are different claims. [ML Core](docs/ML_CORE.md) · [Training](docs/MODEL_LAB_TRAINING.md) · [Full research workflow](docs/FULL_RESEARCH_REPRODUCTION.md).

<a id="applications"></a>
## Where this project is useful

- **Retrospective road-safety analysis:** explore how a fixed review budget changes the capture of reported positive intersection-days.
- **ML engineering education and portfolio review:** inspect temporal leakage prevention, probability calibration, frozen contracts and a real application over the research.
- **A template for a future decision-support study:** reuse data validation, ML Core, API and controlled experiments with properly licensed, newly validated data.

These are research/learning uses and potential directions—not verified municipal deployment, operational safety, fairness or geographic transfer. A new city or live operation needs fresh availability evidence and independent validation. Rankings alone should not drive automated consequential decisions.

<a id="status"></a>
## Verification status and limitations

**Implemented locally; final acceptance is still open.** Recorded Windows evidence includes 242 full Pytest and 105 Vitest, separately scoped 18 live functional + two performance browser scenarios and a later four-scenario targeted run. Those runs are not combined into a fictional single pass. These screenshots come from a separate real-browser capture check.

- **APP-10: BLOCKED.** TOP-K latency remains PARTIAL: 7/18 samples above 200 ms in the latest untraced fit benchmark; a single trace had 0/18 but was INCONCLUSIVE for the slow tail.
- **macOS/Apple Silicon: NOT_VERIFIED.** Windows evidence is not cross-platform certification.
- **Scientific limits:** fixed cohort, old traffic, one weather station, unknown operational reporting delays, calibration drift, concentrated selection, no proven causal/prevention effects or geographic generalization.
- **Publication limits:** source/layer/ECCC/derived-content rights and owner code-licence decisions remain unresolved. Source examples in notebooks 17–18 remain in current files/reachable history; existing public visibility is not clearance. The owner authorized publishing this documentation draft to Git; that does not constitute a release or resolve these rights questions.

[Verification](docs/TESTING_AND_VERIFICATION.md) · [Portfolio readiness](docs/PORTFOLIO_READINESS.md) · [Ethics & Privacy](docs/ETHICS_AND_PRIVACY.md) · [Data rights](docs/DATA_USAGE_AND_RIGHTS.md).

<a id="documentation"></a>
## Choose your next read

| Reader goal | Start here |
| --- | --- |
| Review the ML research deeply | **[README-ml.md](README-ml.md)** |
| Read this overview in Russian | **[README-ru.md](README-ru.md)** |
| Run the application | [Quick Start](docs/QUICK_START.md) |
| Walk through a short demo | [Demo scenario](docs/DEMO_SCENARIO.md) |
| Inspect contracts/computation | [Backend API](docs/BACKEND_API.md) / [ML Core](docs/ML_CORE.md) |
| Review data/geometry preparation | [Data Bootstrap](docs/DATA_BOOTSTRAP.md) / [Geography](docs/GEOGRAPHIC_DATA.md) |
| Review evidence and future work | [Portfolio readiness](docs/PORTFOLIO_READINESS.md) / [Backlog](docs/PRODUCTIONIZATION_BACKLOG.md) |

Source snapshots and detailed records are not redistributed here. Contains information licensed under the Open Government Licence – City of Ottawa. Based on Environment and Climate Change Canada data. No provider endorsement is implied; the linked rights review records unresolved questions.

[↑ Back to top](#road-accident-risk-intelligence) · [Русская версия](README-ru.md) · [ML deep dive](README-ml.md)
