# Ottawa V2 repository finalization audit

Review date: 2026-12-07. Research identity: `ottawa_v2_lr_01`.

## Repository Audit

Initial branch: `main`, upstream `origin/main`, local HEAD `0ba38ce`.
The cached upstream pointed to `f4037ad`; HEAD was one commit ahead. The latest
local completed commit added Ottawa feasibility/construction notebooks 17–18.
Tracked files had no staged or unstaged differences. Notebooks 19–31,
`configs/ottawa/`, `artifacts/ottawa/`, Ottawa reports and two requirements files
were untracked. Raw/interim/processed data and `.venv/` were already ignored.

The review inspected status (including ignored files), working/index diffs,
history, branch/upstream/remote, tracked files, Git line-ending settings,
notebooks 01–31, notebook sources and saved outputs, source modules,
configuration, model metadata, dependencies and provenance. There was no
`.gitattributes` or project `LICENSE`. `pyproject.toml` is package metadata for
the existing source layout, not the complete Ottawa dependency environment.

No duplicate notebooks were found. There were saved kernel-crash errors in
historical notebook 13 and new notebook 21, plus the old CSV metadata assertion
in notebook 27. Notebook 31 had no saved error and already contained the
deterministic Windows CSV export fix. No complete notebook rerun is claimed.
Ignored caches and the existing virtual environment were kept local.

No high-confidence credential matches were found in the initial working-tree
publication candidates or 188 unique historical Git blobs using private-key,
GitHub/OpenAI token, AWS access-key and literal-secret patterns. This is a
pattern-based check, not proof that arbitrary secrets cannot exist. New source
cells contained no hard-coded user-home absolute paths; local traceback/output
paths were removed with the outputs. Historical files were retained.

## Technical corrections

- Notebook 27: normalized `pd.crosstab()` column-axis metadata with
  `rename_axis(columns=None)` in its original construction cell; merged the
  existing normalized export loop into the main export cell and removed the
  duplicate repair cell. Numerical computations and report contents are unchanged.
- Cleared outputs/execution metadata from new notebooks 19–31. Exact original
  executed notebook bytes were backed up under ignored
  `.local-research/finalization/original-notebooks/`. Historical notebooks 01–18
  were not edited. Cleared notebooks do not claim a fresh successful Run All.
- Added `.gitattributes` with `-text` for fingerprinted Ottawa reports, configs,
  artifacts and requirements. `core.autocrlf=true` was otherwise capable of
  changing their bytes on checkout. Existing SHA-256 values were not regenerated.
- Added precise `.gitignore` exclusions for eight detailed reports, local audit
  backups, additional virtual environments and IDE settings. No research files
  were deleted from the local data/report directories.
- Added `scripts/verify_ottawa_artifact.py`, a read-only check using the frozen
  inference calculation from notebook 29. It never fits a model or writes
  predictions. No application or new ML training core was implemented.

## Data Licensing & Publication Review

The original notebook 31 publication review remains unchanged and is not an
approval to publish datasets. The later file-level decisions are in
[publication_inventory.csv](publication_inventory.csv).

| Category | Decision |
| --- | --- |
| Research source without embedded source rows | Include notebooks 19–31 after output clearing, source and verification code |
| Aggregate reports, plots, model coefficients, schemas and fingerprints | Include reviewed summaries; no individual intersection-day rows |
| Fitted model and metadata | Include small linear-model/preprocessing payload; no event records, intersection identifiers or coordinates |
| Official raw datasets | Obtain from the original providers; keep all local snapshots outside Git |
| Locally generated processed datasets | Keep outside Git pending source-specific redistribution review |
| Individual predictions and intersection histories | Eight detailed CSVs excluded pending licence/privacy review |
| Historical notebook outputs | Block publication of the current reachable history until the source-data issue below is resolved |

Sources consulted during this audit:

