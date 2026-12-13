# Ethics and privacy

Local portfolio preparation,2026-12-13. This document states limits and intended
use; it does not certify fairness, safety, operational reliability or legal
compliance. See [data rights](DATA_USAGE_AND_RIGHTS.md) and [readiness](PORTFOLIO_READINESS.md).

## Purpose and human oversight

The system supports retrospective investigation of reported next-day intersection
collision risk. A human analyst must assess data quality, uncertainty, road context
and competing priorities. A high rank is a relative ordering inside one fixed
cohort/day, not proof that a location is dangerous; a low rank is not a safety
assurance. Model estimates are not recommended as the sole basis for automated
policing, insurance, resource denial, road closures or other consequential actions.
No deployment or prospective accident-prevention benefit has been demonstrated.

## Measurement and uncertainty

The binary target concerns at least one reported eligible collision in an
intersection-day. It is not all actual collisions, a severity outcome, or a count
of crashes. Reporting/recording practices, linkage errors and omitted events can
bias labels. Rare positives mean most selected days will not contain a positive
label; AP/precision/recall are retrospective population metrics, not individual
certainty. A calibrated probability is conditional on the study data and protocol.
It is not a stable real-world risk estimate under distribution shift.

Historical event dates do not establish when a record became operationally
available. Reporting-delay assumptions and lag rules have not been independently
validated for live use. Known future target labels are excluded from inference;
observed outcomes are explicit opt-in and must never be treated as information
available when the prediction was issued.

## Coverage and generalization

The fixed 666-intersection cohort introduces selection/coverage bias. Contemporary
registry coordinates do not prove historical road-network or identifier continuity.
Traffic measurements are from 2015–2016; one weather station approximates city-wide
conditions. Results do not establish generalization to unseen intersections,
another city, new traffic conditions or changed reporting systems. Toronto V1
and Ottawa V2 use different tasks; their results cannot be pooled as independent
confirmation of the same model.

Calibration drifts, especially in 2020: expected/observed positives≈1.815.
TOP-20 repeatedly selects a small subset (27 intersections in 2019,29 in 2020).
A limited review budget can therefore miss many positive locations. The system
has no demonstrated equal-error, demographic fairness or equitable allocation
property. Absence of demographic features does not establish fairness. A future
impact/fairness analysis requires a justified population, lawful relevant data,
contextual expertise and explicit validation before any claim.

## Explanations and evaluation

Logit contributions and coefficients describe a fitted statistical association;
they do not identify causal intervention effects. Calendar/weather values shared
within a day can change probabilities without changing additive-model rankings.
Development 2018 and in-sample calibration evaluation are not independent testing.
2019/2020 holdouts have been inspected; future tuning informed by them needs new
independent confirmation. Lower Brier under lower prevalence is not proof of
better calibration. Neither AP lift nor capture rate measures prevented collisions.

## Data minimization and privacy

Use only the inputs needed for the frozen task; avoid unnecessary source fields,
identifying event information and any attempt to re-identify individuals. Keep
raw/processed snapshots, detailed predictions, geometry, user artifacts and logs
local and excluded from Git. Aggregation and street/intersection identifiers do
not automatically eliminate disclosure risk, particularly for sparse events.
Derived outputs and screenshots need their own review.

The local API is loopback-only by default and has validated file/storage and
trusted-model boundaries. There is no application telemetry or remote training
service. The browser does contact the external basemap provider for viewport
resources; network metadata can reveal IP/viewport and is governed by provider
terms. No research dataset or prediction payload is sent to that provider.
Local jobs, logs and experiment exports may contain private paths/configuration
metadata; inspect them before sharing and do not load untrusted Joblib artifacts.
Local storage is not a claim of encryption, user authentication or multi-user
isolation suitable for hosted deployment.

## Unresolved publication risk and owner decisions

Source examples persist in notebooks 17–18 and reachable commits; the repository
is presently public. Ignoring data or clearing future outputs does not undo that
history. Resolve rights/exposure and any remediation plan through a separate
owner-authorized process; this preparation performs no deletion or history rewrite.
Choose a source-code licence separately from data rights. No public release,
sharing of user experiments or promotional capture is authorized by this document.
