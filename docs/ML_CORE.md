# Ottawa V2 reusable ML Core

Implemented in APP-02 under `src/road_risk/ottawa/`. The package extends the
existing `road_risk` distribution and preserves Toronto V1. It uses no FastAPI,
Pydantic or frontend in its computations. APP-03 adds separate explicit network/
preparation adapters described in [DATA_BOOTSTRAP.md](DATA_BOOTSTRAP.md); they
do not change the ML mathematics. Imports do not load
project data/artifacts or fit models. See [architecture](ARCHITECTURE.md),
[status](IMPLEMENTATION_STATUS.md) and [verification evidence](audit/app02_verification.json).

## Modules and sources

| Module | Public operations | Research sources |
| --- | --- | --- |
| `configuration.py` | `load_context`, `load_official_model`, `validate_context`, `validate_artifact`, `sha256`, `verify_hash`; explicit context/model dataclasses and domain exceptions | Frozen metadata/manifests, notebooks 29–31, existing verifier |
| `data.py` | `load_cohort`, `load_dataset`, `load_reference`, `validate_dataset`, `daily_batch`, `available_dates` | 18/25 loaders, schema/provenance registries, verifier |
| `features.py` | `historical_features`, `calendar_features`, `restore_traffic_snapshot`, `traffic_features`, `weather_features`, `nonlinear_features` | Pure computations from 18/22/25 |
| `inference.py` | `predict`, `predict_day`, `calibrate` | Notebook 29 frozen inference expression |
| `ranking.py` | `rank_daily`, `select_top_k`, `top_k_subset` | 19/23/26/29 daily ordering, percentiles and selection |
| `evaluation.py` | `evaluate`, `evaluate_top_k`, `curves`, `reliability_table` | Metric definitions from 19/23/24/26 |
| `interpretation.py` | `coefficients`, `contributions`, `daily_invariance` | Notebook 27 fitted coefficient mapping and additive decomposition |
| `modeling.py` | `split_development`, `temporal_folds`, `feature_selection`, `build_pipeline`, `temporal_cross_validate`, `retrain_official`, `train_custom` | 19–23 factories/folds, 29–30 frozen retraining |
| `verification.py` | `verify_registered_files`, `verify_period`, `verify_research` | Registered references, scorecard, TOP-K, coefficient, reliability and CV reports |

Notebook display/export cells, charts and orchestration were not copied. The
original independent `scripts/verify_ottawa_artifact.py` remains unchanged; the
new core verifier checks the extracted implementation instead of replacing that
independent reference. The package exports common loading/inference/ranking
operations; other functions are imported from their modules.

## Configuration and artifact trust

`load_context()` resolves the repository from its own file location, not the
working directory. An optional root means a separately trusted checkout. It
loads the frozen configuration, artifact/environment/data metadata and feature
registry, checks registered configuration/requirements/registry hashes and
cross-checks model identity, ordered features, groups, preprocessing partitions,
calibration, positive class, horizon, cohort and temporal periods.

`load_official_model(context)` accepts no arbitrary artifact path. It checks the
recorded artifact/config SHA-256 and exact scikit-learn compatibility before
Joblib loading, then checks dictionary format, fitted pipeline/estimator types,
feature/class order and parameters. A checksum identifies expected bytes; it does
not make metadata from an untrusted repository or arbitrary pickle safe.
Errors raise `IntegrityError`, `EnvironmentMismatch` or `ContractError`, rather
than retraining or replacing anything. Missing local files raise `FileNotFoundError`.

## Dataset and feature contracts

Prepared dataset aliases are `development`, `extended`, `test` and `stress`;
exact registered filenames also work. Cohort loading is a separate operation.
Loaders verify registered snapshot bytes, column order/schema, row counts,
binary target, dates, positive counts and complete fixed-cohort days. The source
CSV column order need not equal model feature order: inference always selects
the ordered feature list from the frozen contract.

