<a id="ml-top"></a>
<div align="center">
<img src="docs/portfolio/brand/intersection-mark.svg" alt="Road Accident Risk Intelligence intersection mark" width="64" height="64">
<h1>Ottawa V2 — Machine Learning Deep Dive</h1>
<p><strong>A reproducible study of next-day reported collision risk at 666 Ottawa intersections.</strong></p>
<p><a href="README.md">← Application overview</a> · <a href="README-ru.md">Русская версия</a> · <strong>ML deep dive</strong></p>
</div>

---

[Research question](#question) · [Target and data](#data) · [Temporal protocol](#temporal) · [Features](#features) · [Preprocessing](#preprocessing) · [Model selection](#selection) · [Calibration](#calibration) · [Results](#results) · [TOP-K](#top-k) · [Interpretation](#interpretation) · [Error analysis](#errors) · [Reproducibility](#reproduction) · [Limitations](#limitations) · [Evidence index](#evidence)

**Want to run the application first? [Quick start →](README.md#quick-start)**

This document explains the Ottawa research, not a new experiment. Numeric tables come from the frozen configuration, provenance registries and saved reports linked beside each section. Original research files and tolerances are unchanged; charts added for this document re-express existing aggregates. The application overview and real UI screenshots live in [README.md](README.md).

<a id="question"></a>
## 1. Research question and main findings

The aim is to **prioritize a limited daily review budget**, not to classify every future collision with certainty. The outcome is rare: about 1.04% of evaluated intersection-days are positive in 2019, falling to 0.642% in 2020. A useful model must therefore be assessed against prevalence and a meaningful historical baseline, rather than celebrated for a large accuracy value on mostly negative rows.

The selected calibrated LR has 2019 AP **0.056418** (5.425× prevalence) and ROC-AUC **0.838782**. Its TOP-20 captures **21.98%** of positive intersection-days while selecting **3.003%** of the cohort each day. These results support retrospective prioritization within the studied cohort. They do not measure avoided collisions, causal effects, severity, municipal adoption or prospective operational benefit.

The difficult findings matter equally:

- Historical 365-day counts are competitive: 2019 TOP-20 captures 548 positives versus LR 554. LR does not win every K/period comparison.
- Absolute calibration deteriorates in 2020: predicted/observed positive frequency is about **1.815**.
- TOP-20 selection is concentrated: only 27 intersections in 2019 and 29 in 2020 ever enter the selected set.
- Common daily calendar/weather terms change probabilities but cannot reorder intersections within the day in this additive model when other inputs stay fixed.

The evidence below separates discrimination, calibration, prioritization and implementation verification. None substitutes for the others.

<a id="data"></a>
## 2. Target, sources and dataset contract

### Prediction unit

One observation is an **intersection-day** `(intersection_id, prediction_date)`. For issue date t, `target_date = t + 1 calendar day` and the target equals one if at least one reported eligible collision occurred at that intersection on the target date. Multiple eligible collisions still produce one positive label. Positive observations are therefore not crash counts.

The collision filter uses the registered source location categories `02 - Intersection related` and `03 - At intersection`, linked to the frozen cohort. IDs remain seven-character strings with leading zeros. They are alignment keys, not model features. Geographic coordinates are not among the 20 inputs.

### Source inventory

| Source family | Coverage / role | Registered snapshots |
| --- | --- | --- |
| City of Ottawa collisions | 2013–2020; historical event counts and binary targets | 8 annual files |
| City of Ottawa traffic | 2015–2016 measurements; traffic volumes and measurement age | 2 files |
| City of Ottawa intersection registry | Original identifier/attribute snapshot; cohort linkage | 1 file |
| ECCC OTTAWA INTL A | 2016–2020 daily weather; station 49568 / Climate ID 6106001 | 5 files |

The source registry, raw/processed schemas and SHA-256 identities are preserved in the [data manifest](configs/ottawa/data_manifest_v2.json), [raw manifest](reports/ottawa/provenance/raw_data_manifest.csv) and [source registry](reports/ottawa/provenance/data_source_registry.csv). Original acquisition timestamps are not established; later review dates are not original download dates.

APP-03 recorded exact acquisition of 16 raw snapshots and byte-identical reconstruction of five processed contracts: cohort, original development, extended development, independent 2019 and stress 2020. APP-09's later clone scenario imported 16 local originals; it was not fresh network acquisition. This documentation refresh acquired no research data.

A canonical dataset with damaged bytes is rejected even when a valid generated copy exists. Missing canonical files may resolve to exact-hash copies under `.runtime/preparation/generated/ottawa/`; raw CSV reads must not bypass those checks. [Data preparation](docs/DATA_BOOTSTRAP.md) · [Processed manifest](reports/ottawa/provenance/processed_data_manifest.csv).

Contemporary WGS84 geometry supports the map only. It does not enter the classifier or establish historical road-network continuity; the original X/Y attribute CRS is not inferred from that geometry. Redistribution rights remain a separate unresolved question. [Geographic contract](docs/GEOGRAPHIC_DATA.md) · [Rights inventory](docs/DATA_USAGE_AND_RIGHTS.md).

### Actual class balance

| Period / role | Observations | Positive intersection-days | Prevalence |
| --- | --- | --- | --- |
| Training 2017 | 242,424 | 2,470 | 1.019% |
| Development 2018 | 242,424 | 2,354 | 0.971% |
| Independent test 2019 | 242,424 | 2,521 | 1.040% |
| Temporal stress 2020 | 243,090 | 1,560 | 0.642% |

![Actual dataset sizes and rare-event prevalence by year](docs/portfolio/figures/data-profile.png)

*From the registered temporal protocol. Similar row counts do not imply a stable outcome distribution. No new model fit or metric experiment was performed for this figure.*

<a id="temporal"></a>
## 3. Temporal validation and leakage boundaries

The historical warm-up starts in 2013. Model preprocessing and the official classifier are fitted on 2017; 2018 supports development/model selection and sigmoid calibration. 2019 is independent frozen evaluation; 2020 is a temporal stress test. Holdouts were not used for original tuning. They have now been inspected, so future changes informed by them need fresh independent confirmation.

Each ordinary evaluation year uses target dates January 2–December 31:364 days in 2018/2019 and 365 in leap-year 2020. The 2017 training set also excludes the final prediction boundary: prediction 2017-12-31 would target 2018-01-01. The excluded gap has 666 rows and remains outside training/development.

### Three expanding-window folds, inside 2017 only

| Fold | Training condition | Validation conditions | Saved LR AP |
| --- | --- | --- | --- |
| 1 | target_date < 2017-07-01 | prediction_date ≥ 2017-07-01; target_date < 2017-09-01 | 0.052349 |
| 2 | target_date < 2017-09-01 | prediction_date ≥ 2017-09-01; target_date < 2017-11-01 | 0.064674 |
| 3 | target_date < 2017-11-01 | prediction_date ≥ 2017-11-01; target_date < 2018-01-01 | 0.068660 |

These are exact date predicates from [temporal_folds](src/road_risk/ottawa/modeling.py), not shuffled KFold. Training labels end before each validation prediction boundary. A fresh preprocessing pipeline is fitted within each fold. The selected `LR_02_Nonlinear` record has mean validation AP **0.061894**, standard deviation **0.008503** and beats historical risk in 3 folds. These CV results are not independent 2019 performance. [Saved CV results](reports/ottawa/logistic_extended_cv.csv).

### As-of feature availability

- Collision histories use event dates strictly before prediction date t. A rolling window is `[t − w, t)`; same-day events are excluded.
- Calendar features describe the known target day t+1.
- Weather observations are joined from t−2, which is target date minus3 days. This is a fixed historical availability rule, not a live forecast.
- Traffic values come from the pre-training 2015–2016 snapshot; measurement age is counted in calendar days.
- Target labels never enter inference features. Raw missing values remain visible as missing in the application, separately from model imputation.

Event dates do **not** prove operational ingestion/publication availability. Reporting-delay assumptions remain unverified. These temporal protections support the stated research contract, not an unrestricted claim of live deployability.

<a id="features"></a>
## 4. All 20 final engineered inputs

“Original features” in the application means inputs before the fitted transformer—not 20 raw source columns. The final registry includes the two selected log1p transforms and records the exact feature order.

| # | Feature | Group | Meaning / unit | Temporal availability |
| --- | --- | --- | --- | --- |
| 1 | `day_of_week` | Calendar | Day of week of the target date; 0-6 | Known at prediction time |
| 2 | `month` | Calendar | Month of the target date; 1-12 | Known at prediction time |
| 3 | `is_weekend` | Calendar | Target date falls on Saturday or Sunday; Binary | Known at prediction time |
| 4 | `historical_collision_count` | Collision History | Cumulative eligible collisions since history start; Collision count | Event dates strictly before prediction date |
| 5 | `collisions_7d` | Collision History | Eligible collisions during preceding 7 days; Collision count | Window ends before prediction date |
| 6 | `collisions_30d` | Collision History | Eligible collisions during preceding 30 days; Collision count | Window ends before prediction date |
| 7 | `collisions_90d` | Collision History | Eligible collisions during preceding 90 days; Collision count | Window ends before prediction date |
| 8 | `collisions_365d` | Collision History | Eligible collisions during preceding 365 days; Collision count | Window ends before prediction date |
| 9 | `aadt` | Traffic | Historical average annual daily traffic; Vehicles per day | 2015-2016 measurement snapshot |
| 10 | `truck_percentage` | Traffic | Historical truck share; Percent | 2015-2016 measurement snapshot |
| 11 | `pedestrian_volume` | Traffic | Historical measured pedestrian volume; Measurement-period count | 2015-2016 measurement snapshot |
| 12 | `bicycle_volume` | Traffic | Historical measured bicycle volume; Measurement-period count | 2015-2016 measurement snapshot |
| 13 | `traffic_measurement_age` | Traffic | Days since selected historical traffic measurement; Days | Measurement date precedes prediction date |
| 14 | `temperature_lag_2d` | Weather | Mean daily air temperature; Degrees Celsius | Prediction date minus 2 days |
| 15 | `precipitation_lag_2d` | Weather | Total daily precipitation; Millimetres | Prediction date minus 2 days |
| 16 | `snowfall_lag_2d` | Weather | Total daily snowfall; Centimetres | Prediction date minus 2 days |
| 17 | `is_freezing` | Weather | Lagged mean temperature at or below zero; Binary | Derived from lagged temperature |
| 18 | `weather_missing` | Weather | At least one required weather measurement is missing; Binary | Derived from lagged weather inputs |
| 19 | `log_aadt` | Traffic | Natural logarithm of one plus AADT; Log-transformed value | Derived from historical traffic snapshot |
| 20 | `log_historical_collision_count` | Collision History | Natural logarithm of one plus historical count; Log-transformed value | Derived from historical collision features |

Source: [ordered feature registry](reports/ottawa/provenance/final_feature_registry.csv). `log_aadt = ln(1 + aadt)` and `log_historical_collision_count = ln(1 + historical_collision_count)`. Negative/infinite transform inputs are rejected; NaNs remain missing until preprocessing. Pedestrian/bicycle volumes refer to a measurement period, not automatically a daily count. [Feature computation](src/road_risk/ottawa/features.py).

### Missingness is part of the contract

| Input | 2017 missing | 2019 missing | 2020 missing |
| --- | --- | --- | --- |
| temperature_lag_2d | 0.549% | 1.374% | 1.096% |
| precipitation_lag_2d | 0.275% | 0.275% | 0.274% |
| snowfall_lag_2d | 0.275% | 0.000% | 0.274% |
| is_freezing | 0.549% | 1.374% | 1.096% |
| weather_missing | 0.000% | 0.000% | 0.000% |

The remaining registered inputs have zero missing fraction in these three registry columns. A fully available `weather_missing` indicator does not mean all weather measurements exist: it can carry a true value while itself is nonmissing. An entirely absent station-day join can leave indicators NaN; the reusable feature logic preserves that distinction. Weather missingness is shared across the cohort on a given day, so many missing cells can arise from a small number of station days.

<a id="preprocessing"></a>
## 5. From 20 inputs to 37 transformed features

| Partition | Inputs | Fitted operations | Outputs |
| --- | --- | --- | --- |
| Numeric | 15 | Median imputation → StandardScaler for LR | 15 |
| Categorical | day_of_week, month | Most-frequent imputation → OneHotEncoder(handle_unknown=ignore) | 7 weekday +12 month columns |
| Binary | is_weekend, is_freezing, weather_missing | Most-frequent imputation | 3 |

The resulting **15 + 19 + 3 = 37** transformed columns match [artifact metadata](artifacts/ottawa/ottawa_v2_lr_01_metadata.json). Preprocessing is learned from training observations only and cloned for temporal folds/reproduction; no fitted state is reused in a new training pipeline.

The selected classifier highlights are `C=0.1`, `class_weight=balanced`, `solver=lbfgs`, `max_iter=1000`, `tol=1e-4`, seed 42. The full frozen configuration is authoritative, including its recorded library-specific fields; do not rewrite old parameters or dependencies to make a modern environment convenient. [Frozen configuration](configs/ottawa/frozen_model_config_v2.json).

The reusable factories retain family-specific preprocessing: LR scales numeric inputs; trees impute without scaling; HGB uses dense one-hot output and the recorded early-stopping choice. A feature-count comparison is therefore a comparison of the actual saved configurations, not a controlled claim that every family saw the identical feature subset.

<a id="selection"></a>
## 6. Model selection: competitive baselines, small margins

The final development comparison is a 2018 validation comparison—not fabricated holdout results for every family.

| Saved candidate | Inputs | Development AP | ROC-AUC | Mean temporal CV AP |
| --- | --- | --- | --- | --- |
| LogisticRegression_Optimized | 20 | 0.051825 | 0.837184 | 0.061894 |
| HistGradientBoosting_Optimized | 18 | 0.051694 | 0.836223 | 0.061876 |
| RandomForest_Optimized_Without_Weather | 13 | 0.050965 | 0.833292 | 0.063442 |
| HistoricalRisk_365d | N/A | 0.045945 | 0.816793 | N/A |
| DecisionTree_Temporal_Optimized | 18 | 0.045117 | 0.828941 | 0.052201 |
| DummyClassifier | N/A | 0.009710 | 0.500000 | N/A |

![Saved 2018 development model comparison](reports/ottawa/figures/final_development_model_comparison.png)

Source: [final development comparison](reports/ottawa/final/final_development_model_comparison.csv). LR's development AP is only slightly higher than HGB's. RF has the higher mean temporal CV AP in this table and uses 13 inputs after weather ablation. LR selection considered development AP, competitive CV, simplicity and interpretability; no statistical significance or universal superiority is claimed.

The selected LR nonlinear variant improves saved mean CV AP from 0.059658 for `LR_01_Original` to 0.061894 for `LR_02_Nonlinear`; extending to 24 or 26 features did not improve that mean. This is development-only evidence, not proof that the added terms cause a real-world benefit. [LR feature experiments](reports/ottawa/logistic_extended_cv.csv) · [Ensemble ablation](reports/ottawa/ensemble_feature_ablation_v2.csv).

Historical risk is a genuine count-based comparator. The development DummyClassifier and the holdout Constant_Training_Prior are separate saved baselines. Neither should be conflated with the theoretical random-selection expectation K/666.

2019/2020 comparisons include only frozen LR outputs and baselines actually evaluated there. No RF/DT/HGB holdout scores or XGBoost experiment are invented. [Independent/stress comparison](reports/ottawa/final/final_independent_model_comparison.csv).

<a id="calibration"></a>
## 7. Calibration: repairing raw probabilities, not improving ranking

For transformed feature vector φ(x), the classifier produces raw logit z and raw probability p_raw:

$$z = \beta_0 + \beta^T\phi(x), \qquad p_{raw}=\sigma(z).$$

The official sigmoid transformation is:

$$p_{cal}=\sigma(a z+b),\quad a=0.9409779249105468,\quad b=-4.780606708634855.$$

Its parameters were fitted on 2018 raw logits, with the original calibrator configuration preserved. The 2018 calibration metrics are evaluated on that same calibration period and are **in-sample**. The official reproducer restores a and b; it does not refit them.

Because a is positive, calibration preserves the score ordering mathematically; saved reports and verification establish the actual ranked outputs. It can substantially change Brier/log loss without changing AP/ROC-AUC or daily TOP-K. Class-balanced raw LR probabilities must not be interpreted as already calibrated event frequencies.
### Raw versus calibrated probability quality

| Period | Probability output | Mean predicted rate | Brier | Log loss |
| --- | --- | --- | --- | --- |
| 2018 | Raw | 35.534% | 0.199069 | 0.569998 |
| 2018 | Calibrated | 0.971% | 0.009390 | 0.046578 |
| 2019 | Raw | 37.771% | 0.219484 | 0.622391 |
| 2019 | Calibrated | 1.112% | 0.010027 | 0.049048 |
| 2020 | Raw | 38.684% | 0.229725 | 0.648115 |
| 2020 | Calibrated | 1.165% | 0.006327 | 0.034410 |

Sources: [2018 calibration metrics](reports/ottawa/calibration_metrics_2018.csv), [2019/2020 comparison](reports/ottawa/final/final_independent_model_comparison.csv). The raw class-balanced output is far above prevalence. Calibration improves these probability metrics considerably, but the frozen transformation does not guarantee future calibration.

![Saved observed prevalence versus mean calibrated probability across periods](reports/ottawa/figures/final_calibration_comparison.png)

*This saved figure compares annual observed and mean predicted rates; it is not itself a reliability diagram. In 2020, lower observed prevalence coexists with rising mean predicted probability.*

### Reliability bins and drift

The existing reliability tables use quantile bins with duplicate cut points dropped: **2018 bins are defined by raw logit; 2019/2020 bins by calibrated probability**. Switching the displayed raw/calibrated output does not silently redefine those bins. PR, ROC and reliability arrays come from verified saved references, or explicitly labelled inference over verified prepared data when references are absent. They are not smoothed or approximated on the frontend.

Calibration bias means `mean_probability − prevalence`; expected/observed ratio means `mean_probability / prevalence`. The 2020 ratio **1.814943** indicates substantial aggregate overprediction. This is a descriptive temporal shift, not evidence that a specific external event caused it. No holdout-based recalibration has been introduced to improve the reported result.

[↑ Contents](#ml-top) · [Application overview](README.md)

<a id="results"></a>
## 8. Official evaluation results

These are the calibrated frozen-model scorecard values. Rounding is for documentation only; inference/ranking uses full precision.

| Metric | 2018 Development / Calibration | 2019 Independent Test | 2020 Stress Test |
| --- | --- | --- | --- |
| Observations | 242,424 | 242,424 | 243,090 |
| Positive intersection-days | 2,354 | 2,521 | 1,560 |
| Prevalence | 0.971% | 1.040% | 0.642% |
| Average Precision | 0.051825 | 0.056418 | 0.043150 |
| AP / prevalence | 5.337× | 5.425× | 6.724× |
| ROC-AUC | 0.837184 | 0.838782 | 0.844720 |
| Precision@20 | 6.992% | 7.610% | 5.479% |
| Micro Recall@20 | 21.623% | 21.975% | 25.641% |
| Macro Recall@20 | 22.323% | 22.023% | 27.949% |
| Captured / missed positives | 509 / 1,845 | 554 / 1,967 | 400 / 1,160 |
| Mean calibrated probability | 0.971% | 1.112% | 1.165% |
| Brier score | 0.009390 | 0.010027 | 0.006327 |
| Log loss | 0.046578 | 0.049048 | 0.034410 |
| Calibration bias · probability units | -0.000000 | 0.000718 | 0.005230 |
| Expected / observed | 1.000000 | 1.069006 | 1.814943 |

Source: [final scorecard](reports/ottawa/final/final_model_scorecard.csv). The 2018 column includes calibration fitted on that same period. It must not be presented as an independent calibrated test.

### What each metric answers

- **Average Precision (AP):** precision weighted by recall increments along the actual ranked observations. It is not trapezoidal PR-AUC. The no-skill prevalence reference is important for this rare target.
- **AP lift:** AP divided by prevalence. The larger 2020 lift does not mean its AP is higher than 2019; prevalence is lower too.
- **ROC-AUC:** global discrimination across positives/negatives. It does not specify the usefulness of a small daily review budget or the accuracy of probabilities.
- **Precision@K:** fraction of selected intersection-days that are positive. With fixed K and a complete daily cohort, the mean daily precision also equals total captured / (days × K).
- **Micro Recall@K:** all captured positives / all positive intersection-days over the period.
- **Macro Recall@K:** average of per-day recall, excluding days with no positives because their recall is undefined. It need not equal micro recall.
- **Brier / log loss:** probability losses; lower is better on the same target distribution. Low prevalence can produce a numerically small Brier even for an uninformative model, so comparisons need baselines and calibration context.

Undefined denominators are `null`/N/A, not fabricated zeros. A binary confusion matrix based on TOP-20 describes that selection policy, not a probability threshold of 0.5. [Evaluation implementation](src/road_risk/ottawa/evaluation.py).

### Frozen model versus historical counts on holdouts

| Period | Ranking source | AP | ROC-AUC | Captured positives @20 |
| --- | --- | --- | --- | --- |
| 2019 | HistoricalRisk_365d | 0.051851 | 0.823504 | 548 |
| 2019 | LogisticRegression_Calibrated | 0.056418 | 0.838782 | 554 |
| 2020 | HistoricalRisk_365d | 0.035820 | 0.820083 | 382 |
| 2020 | LogisticRegression_Calibrated | 0.043150 | 0.844720 | 400 |

Higher LR AP does not translate into a large capture improvement at every fixed budget. Count scores have no Brier/log-loss/calibrated probability interpretation; empty fields in the saved comparison remain unavailable.

<a id="top-k"></a>
## 9. TOP-K as an explicit review budget

Every daily ranking contains **all 666** cohort intersections. Scores sort descending, then seven-character ID ascending to break ties. Ranks are 1–666; scores are never rounded before sorting. The displayed relative percentile is `1 − (rank − 1) / 665`, not the estimated event probability.

The historical baseline scores each intersection by `collisions_365d`; it does not require the classifier. The official ML score is calibrated probability. K changes selection and coverage, not the underlying scores/ranks or inference identity. The API's TOP-K operation reuses the applied ranking.

![Exact TOP-K budget and capture trade-offs for LR and the historical baseline](docs/portfolio/figures/top-k-tradeoff.png)

*Points are saved evaluation values at K = 5, 10, 20, 50, 100; connecting lines guide the eye. The theoretical random-selection expectation is K/666, not a newly run model or DummyClassifier result.*

### 2019: all five supported budgets

| K | Method | Coverage | Captured / missed | Precision | Micro recall | Macro recall | Precision lift |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | Historical 365d | 0.751% | 174 / 2347 | 9.560% | 6.902% | 7.097% | 9.193× |
| 5 | LR calibrated | 0.751% | 167 / 2354 | 9.176% | 6.624% | 6.067% | 8.824× |
| 10 | Historical 365d | 1.502% | 309 / 2212 | 8.489% | 12.257% | 12.335% | 8.163× |
| 10 | LR calibrated | 1.502% | 311 / 2210 | 8.544% | 12.336% | 12.034% | 8.216× |
| 20 | Historical 365d | 3.003% | 548 / 1973 | 7.527% | 21.737% | 21.697% | 7.239× |
| 20 | LR calibrated | 3.003% | 554 / 1967 | 7.610% | 21.975% | 22.023% | 7.318× |
| 50 | Historical 365d | 7.508% | 1043 / 1478 | 5.731% | 41.372% | 41.452% | 5.511× |
| 50 | LR calibrated | 7.508% | 1042 / 1479 | 5.725% | 41.333% | 41.507% | 5.506× |
| 100 | Historical 365d | 15.015% | 1491 / 1030 | 4.096% | 59.143% | 59.598% | 3.939× |
| 100 | LR calibrated | 15.015% | 1494 / 1027 | 4.104% | 59.262% | 59.862% | 3.947× |

Source: [2019 TOP-K report](reports/ottawa/final_test_top_k_2019.csv).

### 2020: all five supported budgets

| K | Method | Coverage | Captured / missed | Precision | Micro recall | Macro recall | Precision lift |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | Historical 365d | 0.751% | 117 / 1443 | 6.411% | 7.500% | 8.370% | 9.990× |
| 5 | LR calibrated | 0.751% | 123 / 1437 | 6.740% | 7.885% | 8.526% | 10.502× |
| 10 | Historical 365d | 1.502% | 230 / 1330 | 6.301% | 14.744% | 15.607% | 9.819× |
| 10 | LR calibrated | 1.502% | 226 / 1334 | 6.192% | 14.487% | 15.639% | 9.648× |
| 20 | Historical 365d | 3.003% | 382 / 1178 | 5.233% | 24.487% | 26.038% | 8.154× |
| 20 | LR calibrated | 3.003% | 400 / 1160 | 5.479% | 25.641% | 27.949% | 8.538× |
| 50 | Historical 365d | 7.508% | 677 / 883 | 3.710% | 43.397% | 45.401% | 5.781× |
| 50 | LR calibrated | 7.508% | 700 / 860 | 3.836% | 44.872% | 47.176% | 5.977× |
| 100 | Historical 365d | 15.015% | 936 / 624 | 2.564% | 60.000% | 61.818% | 3.996× |
| 100 | LR calibrated | 15.015% | 961 / 599 | 2.633% | 61.603% | 63.611% | 4.103× |

Source: [2020 TOP-K report](reports/ottawa/stress_test_top_k_2020.csv).

At K=20, the 2019 LR captures 554/2,521 positives, with 7.61% precision across 7,280 selected intersection-days. It misses 1,967 positives. In 2020 it captures 400/1,560 and misses 1,160. Increasing K increases review workload and capture, while usually reducing precision.

Historical counts capture **more** positives than LR at K=5 and K=50 in 2019 and at K=10 in 2020. These counterexamples are retained rather than hidden behind an aggregate “model wins” claim. No uncertainty interval or statistical significance is inferred from these point estimates.

The mathematical random expectation assumes uniform selection independent of the target: expected recall is K/666 and expected precision is prevalence. It is distinct from the **recorded** Dummy/constant-prior runs, whose tied scores are deterministically ordered by ID; their exact selected positives need not equal a random expectation.

[↑ Contents](#ml-top) · [Application overview](README.md)

<a id="interpretation"></a>
## 10. Interpreting the fitted model

### Coefficients, transformed units and odds ratios

A coefficient is associated with a transformed column. Numeric coefficients apply after median imputation and training-fitted scaling; categorical/binary columns follow their registered encoding. Raw odds ratio is `exp(beta_j)`; with the official positive sigmoid slope, calibrated coefficient is `a × beta_j` and its odds ratio is `exp(a × beta_j)`.

The calibration intercept changes the baseline, not the individual transformed coefficients. Correlated count/log-count terms, encoding choices and scaling prevent treating absolute coefficient size as universal feature importance. Neither coefficients nor local contributions establish causal effects.

![All transformed signed coefficients from the saved model diagnostic](reports/ottawa/figures/final_model_coefficients.png)

<details>
<summary><strong>All 37 transformed coefficients and their raw/calibrated odds ratios</strong></summary>

| Transformed feature | Original feature / group | Raw coefficient | Calibrated coefficient | Raw OR | Calibrated OR |
| --- | --- | --- | --- | --- | --- |
| numerical__log_historical_collision_count | log_historical_collision_count / Collision History | 1.194826 | 1.124305 | 3.302982 | 3.078076 |
| numerical__log_aadt | log_aadt / Traffic | 0.710777 | 0.668825 | 2.035572 | 1.951943 |
| binary__weather_missing | weather_missing / Weather | 0.508652 | 0.478630 | 1.663047 | 1.613862 |
| binary__is_freezing | is_freezing / Weather | 0.450116 | 0.423550 | 1.568495 | 1.527374 |
| categorical__month_3 | month / Calendar | -0.399962 | -0.376355 | 0.670345 | 0.686358 |
| binary__is_weekend | is_weekend / Calendar | -0.333562 | -0.313875 | 0.716367 | 0.730611 |
| categorical__month_5 | month / Calendar | -0.287969 | -0.270973 | 0.749785 | 0.762637 |
| categorical__day_of_week_0 | day_of_week / Calendar | -0.241079 | -0.226850 | 0.785779 | 0.797040 |
| categorical__day_of_week_6 | day_of_week / Calendar | -0.227706 | -0.214266 | 0.796358 | 0.807133 |
| numerical__aadt | aadt / Traffic | -0.213749 | -0.201134 | 0.807551 | 0.817803 |
| categorical__day_of_week_1 | day_of_week / Calendar | -0.144171 | -0.135662 | 0.865740 | 0.873138 |
| categorical__month_12 | month / Calendar | 0.133314 | 0.125446 | 1.142609 | 1.133654 |
| categorical__month_8 | month / Calendar | -0.130808 | -0.123087 | 0.877386 | 0.884186 |
| categorical__month_4 | month / Calendar | -0.119100 | -0.112071 | 0.887719 | 0.893981 |
| categorical__day_of_week_2 | day_of_week / Calendar | -0.108627 | -0.102215 | 0.897065 | 0.902835 |
| categorical__day_of_week_5 | day_of_week / Calendar | -0.105856 | -0.099608 | 0.899554 | 0.905192 |
| categorical__month_11 | month / Calendar | -0.105101 | -0.098898 | 0.900233 | 0.905835 |
| categorical__day_of_week_3 | day_of_week / Calendar | -0.091611 | -0.086204 | 0.912460 | 0.917407 |
| numerical__collisions_365d | collisions_365d / Collision History | 0.077412 | 0.072843 | 1.080487 | 1.075561 |
| numerical__temperature_lag_2d | temperature_lag_2d / Weather | 0.073309 | 0.068982 | 1.076063 | 1.071417 |
| categorical__month_7 | month / Calendar | -0.041202 | -0.038770 | 0.959636 | 0.961972 |
| categorical__month_9 | month / Calendar | 0.040250 | 0.037874 | 1.041071 | 1.038600 |
| categorical__month_1 | month / Calendar | -0.038444 | -0.036175 | 0.962286 | 0.964472 |
| numerical__snowfall_lag_2d | snowfall_lag_2d / Weather | 0.030055 | 0.028281 | 1.030511 | 1.028685 |
| numerical__pedestrian_volume | pedestrian_volume / Traffic | 0.027238 | 0.025630 | 1.027612 | 1.025961 |
| numerical__collisions_30d | collisions_30d / Collision History | 0.024046 | 0.022626 | 1.024337 | 1.022884 |
| categorical__month_10 | month / Calendar | 0.022965 | 0.021610 | 1.023231 | 1.021845 |
| categorical__month_2 | month / Calendar | -0.022538 | -0.021208 | 0.977714 | 0.979015 |
| numerical__collisions_7d | collisions_7d / Collision History | -0.022490 | -0.021163 | 0.977761 | 0.979060 |
| categorical__day_of_week_4 | day_of_week / Calendar | -0.018559 | -0.017464 | 0.981612 | 0.982688 |
| numerical__precipitation_lag_2d | precipitation_lag_2d / Weather | 0.015585 | 0.014665 | 1.015707 | 1.014773 |
| numerical__bicycle_volume | bicycle_volume / Traffic | -0.014286 | -0.013443 | 0.985816 | 0.986647 |
| categorical__month_6 | month / Calendar | 0.010987 | 0.010338 | 1.011047 | 1.010392 |
| numerical__collisions_90d | collisions_90d / Collision History | 0.004716 | 0.004438 | 1.004728 | 1.004448 |
| numerical__truck_percentage | truck_percentage / Traffic | 0.002512 | 0.002364 | 1.002515 | 1.002366 |
| numerical__historical_collision_count | historical_collision_count / Collision History | 0.002338 | 0.002200 | 1.002340 | 1.002202 |
| numerical__traffic_measurement_age | traffic_measurement_age / Traffic | 0.000635 | 0.000598 | 1.000636 | 1.000598 |

</details>

Source: [coefficient diagnostic](reports/ottawa/error_analysis/final_model_coefficients.csv). The table retains its saved absolute-coefficient ordering. Very large or small odds ratios require the same transformed-unit/encoding context; they do not justify interventions on their own.

### Exact local logit reconstruction

For one transformed row, a contribution is `phi_j(x) × beta_j`. The existing interpretation module groups these terms into Collision History, Traffic, Calendar and Weather:

$$z = \beta_0 + c_{history} + c_{traffic} + c_{calendar} + c_{weather},\qquad z_{cal}=a z+b.$$

The application exposes the raw intercept, reconstructed/actual raw logit and separate calibrated transformation. Verification checks numerical reconstruction before displaying it. The model may consume imputed values while the details panel still shows missing raw measurements as N/A; these are different views, not conflicting facts.

### Actual group-contribution diagnostics

| Period | Group | Mean raw-logit contribution | Mean absolute contribution | Mean within-day range |
| --- | --- | --- | --- | --- |
| 2019 | calendar | -0.308332 | 0.312887 | 0.000000 |
| 2019 | collision_history | 0.259057 | 1.154823 | 5.822784 |
| 2019 | traffic | 0.002032 | 0.420991 | 2.979115 |
| 2019 | weather | 0.161230 | 0.168773 | 0.000000 |
| 2020 | calendar | -0.307800 | 0.312731 | 0.000000 |
| 2020 | collision_history | 0.333981 | 1.184910 | 5.870444 |
| 2020 | traffic | 0.003050 | 0.421382 | 2.979115 |
| 2020 | weather | 0.129954 | 0.144880 | 0.000000 |

Source: [feature-group contribution report](reports/ottawa/error_analysis/final_model_feature_group_contributions.csv). These are aggregates of actual row contributions; they are not sums of absolute coefficients.

### Why common calendar/weather features cannot change within-day order

For a fixed day, calendar and weather inputs are identical across the cohort. Their additive contribution is a common constant `g_t`, so for intersections i and j, `(s_i,t + g_t) − (s_j,t + g_t) = s_i,t − s_j,t`. The positive sigmoid slope preserves this order. The common terms can move all absolute probabilities, but cannot reorder intersections that day when the remaining inputs are held fixed.

The [saved invariance diagnostic](reports/ottawa/error_analysis/daily_ranking_invariance.csv) reports matching order and maximum centered-logit difference about **1.78e-15** for both holdouts. This does not claim rankings stay constant over time: collision histories, measurement age and other intersection-specific inputs can change. It is a property of the frozen additive specification, not all nonlinear models.

<a id="errors"></a>
## 11. Error analysis and selection concentration

### TOP-20 policy outcomes

| Period | Captured positives | Selected negatives | Missed positives | Unselected negatives |
| --- | --- | --- | --- | --- |
| 2019 | 554 | 6,726 | 1,967 | 233,177 |
| 2020 | 400 | 6,900 | 1,160 | 234,630 |

Source: [error summary](reports/ottawa/error_analysis/error_summary.csv). “Selected negative” means no eligible reported collision on that target day, not that reviewing the intersection was useless or the location safe. “Unselected positive” is a missed positive observation under this budget.

### Repeated selection of a small subset

| Period | Ever selected | Never selected | Always selected | Positives at never-selected IDs | Share of all positives there |
| --- | --- | --- | --- | --- | --- |
| 2019 | 27 | 639 | 12 | 1811 | 71.837% |
| 2020 | 29 | 637 | 11 | 1039 | 66.603% |

![Saved TOP-20 selection concentration diagnostic](reports/ottawa/figures/intersection_selection_concentration.png)

Source: [intersection coverage](reports/ottawa/error_analysis/intersection_coverage_analysis.csv). In 2019, 639/666 intersections never enter TOP-20; 1,811 positive days occur at those never-selected IDs. Concentration is therefore an important limitation even when overall AP and captured positives improve over a baseline. No demographic fairness conclusion follows from this geographic/selection diagnostic.

The [missed-positive rank summary](reports/ottawa/error_analysis/missed_positive_rank_summary.csv) gives median missed ranks of **105** in 2019 and **104.5** in 2020, with worst ranks 572 and 599. The misses are not confined to observations just below rank 20.

### What the slice reports do—and do not—show

Notebook 27's saved diagnostics cover month/season/weekday, temperature/precipitation/snowfall, traffic volume/truck share, recent collision history/historical risk, and intersection concentration. API diagnostics preserve period, segment, observations, source, limitations and evaluation K.

These are **Fixed TOP-20 Analysis** outputs. Selecting K=5/50/100 elsewhere does not turn them into newly computed slices for that budget. Some segments have few positives or unavailable metrics; N/A stays N/A. Shared station-day weather missingness and historical traffic constrain interpretation. Slices are exploratory associations, not causal explanations, proven fairness or controlled comparisons.

[Error-analysis report directory](reports/ottawa/error_analysis/) · [Model Lab diagnostic semantics](docs/MODEL_LAB_ANALYTICS.md).

[↑ Contents](#ml-top) · [Application overview](README.md)

<a id="reproduction"></a>
## 12. Reproducibility, artifacts and implementation evidence

### Four different claims

| Level | Established boundary | What it does not establish |
| --- | --- | --- |
| Frozen inference | Trusted artifact/config, validated input identities and deterministic predictions | New training, live availability or geographic transfer |
| Prediction equivalence | Aligned saved-reference rows, probabilities, exact daily ranking/TOP-K, metrics and reliability bins | A new independent scientific test of the methodology |
| Frozen classifier reproduction | Fresh preprocessing/LR fit on 2017, restored fixed 2018 sigmoid, verification and separately saved result | Refitting the calibrator or reproducing every raw-to-report step |
| Full research reproduction | Documented isolated raw-to-report workflow, including fresh calibrator fit | A completely executed/equivalent run; that remains unverified |

### Recorded numeric equivalence

The existing APP-10 run uses **registered saved references in the original workspace**. Each model comparison spans 242,424 observations in 2018, 242,424 in 2019 and 243,090 in 2020: **727,938 unique reference observations**. Comparing multiple implementations against those same rows does not multiply the size of the scientific dataset.

| Compared implementation | Reference observations | Max absolute Δ raw logit | Max absolute Δ raw probability | Max absolute Δ calibrated probability | Daily order / TOP-K |
| --- | --- | --- | --- | --- | --- |
| Loaded artifact | 727,938 | 1.332e-15 | 1.110e-16 | 2.220e-16 | Exact; all five K |
| Fresh core retraining | 727,938 | 1.332e-15 | 1.110e-16 | 2.220e-16 | Exact; all five K |
| Isolated training worker | 727,938 | 1.066e-11 | 8.501e-13 | 1.768e-12 | Exact; all five K |

Original numerical tolerances are **rtol=1e-9, atol=1e-10**. Each run also checks aligned date/ID keys, aggregate metrics, baseline ranking and the saved reliability bins. “Equivalent” means these stated checks pass; it does not mean every floating-point operation is bit-identical across implementations. Source: [APP-10 scientific evidence](docs/audit/app10_verification.json), with worker/native-thread context retained separately from the core process.

The official job fits **242,424 training observations / 2,470 positives**, checks a fresh unfitted clone, restores the exact frozen calibration, and verifies all three evaluation periods before successful finalization. The existing recorded worker fit took about **1.969 s**, versus **35.702 s** total job elapsed in that particular Windows run. Those are different measurements, not universal latency promises. Reference validation and durable saving are part of the total job.

### How to run the existing verifier

With verified local datasets and detailed reference prerequisites:

```powershell
.\.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --help
.\.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --skip-retraining
```

The default, without `--skip-retraining`, also performs fresh frozen-classifier retraining:

```powershell
.\.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --output .runtime/verification/local-core.json
```

This is an explicit potentially expensive check, not a startup step. No training was run for this README refresh. The CLI's registered-reference prerequisites remain distinct from the application's honest fallback when detailed references are absent.

In a clean clone, ignored detailed references may be missing even when aggregates exist. APP-08's reproduction can explicitly distinguish **registered-reference comparison**, **comparison to the trusted original artifact on verified prepared data**, and **saved aggregate checks**. An artifact fallback is useful but must never be labelled a direct comparison to absent reference rows. [ML Core](docs/ML_CORE.md) · [Training and fallback semantics](docs/MODEL_LAB_TRAINING.md).

### Environment and identity

The observed research/application environment is Windows AMD64, CPython 3.11.7. Key original ML pins are scikit-learn 1.9.1, NumPy 2.4.6, pandas 3.0.6, SciPy 1.17.1 and joblib 1.6.0; the complete nine direct pins and historical Windows lock remain unchanged. Version numbers describe the recorded environment, not compatibility with arbitrary current packages or macOS.

| Frozen resource | SHA-256 |
| --- | --- |
| `artifacts/ottawa/ottawa_v2_lr_01.joblib` | `4ddcab1db1c91ce3e74c2c92f426f9c74ffff7bd51b98e30c20aa723cbdd145b` |
| `configs/ottawa/frozen_model_config_v2.json` | `2edf624e65c86d15cc97be52a371509a4077ce3fb3c013211699c7c7c98d6b20` |

Trusted configuration/registries authorize model loading; arbitrary uploaded Joblib is not accepted. The original source-file SHA-256 and a selected training-table fingerprint describe different objects and are not interchangeable. Applied prediction identity binds data/model/config/date/method, while K is only a selection view. Restart/eviction can invalidate session prediction IDs; the UI requests explicit reapplication rather than silently substituting another result.

[ML requirements](requirements-ottawa.txt) · [Historical Windows lock](requirements-ottawa-lock-win32-py311.txt) · [Backend requirements](requirements-backend.txt) · [Frozen metadata](artifacts/ottawa/ottawa_v2_lr_01_metadata.json).

### Controlled custom experiments

The implemented local experiment system supports the existing Logistic Regression, Decision Tree, Random Forest and Histogram Gradient Boosting factories. It reuses frozen feature ordering, validated group dependencies, fresh preprocessing and the same 2017/2018 development split. Optional CV uses the three training-year folds above; custom training receives no 2019/2020 holdout dataset. Custom probability metrics are **raw**; the official sigmoid is not applied to another model family.

The backend permits one owned training subprocess, bounded hyperparameters, one native/estimator thread as configured, actual cancellation and durable isolated records. Concurrency conflict, restart recovery, artifact finalization and exports are engineering checks around the same ML Core, not a second training implementation. Custom models do not replace the frozen Risk Explorer artifact. [Training protocol/API](docs/MODEL_LAB_TRAINING.md).

### Application verification is a separate boundary

Recorded Windows evidence includes **242 full Pytest**, **105 Vitest**, and separately scoped **18 functional live + two performance** browser scenarios followed by a later **four-scenario targeted run**. They are not added into a fictitious single browser run. An earlier README refresh added a separate **one-test real production browser capture** over aggregate analytics. A later visual-presentation pass adds separately passing real replay/map/detail/outcome and experiment-form captures; no training was started. [Image provenance](docs/portfolio/README.md) distinguishes those scopes.

The latest untraced fit TOP-K benchmark had median **195.6 ms**, maximum **251.7 ms**, with **7/18** samples above the 200 ms target. A bounded trace recorded no exceedances but did not reproduce that tail; the diagnostic conclusion is **INCONCLUSIVE**, not a performance fix. TOP-K performance remains **PARTIAL**. macOS/Apple Silicon remains **NOT_VERIFIED**, and **APP-10 remains BLOCKED**. These engineering limits do not invalidate the registered reference comparison, but they prevent declaring final application acceptance.

<a id="limitations"></a>
## 13. Scientific and use limitations

| Limitation | Consequence / next evidence needed |
| --- | --- |
| Reported eligible collisions only | Unreported collisions and broader safety/near-miss outcomes are outside the target; reporting completeness and latency need operational study |
| Fixed cohort of 666 intersections | Missing/new/intervention-modified locations and the wider network are outside validated coverage; no geographic generalization is established |
| Historical traffic measurements, 2015–2016 | Traffic drift and measurement-period differences limit present-day interpretation; new data requires as-of validation |
| One weather station and fixed lag | No intersection-specific microclimate claim; missing station days affect all intersections |
| Development selection and in-sample 2018 calibration | 2018 cannot be advertised as independent calibrated performance; further tuning after reading holdouts needs a new external test |
| 2020 calibration shift | Absolute probabilities overpredict despite useful ranking; prospective monitoring/recalibration needs independent validation |
| Concentrated TOP-K selection | High global metrics do not ensure broad coverage; review selection coverage and missed positives as well as AP |
| No confidence intervals/significance study | Small model-to-baseline differences are descriptive, not proven superiority |
| No causal or prevention study | Coefficients/rankings do not show what intervention would prevent a collision or establish policy benefit |
| Contemporary display geometry | Map points do not prove historical junction continuity; original X/Y CRS is not inferred |
| Publication rights unresolved | Open access is not blanket redistribution permission; source samples in notebook history, ECCC downstream terms and layer-specific review remain open |
| Platform/performance acceptance incomplete | Windows evidence does not certify Apple Silicon or a universal sub-200 ms TOP-K update |

The appropriate current use is historical exploration, methodology review and ML engineering education with permitted local data and human oversight. It is not a validated automated enforcement, resource-allocation or operational public-safety system. Estimated probability, relative percentile, count score and observed outcome are different concepts throughout the application.

[Ethics & Privacy](docs/ETHICS_AND_PRIVACY.md) · [Data usage/rights](docs/DATA_USAGE_AND_RIGHTS.md) · [Productionization backlog](docs/PRODUCTIONIZATION_BACKLOG.md) · [Current acceptance](docs/PORTFOLIO_READINESS.md).

<a id="evidence"></a>
## 14. Evidence and reading map

| Question | Primary local source |
| --- | --- |
| What exactly is frozen? | [Model config](configs/ottawa/frozen_model_config_v2.json), [artifact metadata](artifacts/ottawa/ottawa_v2_lr_01_metadata.json), [environment](configs/ottawa/environment_v2.json) |
| Where did inputs come from? | [Source registry](reports/ottawa/provenance/data_source_registry.csv), [data manifest](configs/ottawa/data_manifest_v2.json), [preparation](docs/DATA_BOOTSTRAP.md) |
| What are the split/features? | [Temporal protocol](reports/ottawa/provenance/temporal_data_protocol.csv), [ordered registry](reports/ottawa/provenance/final_feature_registry.csv), [feature code](src/road_risk/ottawa/features.py) |
| Why this model? | [Development comparison](reports/ottawa/final/final_development_model_comparison.csv), [temporal LR CV](reports/ottawa/logistic_extended_cv.csv), [independent comparison](reports/ottawa/final/final_independent_model_comparison.csv) |
| Where are final numbers? | [Scorecard](reports/ottawa/final/final_model_scorecard.csv), [2019 TOP-K](reports/ottawa/final_test_top_k_2019.csv), [2020 TOP-K](reports/ottawa/stress_test_top_k_2020.csv) |
| How are metrics/ranks computed? | [Evaluation](src/road_risk/ottawa/evaluation.py), [ranking](src/road_risk/ottawa/ranking.py), [verification](src/road_risk/ottawa/verification.py) |
| What are the interpretation/error limitations? | [Diagnostics](reports/ottawa/error_analysis/), [Model Lab](docs/MODEL_LAB_ANALYTICS.md) |
| What do new images represent? | [Local asset provenance](docs/portfolio/README.md); original saved figures remain unchanged |
| What has actually been checked? | [APP-10 audit](docs/audit/app10_verification.json), [verification report](docs/TESTING_AND_VERIFICATION.md), [APP-11 local preparation](docs/audit/app11_preparation.json) |
| How do I run or reproduce it? | [Quick Start](docs/QUICK_START.md), [ML Core](docs/ML_CORE.md), [frozen training](docs/MODEL_LAB_TRAINING.md), [isolated full research workflow](docs/FULL_RESEARCH_REPRODUCTION.md) |

The Ottawa research is documented in notebooks **17–31**, including development, calibration, holdout evaluation, interpretation, audit and manifests. The reusable module supplies framework-independent computation; FastAPI/React make the results inspectable without requiring a notebook session. Research authorship and AI-assisted application engineering are distinguished in the [overview](README.md#journey).

Contains information licensed under the Open Government Licence – City of Ottawa. Based on Environment and Climate Change Canada data. No provider endorsement is implied. Local documentation assets remain a draft pending publication/content review; no raw snapshots, detailed predictions, geometry or user artifacts were added for this document.

[↑ Back to top](#ml-top) · **[Application overview](README.md)** · **[Русская версия](README-ru.md)** · [Quick start](README.md#quick-start)
