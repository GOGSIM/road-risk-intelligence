# Ottawa data bootstrap

APP-03, verified on Windows AMD64 / CPython 3.11.7, 2026-12-07. This is a
data-only command and Python interface. It installs no packages and starts no
application. Use the existing Ottawa environment; the nine ML pins and historical
lock are unchanged. [Evidence](audit/app03_verification.json),
[geography](GEOGRAPHIC_DATA.md), [ML Core](ML_CORE.md).

## Commands

From the repository root, after installing the unchanged Ottawa requirements:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_data.py --check
.\.venv\Scripts\python.exe scripts/prepare_data.py --download
.\.venv\Scripts\python.exe scripts/prepare_data.py --build
.\.venv\Scripts\python.exe scripts/prepare_data.py --geography
.\.venv\Scripts\python.exe scripts/prepare_data.py --verify
.\.venv\Scripts\python.exe scripts/prepare_data.py --all --report .runtime/preparation/result.json
```

`--check` is the default, performs no acquisition/build/write, and reports local
hashes, schemas, artifact identity and workflow prerequisites. `--json` prints the
complete machine-readable result. Exit 0 means the requested operation completed;
exit 2 means invalid arguments, unavailable/changed inputs or verification failure.
An individual operation can succeed while other workflows remain unprepared;
inspect their statuses. `--all` runs download, build, geography and verification
in order and stops dependent work if acquisition fails. Paths derive from the
script location, independently of the caller's working directory.

Acquire one registered source, or import an original provider snapshot:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_data.py --download --source OTT-COLL-2019
.\.venv\Scripts\python.exe scripts/prepare_data.py --import-source OTT-COLL-2019 --file C:\originals\collisions_2019.csv
```

Imports undergo the same schema/SHA checks; they do not authorize an arbitrary
replacement dataset. `--report` accepts only `.runtime/*.json` descendants.
`--refresh-geography` requires `--geography` or `--all`; it explicitly refreshes
contemporary geometry, preserving the previous generated copy.

## Source identity and acquisition

The original [manifest](../configs/ottawa/data_manifest_v2.json), source registry,
schema registry and integrity report remain authoritative and unchanged.
[Application overrides](../configs/application/data_sources.json) add current
official endpoints, verified ArcGIS item identities, availability and licence
review statuses without duplicating hashes/schema/model parameters. Provider,
source ID, coverage, registered paths, dimensions and hashes cannot be redefined.
Availability was checked on 2026-12-07; historical acquisition dates remain unknown.
The [source inventory](audit/app03_sources.csv) records actual acquisition results.

| Source IDs | Provider / coverage | Current method | Actual result |
| --- | --- | --- | --- |
| OTT-COLL-2013 through OTT-COLL-2020 | City of Ottawa, eight annual collision files | Official ArcGIS Hub CSV, verified annual item IDs | Eight downloaded; exact original bytes/schema |
| OTT-TRAFFIC-2015, OTT-TRAFFIC-2016 | City of Ottawa, traffic measurements | Official ArcGIS Hub CSV | Both downloaded; exact original bytes/schema |
| OTT-INTERSECTIONS | City of Ottawa, 17,852 registry rows | Official MapServer paginated attributes ordered by OBJECTID, original 11 columns, explicit UTF-8/CRLF CSV serialization | Reacquired; exact original bytes/schema |
| ECCC-WEATHER-2016 through ECCC-WEATHER-2020 | ECCC, OTTAWA INTL A, station 49568 / Climate ID 6106001 | Original recorded daily CSV URLs | Five downloaded; exact original bytes/schema |