- [Official ECCC licence](https://climate.weather.gc.ca/prods_servs/attachment1_e.html):
  redistribution has attribution, no explicit data fee and downstream agreement
  conditions. The repository has no established downstream acceptance mechanism
  for redistributing the underlying weather records.
- [Ottawa Intersections layer](https://maps.ottawa.ca/arcgis/rest/services/Intersections/MapServer/0)
  and [service](https://maps.ottawa.ca/arcgis/rest/services/Intersections/MapServer):
  accessible, but their copyright fields do not establish layer-specific
  redistribution rights. The geometry spatial reference is not sufficient
  evidence for the CRS of the separately saved coordinate attributes.
- [2019 collision catalogue](https://data.urbandatacentre.ca/en/catalogue/open-ottawa-9de005-2019-tabular-transportation-collision-data):
  identifies Ottawa as provider and links to a municipal licence. This does not
  settle the provenance and redistribution conditions of every annual snapshot.
- [Municipal licence URL in the registry](https://ottawa.ca/en/city-hall/open-transparent-and-accountable-government/open-data/open-data-licence-version-20):
  unavailable through the web reader. An alternative municipal URL also could
  not be opened; dataset-specific confirmation remains outstanding.

No source-code licence was invented or added. The source-code licence decision
is separate from third-party dataset rights. Aggregate research outputs and
fitted coefficients are retained as analytical results; this review does not
grant redistribution rights for their underlying records.

### Blocking historical content

Commit `0ba38ce` already contains raw source-data examples:

- `notebooks/17_ottawa_dataset_feasibility.ipynb`, cell index 3: intersection
  identifiers, street names, GLOBALID and coordinate attributes from the registry.
- `notebooks/18_ottawa_dataset_construction.ipynb`, cell index 18: individual
  ECCC daily weather rows and measurements.

Both outputs also have HTML representations. These examples are reachable from
any later commit. Ignoring datasets, clearing only new notebook outputs, or
deleting the old outputs in a new commit cannot remove the historical copies.
The requested policy explicitly forbids publishing data with unconfirmed rights
and forbids autonomous history rewriting. Therefore **push is withheld**.
Resolve the exact source permissions/downstream obligations, or separately
authorize a history-remediation plan. No history rewrite or force push occurred.

## Data Provenance Verification

The corrected notebook 31 and all expected files exist. The attribution document
is under `reports/ottawa/provenance/`, not at repository root.

| Check | Result |
| --- | --- |
| Source registry / raw / processed snapshots | 16 / 16 / 5 |
| Cohort / final input features | 666 / 20 |
| Registered fingerprint comparisons rechecked | 50 passed |
| Additional provenance report hashes checked against JSON | 12 passed |
| Raw and processed manifest entries rechecked | 21 passed (overlap with the 50 checks) |
| Documented limitations | 16 |
| Exported provenance CSVs / JSON manifest / attribution document | 12 / 1 / 1 |
| Raw snapshot size | 33.414 MiB |
| Processed snapshot size | 186.416 MiB |
| Finite cohort coordinate pairs | 666; attribute CRS unverified |

The saved size audit covers 112 files, with one file at least 50 MiB and none
over 100 MiB in that Ottawa scope. A broader local repository data scan found
an older Toronto raw CSV of 155,985,764 bytes, already ignored. It is outside
the notebook 31 Ottawa scope. No large dataset is added to Git.

## Model Artifact & Dependency Verification

The artifact is 3,636 bytes. Its SHA-256 remains
`4ddcab1db1c91ce3e74c2c92f426f9c74ffff7bd51b98e30c20aa723cbdd145b`.
The frozen config remains
`2edf624e65c86d15cc97be52a371509a4077ce3fb3c013211699c7c7c98d6b20`.
Feature lists, 20/37 feature counts, model identity, calibration parameters,
config hash and metadata agree. Requirements/lock hashes agree with
`environment_v2.json`. All nine pinned direct package versions match the active
Python 3.11.7 environment; `pip check` reported no broken requirements.

Saved notebook 29 reports record serialization round-trip and 727,938 reference
rows. Notebook 30 reports record a clean Windows environment, fixed-pipeline
retraining, 1,455,876 prediction row comparisons and two successful daily ranking
checks. These saved results were inspected; a new clean environment and training
run were not performed during this finalization.

The current read-only `--full` check actually verified:

- single-row inference and a complete 666-intersection day;
- daily TOP-20 matching the saved reference order;
- 727,938 aligned 2018–2020 reference rows;
- maximum absolute prediction difference `1.3322676295501878e-15`;
- artifact, configuration, dataset and reference fingerprints.

Notebook 27's actual main export loop was exercised on all 20 existing report
tables in local copies, including the crosstab column-name regression. Notebook
31's actual byte-serialization loop was exercised on all 12 provenance tables
in local copies. No original reports were overwritten by these checks.

## Final Git Verification

The final reviewed index differs from the original HEAD in 120 files. All
changed files were checked for high-confidence secret patterns and size; no
matches were found. The largest added file is 128,333 bytes. All 23 local
Markdown links resolve. Fingerprinted index blobs match working-file bytes.
All 45 excluded files in the inventory remain locally present and untracked
(37 data files and eight detailed reports). Historical notebooks 01–18 and
all original non-notebook research artifacts remain byte-identical.

CRLF in the original fingerprinted reports/configs is intentional. Whitespace
checks use `core.whitespace=trailing-space,space-before-tab,cr-at-eol` so those
preserved line endings are not misreported as trailing whitespace.

## Reproducibility limits

No model replacement, retraining, hyperparameter/feature/target/split/calibration
change, raw download or snapshot rewrite occurred. Original non-notebook
research files were checked against an initial fingerprint inventory and
remained byte-identical. New notebooks other than 27 retain identical source
cells. Historical notebooks and Toronto experiments are preserved.

Not performed: complete notebook Run All, full raw-to-report execution, fresh
clean environment install/retraining, cross-platform verification or exact
historical snapshot reacquisition. Clearing a stale kernel error does not
certify the underlying long-running experiment's Run All. The final model
selection still rests on the saved experiments, not new holdout-based tuning.

## README Verification

The English README now covers Ottawa V2 status, task, source availability,
methodology, temporal boundaries, measured results, model comparison,
calibration drift, ranking concentration, repository layout, local-data setup,
actual verification commands, notebook order, reproducibility, licensing,
limitations, Toronto history and the proposed application.

Metric values come from the saved final scorecard. Local Markdown links and
script/requirements paths are checked before the documentation commit. External
source availability is reported above; unavailable municipal licence references
are explicitly flagged rather than presented as verified working links.

## Push

Configured remote: `git@github.com:GOGSIM/road-risk-intelligence.git`.
Target branch/upstream: `main` / `origin/main`. Normal push is authorized by the
task but cannot proceed while the historical-data publication blocker remains.
No automatic merge, force push or alternative publication was attempted.

A read-only remote HEAD check was also attempted. The default Git SSH client
failed inside the sandbox; the native Windows SSH client initially could not
resolve the hostname there. An unrestricted, noninteractive read-only attempt
reached GitHub but returned `Permission denied (publickey)`. Remote HEAD could
not be confirmed. This is a separate authentication blocker; no push was
attempted while the publication blocker remained.

## Remaining Work

Resolve historical redistribution rights and dataset-specific publication
review; choose a source-code licence; verify raw-to-report execution on protected
copies; validate coordinate-attribute CRS; test macOS/Linux; then define reusable
ML interfaces and the local application's scope and stack. A fresh clone lacks
the intentionally excluded datasets/reference predictions.