IDs are seven-digit strings with leading zeros. `prediction_date` and
`target_date` are timezone-free midnight timestamps exactly one day apart.
Intersection-day keys must be unique. Feature columns are numerical; legitimate
NaN values are allowed for the official imputers. Infinity, invalid ranges,
nonintegral calendar/count values and invalid targets are rejected.
`validate_dataset(..., cohort=ids, complete_days=True)` requires each date to
contain the complete cohort; a subset is never silently treated as an official day.

`predict` supports a bare ordered-feature table or a table with all three metadata
columns. It ignores `target` entirely and does not return it. It validates feature/
metadata shape without implicitly reading a cohort file. For official data-backed
daily operation use `predict_day`; it verifies cohort membership and all 666 rows.
Generic `daily_batch` takes explicit cohort IDs and an explicit `date_kind` of
`prediction` (default) or `target`. `available_dates` reports actual observed dates.
Functions preserve row order/index and do not mutate inputs.

The 20 input features and their groups come from the frozen configuration and
registry; no second feature configuration was created. Pure feature functions
accept normalized eligible event/measurement tables and return only computed
columns aligned with the supplied grid:

- History counts event rows strictly before prediction date; rolling windows are
  `[prediction_date - window, prediction_date)`, with windows 7/30/90/365 days.
- Calendar describes target date. The two nonlinear transforms use `log1p`.
- Traffic is a fixed pre-training measurement snapshot. Pass `frozen_before`
  derived from the official training year; future measurements and duplicate
  snapshot IDs are rejected. Measurement age advances with prediction date.
- Weather input has `weather_date` and the three normalized lag-feature column
  names. Values are joined from prediction date minus two days. Freezing and
  missingness are computed before joining, preserving the notebook behavior:
  a completely absent station day produces NaN indicators for later imputation.

Eligibility filtering, source acquisition, target/grid reconstruction and
raw-to-processed workflow orchestration remain APP-03 work. Integration tests
normalize existing raw inputs solely to check these pure computations; they do
not export new datasets.

## Minimal usage

From the repository root in PowerShell, use the existing environment and source
layout (or an independently installed package). No editable installation was
needed for verification:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe
```

```python
from road_risk.ottawa import (
    load_context, load_official_model, load_dataset, load_cohort,
    predict_day, rank_daily, select_top_k, top_k_subset,
)

context = load_context()
model = load_official_model(context)
dataset = load_dataset(context, "test")
predictions = predict_day(model, dataset.drop(columns="target"), "2019-01-02",
                          date_kind="target")
ranking = rank_daily(predictions, cohort=load_cohort(context))
selected = select_top_k(ranking, 20)  # all 666 rows plus selection/coverage
top20 = top_k_subset(ranking, 20)    # exactly 20 rows per day
```

Inference returns metadata when supplied, raw logit, raw probability and frozen
sigmoid-calibrated probability. It uses the original expression and exact slope/
intercept, never `fit`. Single-row, batch, reordered input columns and target-free
tables are tested. Pipeline fitted state is preserved.

## Ranking, baseline and evaluation

`rank_daily` sorts separately within each prediction day by descending score and
ascending string ID. Ranks start at 1; `risk_percentile = 1 - (rank-1)/(N-1)`.
For N=1 the percentile is 1.0. Percentiles are relative ranks, not probabilities.
Pass the official cohort for complete-day validation. TOP-K only reads an existing
ranking: K is any integer in `[1, N]`; the application-specific allowed values
5/10/20/50/100 remain a future backend concern. Coverage is K/N. Changing K cannot
trigger inference through these APIs.

For the historical baseline, select a complete day with `daily_batch`, then call
`rank_daily(day, method="historical", cohort=ids)`. Scores are unmodified
`collisions_365d` counts, explicitly labelled `score_kind="count"`. Custom raw
probabilities use `rank_daily(..., probability_kind="raw")`; the default official
method uses calibrated probabilities. Equal Dummy scores are deterministic
ties, not a random-selection experiment. No theoretical random baseline was added.

```python
from road_risk.ottawa.evaluation import evaluate, evaluate_top_k, curves

