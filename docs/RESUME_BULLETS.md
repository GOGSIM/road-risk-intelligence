# Evidence-based resume bullets — local draft

These three English bullets distinguish the owner's independent notebook research
from AI-assisted application engineering. Use them only with the linked evidence
and the ability to explain the methodological and engineering choices. No
commercial deployment, prospective impact or entirely manual app development is
claimed. Publication and final platform/performance acceptance remain pending.

- Independently developed a rare-event ML study of 666 Ottawa intersections using historical feature engineering, expanding-window temporal validation and sigmoid calibration; achieved 2019 independent-test Average Precision 0.0564 (5.43× prevalence) and 21.98% Micro Recall@20 at 3.003% daily coverage.
- Established a frozen reproducibility contract and verified loaded-artifact and freshly retrained predictions across 727,938 aligned 2018–2020 intersection-days per model, preserving original numerical tolerances, exact daily ranking and all five TOP-K memberships.
- Built and tested, with AI-assisted development tooling, a local React/TypeScript–FastAPI applied-ML application for geographic risk exploration, research analytics and isolated four-family experiments, including one-worker enforcement, cancellation/recovery and durable results.

## Claim provenance and boundaries

The first bullet uses the calibrated 2019 row of
[final_model_scorecard.csv](../reports/ottawa/final/final_model_scorecard.csv):
AP 0.0564176150530856, AP lift 5.425221702351936, micro recall 0.2197540658468861,
coverage 20/666. This is not PR-AUC, an accuracy percentage or accident prevention.
Historical risk captures 548 positives versus LR 554, so no large operational gain
or statistical superiority is asserted.

The second refers to retained Windows [APP-10 scientific evidence](audit/app10_verification.json),
not a new APP-11 retraining run. It is frozen classifier fitting with restored
calibration, not full raw-to-report/new-calibrator reproduction. The 727,938 rows
are observations, not unique collisions or a separate dataset per experiment.

The third covers observed local functionality, not a production deployment or
cross-platform certificate. Recorded 242 Pytest/105 Vitest and separately scoped
browser passes can be discussed with their actual evidence, never combined into
a fictional single run. APP-10 BLOCKED, TOP-K PARTIAL and macOS NOT_VERIFIED remain.
Toronto V1 is an earlier distinct KSI pilot, not another city evaluation of the
same Ottawa model. [Portfolio readiness](PORTFOLIO_READINESS.md).
