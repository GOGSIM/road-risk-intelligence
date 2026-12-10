# Separate full research reproduction workflow

Quick Demo does not require notebook execution. APP-08 Reproduce Official Model
fits a fresh frozen classifier and **restores** the saved sigmoid slope/intercept;
it does not fit the calibrator or reproduce the whole research. This document
describes that broader workflow using existing interfaces, with explicit isolation.
APP-09 has not executed the entire notebook/raw-to-report sequence or repeated
notebook 24's calibrator fit. Do not equate its launcher smoke/retraining fallback
with full raw-to-report certification.

## Isolated workspace and acquisition

Create a separate Git clone of the exact source revision. Do not run original
research notebooks in the application checkout: their relative output paths write
`../reports`, `../configs`, `../data` and `../artifacts`. All writes in the sequence
below belong to the separate clone. Keep its generated artifacts and reports
private and outside the official delivery. Record the source commit, installed
versions, source manifest hashes and before/after inventory in that workspace.

Install the documented application environment there:

```text
python scripts/bootstrap.py --skip-data
.venv-backend\Scripts\python.exe scripts/prepare_data.py --check --json
.venv-backend\Scripts\python.exe scripts/prepare_data.py --all --json --report .runtime/research-inputs.json
```

The read-only check can return nonzero for missing data; inspect the JSON.
`--all` uses the existing acquisition/schema/SHA-256/reconstruction/geography/
verification implementation. Valid originals are reused. If a provider no longer
serves its registered snapshot, stop and obtain the exact original legally;
`--import-source SOURCE_ID --file PATH` imports only matching bytes. See
`configs/application/data_sources.json` and [DATA_BOOTSTRAP.md](DATA_BOOTSTRAP.md)
for the actual source IDs/rights. Never change manifests to accept changed data.

An alternative is the documented `bootstrap.py --local-data` import from a
verified local research checkout. Record each local source separately from
network downloads. Modern geometry is ancillary visualization data, not evidence
of historical coordinates. Download rights do not grant publication rights.

## Original notebook inputs

APP-03 reconstructs cohort and all five processed tables using the original
feature engineering from notebooks 17/18/22 and the fixed manifest. It verifies
hashes, schemas, keys and temporal membership. Original notebooks read canonical
paths; generated copies can be materialized **only inside the isolated clone**
using the existing manifest and validated loader, without substituting corrupt
canonical files:

```python
from pathlib import Path
from road_risk.ottawa.configuration import load_context, verify_hash
from road_risk.ottawa.data_readiness import load_prepared
from road_risk.ottawa.bootstrap_storage import atomic_bytes
c = load_context(Path.cwd())  # isolated clone root
aliases = ["cohort", "development", "extended", "test", "stress"]
for alias, record in zip(aliases, c.manifest["processed_data"]):
    load_prepared(c, alias)  # canonical corruption is rejected
    target = c.path(record["local_path"])
    if not target.exists():
        source = c.root / ".runtime/preparation/generated/ottawa" / target.name
        verify_hash(source, record["sha256"])
        atomic_bytes(target, source.read_bytes())
    verify_hash(target, record["sha256"])
```

Before use, confirm the manifest order and aliases by comparing each record's
name/path with `data_readiness` (do not guess a different table). This preserves
source bytes and makes notebook relative reads possible without changing notebooks.
Do not execute the snippet against a delivery/application checkout.

## Research execution protocol

Use a Jupyter-capable environment/kernel with the frozen ML pins and required
notebook dependencies; the application bootstrap does not install a notebook UI
or certify an arbitrary nbconvert version. Start that kernel with notebook working
directory `<isolated clone>/notebooks`, and execute the original notebooks in order,
preserving cell order and recorded parameters:

| Notebook | Stage / output boundary |
| --- | --- |
| 17, 18 | Original feasibility/cohort and dataset construction; compare APP-03 reconstruction |
| 19, 20, 21 | Baseline/family comparisons and development-only optimization |
| 22 | Original feature engineering and extended development inputs |
| 23 | Frozen 2017 classifier fit and 2018 raw calibration predictions |
| 24 | Actual sigmoid calibrator fit on 2018 raw logits, probability diagnostics |
| 25 | Original independent 2019/2020 dataset construction |
| 26 | Independent 2019 and stress 2020 evaluation, no model selection |
| 27, 28 | Error/slice and final reporting products |
| 29, 30, 31 | Separate frozen artifact, environment and provenance outputs |

Notebook 24 reads `reports/ottawa/calibration_predictions_2018.csv` (242,424 rows,
2,354 positives), then calls its own `LogisticRegression(...).fit` on raw logits.
Its source specifies `C=1e6`, `class_weight=None`, `tol=1e-9` and seed 42; use all
remaining parameters exactly as stored in that notebook. APP-08's restored
calibration is a different verification boundary. No custom family receives this
official calibrator. Holdout 2019/2020 are used only for the fixed independent
evaluations, never tuning or feature selection.

Training uses the fixed 2017 split: 242,424 rows / 2,470 positives. The 666-row
2017-12-31 prediction-date boundary gap remains excluded. Development/calibration
2018 has 242,424 rows; 2019 has 242,424 and 2020 243,090. Feature order,
preprocessing, cohort, seeds, split and ranking tie break remain frozen.

## Comparison and evidence

Compare isolated outputs to the original registered hashes and reports retained
outside this workspace. Notebook 31 may regenerate manifests in the isolated copy;
its newly generated hashes cannot certify equivalence to the original baseline.
Preserve the original manifests separately before executing output-writing cells.
The existing read-only verifier can check an isolated layout once its actual
registered artifact/references are present:

```text
.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --help
.venv-backend\Scripts\python.exe scripts/verify_ottawa_core.py --skip-retraining
```

Compare all 727,938 observations by intersection/date keys using original
`rtol=1e-9`, `atol=1e-10`, raw logits/probabilities, calibrated probabilities,
exact daily order, all five TOP-K memberships and official metrics. If detailed
registered reference files are missing, report that explicitly. APP-08 can compare
fresh classifier predictions to the trusted original artifact and saved aggregates,
but that fallback is not direct comparison to absent reference files. Preserve
reproduction models, fitted calibration, source identities, versions, full evidence
and deviations in the isolated workspace; publish no ignored data by default.

APP-09 actually checks APP-03 reconstruction, integrated frozen retraining and
the documented missing-reference fallback. Entire notebook execution, new
calibrator equality, raw-to-final report equivalence and macOS/Apple Silicon
execution remain unverified. They are separate from clean-clone application launch.
