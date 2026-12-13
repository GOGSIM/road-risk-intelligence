# Portfolio assets — local documentation draft

[English overview](../../README.md) · [Русская версия](../../README-ru.md) · [ML deep dive](../../README-ml.md)

Prepared **2026-12-13**, Europe/Moscow, after the owner's explicit request for three READMEs and real application screenshots. These are local draft materials. Their initial creation did not authorize delivery. The owner subsequently authorized commit/push of the reviewed draft; final release and third-party rights clearance remain separate. [Rights inventory](../DATA_USAGE_AND_RIGHTS.md) · [Readiness](../PORTFOLIO_READINESS.md).

## Real application screenshots

The three PNGs are unaltered screenshots of the actual compiled React application served by the existing integrated FastAPI launcher on a single localhost origin. Capture used Windows AMD64, Chromium **159.0.8154.6**, viewport **1600 × 1100**. No design mockup was used.

| Image | Actual content | Source / inspection |
| --- | --- | --- |
| `model-lab-overview.png` | 2019 Independent Test, real KPI, PR/reliability curves, coefficients and comparisons | Verified report/API responses; chart loading completed before capture |
| `model-lab-calibration.png` | 2020 Stress Test calibration and temporal drift | Actual calibrated reliability view; overprediction remains visible |
| `model-lab-features.png` | All 37 transformed coefficients | Real Features page, scrolled to show the full signed chart |

A separate real-browser capture test passed **1/1**, with no failed/skipped tests or page errors. It verified period labels, 20 original inputs, 37 coefficients and absence of geometry/tile, prediction-record, user-experiment or training requests. Browser tracing/video were off; only the three requested images were saved here. The owned launcher was stopped normally. Logs/test code remain ignored private evidence.

The frames contain aggregate metrics/model diagnostics. They contain no raw event rows, individual prediction records, map tiles/geometry, credentials, private filesystem paths or user results. Aggregate derivation and third-party/source notices still need publication review; absence of map imagery is not blanket rights clearance. Risk Explorer/map and experiment screenshots remain withheld pending the separate content/rights review. No external capture or rendering service was used.

## New report-based figures

| Image | Exact saved inputs | Display transformation |
| --- | --- | --- |
| `data-profile.png` | [Temporal protocol](../../reports/ottawa/provenance/temporal_data_protocol.csv) | Existing observations/positives and prevalence shown by period |
| `top-k-tradeoff.png` | [2019 TOP-K](../../reports/ottawa/final_test_top_k_2019.csv), [2020 TOP-K](../../reports/ottawa/stress_test_top_k_2020.csv) | Existing LR/historical micro recall against coverage, all five K; separate theoretical K/666 reference |

Figures were rendered locally with the existing Matplotlib 3.11.2. Percent display and connecting lines are presentation choices, not new experiments, smoothing, changed scientific arrays or a model fit. Original reports/figures are untouched. Theoretical random selection is explicitly not DummyClassifier.

## File identity

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| [data-profile.png](figures/data-profile.png) | 120,637 | `f725a56237f3f3d64658a783dc1b61432fd6f940ca757d688dd0041fc2e9a261` |
| [top-k-tradeoff.png](figures/top-k-tradeoff.png) | 198,327 | `937779fdfe5ef1f1fb050802a3db727cb44253e2405c08fcb0ef1970fc22dc68` |
| [model-lab-calibration.png](screenshots/model-lab-calibration.png) | 110,389 | `088bbd67acea06ea42466014640caaa0e020538b742f51d868a06f78ce002a1b` |
| [model-lab-features.png](screenshots/model-lab-features.png) | 84,627 | `ffc1e3219b8ffe71a189c64b454482b45b8248b269fd4baa9929167416a2b2a3` |
| [model-lab-overview.png](screenshots/model-lab-overview.png) | 121,284 | `d6d93e522b3762b23d48420d99c2bafb1985d30ebe0739ca58bcdd18bf50a793` |

README-ml also embeds the existing saved development-comparison, annual calibration-comparison, coefficient and selection-concentration figures directly from `reports/ottawa/figures/`; they were inspected and not regenerated or copied. The annual calibration-comparison figure shows observed/mean rates, not a reliability diagram.

## README presentation references

Reviewed upstream examples: [Made With ML](https://github.com/GokuMohandas/Made-With-ML), [Evidently](https://github.com/evidentlyai/evidently), [Streamlit](https://github.com/streamlit/streamlit). The resulting layout uses a clear project promise, real visual evidence, a short launch path and links to deeper technical material. No upstream copy, screenshots, logos or dependency/code fragments were imported.

Contains information licensed under the Open Government Licence – City of Ottawa. Based on Environment and Climate Change Canada data. No provider endorsement or resolved publication clearance is implied.