# target must already be aligned with the prediction rows.
observed = dataset.loc[dataset.prediction_date.eq("2019-01-01"), "target"]
metrics = evaluate(observed, predictions.calibrated_probability,
                   probabilities=predictions.calibrated_probability)
ranked_with_outcomes = ranking.merge(
    dataset[["intersection_id", "prediction_date", "target_date", "target"]],
    on=["intersection_id", "prediction_date", "target_date"], validate="one_to_one",
)
top_k_metrics = evaluate_top_k(ranked_with_outcomes)
curve_data = curves(observed, predictions.raw_logit,
                    probabilities=predictions.calibrated_probability)
```

`evaluate` separates ranking scores from explicitly supplied probabilities.
Historical counts never implicitly receive Brier/log-loss/calibration metrics.
AP lift is AP/prevalence; calibration bias is mean probability minus prevalence;
expected/observed ratio is mean probability/prevalence. Undefined values are
`numpy.nan`: AP/lifts/recalls with no positives, ROC-AUC with one class, log loss
with one observed class. Brier/mean/bias remain defined for a single class.
TOP-K precision averages every day, micro recall pools positives and macro recall
excludes no-positive days. Captured/missed counts and coverage are returned.

`curves` returns scikit-learn PR/ROC arrays and quantile calibration points.
Undefined PR/ROC curves return `None`; PR thresholds are one shorter than its
precision/recall arrays. `reliability_table` reproduces the saved `pd.qcut(q=10,
duplicates="drop")` protocol exactly: bin `raw_logit` for 2018 and
`calibrated_probability` for 2019/2020. A constant binning score produces an empty
notebook-style table, not fabricated bins. These APIs produce no plots.

## Interpretation

`coefficients(model)` uses fitted preprocessor column names to map 37 coefficients
to the 20 source features and four registry groups. It returns raw/calibrated
coefficients and odds ratios. `contributions(model, rows)` returns additive raw
logit group contributions, raw intercept, reconstructed logit, actual raw logit
and a separately calculated calibrated logit. Reconstruction is asserted at the
original numerical tolerances. These are associations, not causal importance.

`daily_invariance` measures within-day common calendar/weather contribution
variation and compares exact order with/without those terms. It reports exact
order-position differences, including floating-point tie effects if any, without
rounding scores. All three real reference periods had zero ordering mismatches.

## Training and temporal validation

`split_development` requires the original training/development period, rejects
holdout years, and returns training, development and boundary-gap tables. Training
has target date before 2018-01-01; development starts with prediction date
2018-01-01. The 666 prediction rows for 2017-12-31 remain excluded.
`temporal_folds` uses the actual July–August, September–October and November–December
2017 windows. Training targets precede validation prediction starts; validation
targets precede the following boundary. Indices are positional within training.
`temporal_cross_validate` fits fresh preprocessing inside every fold, with no
shuffle or holdout access. Real LR fold AP and mean ROC-AUC match the saved CV report.

```python
from road_risk.ottawa.modeling import retrain_official, train_custom