The original municipal catalogue links are provenance/discovery links, not CSV
download URLs. Catalogue metadata was followed to the official services/items;
the downloads use Esri's documented
[Hub download API](https://www.esri.com/arcgis-blog/products/arcgis-hub/sharing-collaboration/whats-new-for-quarter-three-for-arcgis-hub-2024).
No third-party data mirror substitutes for the provider. All 16 current acquisition
routes succeeded; no changed or unavailable snapshot remains in the verified run.
Transient upstream failures remain possible and produce actionable failure status.

Acquisition is explicit. Importing modules and checking readiness make no network
requests. The standard-library HTTP client enforces approved HTTPS provider/CDN
hosts, validates redirects, uses a 30-second socket timeout and an attempt deadline
checked between bounded single-read chunks, at most two retries and a 64 MiB
response limit. A blocked socket read can finish after the deadline before the
next check. Only transient failures retry, with finite backoff. Partial
transfers, error JSON and HTML masquerading as CSV fail validation. ZIP input must
contain exactly one CSV, with no traversal/absolute paths, symlinks, nested archives
or excessive expansion. Arbitrary archives are never extracted to disk.

Downloads first enter `.runtime/acquisition/<source-id>/`. Schema and original
SHA-256 must both match before an atomic, no-overwrite hard link installs a missing
raw file. Valid existing files reuse without HTTP. Invalid existing files remain
untouched. Changed candidates remain in `.runtime/quarantine/<source-id>/`, with
observed and expected hashes and a diagnostic JSON; the shortened quarantine
filename is backed by the complete SHA and a collision check. Neither upstream
changes nor import failures repair reference fingerprints.

## Terms and publication boundaries

Current annual collision/traffic catalogue/item metadata links the
[Open Government Licence — City of Ottawa 2.0](https://ottawa.ca/en/city-hall/open-transparent-and-accountable-government/open-data/open-data-licence-version-20).
It permits broad reuse subject to attribution and exclusions, including personal
information and third-party rights; it grants no endorsement. The current licence
link is confirmed for those ten datasets. The registry layer's blank copyright
does not establish layer-specific rights; its review remains open.

[ECCC's data agreement](https://climate.weather.gc.ca/prods_servs/attachment1_e.html)
sets attribution and downstream agreement conditions. Download/use is subject to
those terms; the actual endpoint needs no account or interactive licence dialog.
These observations support the tested local acquisition workflow. They do not
clear publication of every historical file or derived dataset. All raw, processed,
prediction-row and geographic outputs remain ignored. Preserve original source
attribution and review redistribution separately; no new dataset is committed.
The existing historical-notebook publication warning remains a release issue.

## Reconstruction and temporal rules

`preparation.build_datasets(context)` reads all 16 verified raw files. It writes
only `.runtime/preparation/generated/ottawa/`, never an original processed path.
Notebook source mapping: 17 (eligibility audit), 18 (cohort/development), 22
(all extended features), 25 (independent/stress). It reuses APP-02's calendar,
collision-history, traffic, weather and nonlinear computations.

IDs are trimmed digit strings, zero-filled to seven. Cohort matching uses exact
normalized two-road keys; reversed pairs match, ambiguous pairs/slashes/offset
descriptions do not. Duplicate registry pairs are excluded. Only traffic dates
before 2017-01-01 select the cohort; same-day measurements average before choosing
each ID's latest historical date. No collisions influence cohort selection.
Eligibility retains the original two intersection collision categories, annual
collision IDs and source-year validation. Targets indicate at least one eligible
event on prediction date + 1; multiple events yield one positive daily target.

History includes events strictly before prediction date; weather uses date minus
two days from the recorded station. Traffic remains frozen before training.
Calendar fields describe target day. Development covers prediction dates
2017-01-01 through 2018-12-30; the 2017-12-31 boundary day is preserved outside
the target-year training/development splits. Independent/stress prediction years
end on December 30. All eight existing extended features are retained, including
those outside the frozen 20-feature model. No feature or scientific rule is added.

| Generated dataset | Rows | Columns | Actual reconstruction / comparison |
| --- | ---: | ---: | --- |
| ottawa_historical_cohort.csv | 666 | 1 | Raw-derived, exact bytes and IDs |
| ottawa_development_2017_2018.csv | 485,514 | 23 | Raw-derived, exact bytes and table semantics |
| ottawa_development_2017_2018_extended.csv | 485,514 | 31 | Raw-derived, all eight extensions, exact bytes and semantics |
| ottawa_test_2019.csv | 242,424 | 24 | Raw-derived, exact bytes and semantics |
| ottawa_stress_2020.csv | 243,090 | 24 | Raw-derived, exact bytes and semantics |

Explicit CRLF serialization, original row/column order and the notebook CSV
round trips are necessary for byte identity. Exact identity, schema, integer/key
values, missing locations and floating equivalence are reported separately.
Floats retain `rtol=atol=1e-12`; inference retains `rtol=1e-9, atol=1e-10`.
No tolerance was relaxed. Build manifests initially say `GENERATED_UNVERIFIED`;
verification records equivalent output identities and the separate inference proof.
Input hashes and implementation recipe invalidate build caches; verification also
checks output/model/reference identities and verifier code. `--verify` explicitly
reruns verification. Repeated `--all` reuses valid outputs/evidence without download,
rebuilding or rewriting datasets. No model is fitted by this CLI.

## Interfaces and partial readiness

```python
from road_risk.ottawa import load_context, load_official_model, predict_day
from road_risk.ottawa.data_readiness import data_readiness, load_prepared
from road_risk.ottawa.geography import geography_status

context = load_context()
statuses = data_readiness(context)
test = load_prepared(context, "test")
daily = predict_day(load_official_model(context), test, "2019-06-15")
geometry = geography_status(context)
```

`load_prepared` selects the canonical file when present; otherwise it selects an
exact-hash generated copy. A damaged canonical file is never masked by a fallback.
The APP-02 loaders now also accept keyword `directory=...` for trusted generated
copies, retaining all original hash/schema/cohort requirements.

Readiness distinguishes `MISSING`, `HASH_MISMATCH`, `SCHEMA_MISMATCH`, `READY`,
source failures and workflow-level `PREPARATION_REQUIRED`. Each dataset includes
provider, source/acquisition, original and observed hashes, schema result, licence,
redistribution, Git tracking/HEAD availability and required workflows. None of the
21 local snapshots is present in Git HEAD. Generated resolution is explicit.

2019 and 2020 inference need their own dataset plus cohort; they do not need raw
files. Artifact readiness is separately hash-checked. Aggregate Model Lab metrics,
coefficients and reliability reports work without raw/processed snapshots or
per-row prediction references. Report identities use the original integrity table,
with the preserved APP-01 inventory for previously unregistered reports. Detailed
prediction curves remain unavailable when their row references are absent.
Training/custom inputs require extended development plus cohort. Full-reproduction
input readiness requires all raw files; it does not claim complete notebook/report
orchestration. Geography has its own independent readiness/redistribution state.

## Actual verification and limits

All five datasets were reconstructed independently of the existing processed
files and compared to them. Loaded-model predictions on generated data were
compared to every local reference row: 242,424 (2018), 242,424 (2019), 243,090
(2020), total 727,938. Daily ranks, baseline and all K=5/10/20/50/100 match.
Maximum calibrated-probability differences are respectively 2.22e-16, 1.00e-16,
1.00e-16; metrics/reliability retain the original tolerances.

A clean HEAD archive of APP-02 plus APP-03 source/config/script changes was tested
in an isolated directory. Before acquisition it had zero raw/processed CSVs;
none was copied from the original workspace. `--all` downloaded all 16 external
sources, generated all five exact-hash datasets and acquired 666 WGS84 points.
It performed real inference on 727,938 rows and matched tracked aggregate metrics.
The archive lacks ignored per-row prediction references, so that run explicitly
records zero row-reference comparisons and no daily-reference ranking proof.
The original-workspace run supplies that full comparison. Final source changes
and idempotent rerun were tested in the same isolated checkout.

A separate actual local `git clone --no-hardlinks --single-branch --branch main`
of the same HEAD, with only APP-03 source/config/script changes overlaid, also
reacquired all 16 sources and reproduced all five datasets and WGS84 geometry.
One transfer stalled during this additional run; after an explicit interruption,
the strengthened deadline was tested and preparation resumed using the eight
already verified collision files. No local snapshot was copied or checksum
changed. A second empty Git checkout verified missing-data exit 2 and ready
aggregate analytics, including UTF-8 JSON under Windows legacy console encoding.

This verifies data bootstrap on Windows using the existing interpreter/environment;
it is not a fresh dependency installation, Git transport test, full application
launch, backend/frontend test or macOS/Apple Silicon certification. Source
availability is an observation at the recorded acquisition time, not an SLA.
