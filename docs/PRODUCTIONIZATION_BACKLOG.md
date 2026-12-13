# Productionization backlog — no implementation authorized

Prepared 2026-12-13. This is future work, not an installed architecture or a plan
to deploy automatically. APP-10 remains BLOCKED and local portfolio materials do
not close its requirements. Priority0 items gate any final release.

| Priority / item | Motivation | Current limitation | Required verification evidence |
| --- | --- | --- | --- |
| P0 — source/history publication decision | Avoid distributing content without resolved rights | Public reachable notebooks 17–18 contain source examples; layer/ECCC/derived content unresolved | Source-specific terms/version record, downstream obligations, owner-approved disposition/remediation and independent review of final history/content |
| P0 — code licence and third-party notices | Give recipients an accurate permission boundary | No owner-selected project LICENSE; dependency notices do not license datasets | Explicit owner licence decision and reviewed dependency/content notice inventory |
| P0 — actual macOS/Apple Silicon | Meet AC-21 on a real platform | Only Windows verified; POSIX paths are not certification | Real arm64 bootstrap/load/inference/retraining/jobs/shutdown/browser/automated evidence with unchanged pins/tolerances |
| P0 — TOP-K acceptance | Keep interaction consistent under fit | Untraced7/18 active-fit samples>200 ms; Chromium trace inconclusive | Evidence establishing a cause and any justified fix, then comparable untraced distributions with all samples and unchanged visible-update endpoint |
| P0 — final acceptance and screenshots | Prevent draft materials implying completion | AC-18/19/22 partial; AC-23 images withheld; AC-24 publication blocked | Final criterion-by-criterion review, approved actual captures with attribution, explicit release authorization |
| P1 — operational reporting delays | Make temporal availability credible | Historical event dates do not prove ingestion availability | Source publication/ingestion timestamps, delayed-input backtests and prospective availability contract |
| P1 — temporal monitoring and recalibration | Detect unreliable absolute probabilities |2020 overprediction; no live monitoring or calibration update system | Time-separated drift/reliability analysis, untouched future evaluation, validated update/rollback protocol before operational use |
| P1 — geographic and cohort validation | Test transfer beyond fixed 666 | Selection bias and no verified unseen-location/city performance | Predeclared spatial/temporal holdouts, continuity/linkage checks and independent external validation |
| P1 — scientific uncertainty and fairness | Quantify what ranking supports | No statistical superiority/causal/fairness proof | Appropriate uncertainty/resampling, subgroup/impact studies with lawful justified data; avoid holdout-driven selection |
| P1 — full research reconstruction | Verify more than restored calibration | Entire raw-to-report/new-calibrator run not completed | Isolated notebook execution, original snapshot identities, refitted-calibrator and report equivalence with original tolerances |
| P2 — data freshness and maintenance | Move beyond historical replay responsibly | Data ends 2020, old traffic and one weather station | Approved contemporary sources, compatible schema/lineage, availability tests and fresh independent validation |
| P2 — frontend/runtime engineering | Reduce remaining practical overhead | Large chart/map chunks, timing variability and dependency warning | Measured size/loading/error regression; fixes justified by evidence without changing scientific arrays/coverage |
| P2 — potential operational architecture | Assess whether a real service is justified | Current design is local single-user; no hosted security/availability controls | Requirements, threat/privacy model, resource/ownership limits, operational tests and authorization before adding infrastructure |

Database, containers, CI, hosting, remote workers and monitoring are not added by
this backlog. Platform/performance improvements cannot be achieved by weakening
scientific checks or hiding slow samples. Separate deployment/business decisions
require prospective evaluation and owner approval; successful local tests alone
are insufficient. [Readiness](PORTFOLIO_READINESS.md), [ethics](ETHICS_AND_PRIVACY.md),
[rights](DATA_USAGE_AND_RIGHTS.md).