fresh = retrain_official(model)
development = load_dataset(context, "extended")
experiment = train_custom(
    context, development, "decision_tree",
    parameters={"max_depth": 5, "min_samples_leaf": 100, "class_weight": "balanced"},
    groups=["Calendar", "Collision History", "Traffic", "Weather"],
    temporal_cv=True,
)
```

Official retraining clones the trusted pipeline, verifies that no fitted state
survives cloning, fits only the original 242,424 training rows/2,470 positives and
restores frozen calibration. It returns a separate in-memory `OfficialModel` and
never overwrites the official artifact or scorecard. It is classifier retraining
with restored calibration, not new calibration fitting or full research reproduction.

Custom families are `logistic_regression`, `decision_tree`, `random_forest` and
`hist_gradient_boosting`. Factories reproduce notebook preprocessing: LR median
imputation/scaling, tree median imputation without scaling, most-frequent binary
and categorical imputation, one-hot encoding, dense HGB input, disabled HGB early
stopping. RF uses one worker to bound local resources. Named parameters have an
explicit allowlist/type/range validation; arbitrary estimator imports are rejected.
Feature groups select a frozen-order subset. Nonlinear terms require their
corresponding selected traffic/history groups; an empty selection fails.

`TrainingResult` includes the fitted pipeline, ordered features, classifier
configuration, fit duration, raw-probability development/TOP-K metrics, optional CV,
seed/environment metadata and an input-table fingerprint. The latter hashes a
defined UTF-8/LF selected-column CSV representation and is explicitly distinct
from the registered source-file hash. No official calibrator is attached to custom
models. No model selection uses 2019/2020. All training results remain in memory;
jobs, cancellation, experiment persistence and export belong to APP-08.

## Tests and reference equivalence

After the unchanged ML requirements/lock are installed, testing dependencies are
separate:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q -m "not integration"
.\.venv\Scripts\python.exe -m pytest -q -s --junitxml=.runtime/verification/app02_pytest.xml
.\.venv\Scripts\python.exe scripts/verify_ottawa_core.py --output .runtime/verification/app02.json
```

The standalone verifier includes frozen retraining by default;
`--skip-retraining` explicitly omits that portion. It resolves paths from the
script and can run from another working directory. Optional JSON output is
restricted to `.runtime/`; stdout contains only aggregate verification results.
Unit tests use clearly synthetic fixtures. Integration/slow tests require local
registered snapshots and skip explicitly with missing paths when unavailable;
unit success alone never certifies full equivalence. Pytest source imports use
the existing `src` layout via project test configuration.

Full verification aligns ID, prediction/target date and target before comparing
all three prediction columns at `rtol=1e-9`, `atol=1e-10`. It independently compares
daily ordering, all five TOP-K selections, baseline counts/order, saved TOP-K
metrics, raw/calibrated probability metrics, historical AP/AUC/lift, reliability
bins, coefficients and logit reconstruction. A separately retrained classifier
is checked on the same three reference periods. Original fingerprints are
verified before/after; tests also preserve every present original research file.

All 20 pure features were additionally checked on 971,028 real prepared rows,
including the original development boundary gap, against the saved feature
values at the notebook feature tolerance `1e-12`. The exact archived daily
percentiles require `read_csv(float_precision="round_trip")`: the default CSV
parser shifts some saved doubles by one ULP. Round-trip parsing restored exact
percentile equality; no scientific tolerance was increased.

## Environment and remaining limits

Verified here: CPython 3.11.7, Windows AMD64, all nine original direct dependency
pins unchanged, and successful `pip check`. Only Pytest/iniconfig/pluggy were
installed for this stage. Fifteen transitive/tool versions in the active local
environment differ from the historical clean-environment manifest; those packages
were not updated. The aggregate verification evidence records the exact differences.
This is actual equivalence on the observed environment, not a claim that the
entire historical lock was freshly installed. macOS/Apple Silicon/Linux and fresh
package/lock installation remain unverified.

APP-02 preserved notebooks, data snapshots, frozen settings, reference predictions
and official reports. APP-03 preserves those same files while implementing the
separate data bootstrap and official WGS84 geometry. A fresh checkout contains no
datasets or detailed prediction references; bootstrap now reacquires all 16 raw
inputs and generates all five exact-hash prepared datasets. Publication review and
a source-code licence decision remain open. No backend, frontend, map UI or
persistent experiment manager exists.

APP-03 extends `load_cohort(context, *, directory=None)` and
`load_dataset(context, name, *, directory=None)` with an optional trusted directory
for generated copies. The original manifest filenames/hashes and all validation
remain mandatory. `data_readiness.load_prepared` supplies canonical/generated
resolution without masking a damaged existing reference. There are no changes to
calibration, feature order, preprocessing, training, ranking or inference formulas.
