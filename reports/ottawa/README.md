# Ottawa V2 report guide

Report paths and original bytes are preserved. Files describe historical
experiments; later reports do not erase or supersede the evidence of earlier
experiments. New notebook outputs are cleared for publication, with the original
executed notebooks retained in the ignored local research backup.

| Producer | Reports / purpose |
| --- | --- |
| 19 | `baseline_results.csv`: constant, historical and fitted baselines |
| 20 | `model_comparison.csv`, `extended_model_comparison.csv`, `experiment_log.csv`, `*_tuning.csv`, `feature_ablation_results.csv`, `feature_group_contribution.csv` |
| 21 | `random_forest_extended_cv.csv`, `gradient_boosting_extended_cv.csv`, corresponding `*_optimization_results.csv`, `optimization_results.csv` |
| 22 | `extended_feature_summary.csv`, `history_consistency.csv` |
| 23 | `logistic_extended_cv.csv`, `logistic_optimization_results.csv`, `extended_optimization_results.csv`, `ensemble_*_v2.csv`, `random_forest_final_ablation_comparison.csv`, `candidate_model_comparison.csv`, `extended_top_k_results.csv`, `decision_tree_extended_*.csv`, `final_model_family_comparison.csv` |
| 24 | `calibration_metrics_2018.csv`, `calibration_skill_2018.csv`, `calibration_reliability_2018.csv` |
| 26 | `final_test_*2019.csv`, `stress_test_*2020.csv`, `temporal_generalization.csv`, `temporal_top_k_results.csv`, `temporal_calibration_bias.csv` |
| 27 | `error_analysis/`: 20 original tables (18 publishable aggregates/interpretation tables); three figures |
| 28 | `final/experiment_archive.csv`, `experiment_source_registry.csv`, `final_experiment_table.csv`, `final_*_model_comparison.csv`, `final_model_scorecard.csv`; three summary figures |
| 29 | `final/model_artifact_verification.csv`; local-only inference examples |
| 30 | `final/environment_*.csv`: dependency audit, clean installation, loaded-artifact and fixed-pipeline retraining checks |
| 31 | `provenance/`: 12 CSVs and `DATA_SOURCES_AND_ATTRIBUTION.md`; JSON manifest in `configs/ottawa/` |
| Finalization | `audit/`: repository/publication review, file inventory and current verification evidence |

The experiment archive preserves 310 source rows, including heterogeneous metrics
and diagnostics. It is not a leaderboard of 310 independently evaluated models.
Its source registry contains 38 report fingerprints. No intermediate snapshots
were invented to reconstruct the development history.

The final scorecard is the source for README metrics. Development 2018 includes
model selection and in-sample calibration. Independent 2019 and stress 2020
results remain explicitly separate. Early `recall_at_20` columns refer to macro
daily recall; final `micro_recall_at_20` is pooled recall. Do not equate them.

`final_test_top_20_2019.csv` and `stress_test_top_20_2020.csv` are aggregate model
metrics, not lists of identified intersections. Likewise,
`intersection_coverage_analysis.csv` and `intersection_selection_concentration.csv`
contain aggregate counts. They can be retained with the other summary reports.

Eight detailed CSVs remain local: the two development prediction files, 2019 and
2020 prediction files, `error_analysis/intersection_error_analysis.csv`,
`error_analysis/missed_positive_observations.csv`, and the two
`final/model_*_example.csv` files. They require source licensing/privacy review.
Their absence in a clone is intentional; the notebooks generate them when local
data and the applicable rights are available.

The saved provenance publication review predates the finalization review and is
kept unchanged because the JSON manifest records its fingerprint. Consult
[the audit](audit/REPOSITORY_AUDIT.md) and
[publication_inventory.csv](audit/publication_inventory.csv) for the later file
decisions. Original model/config/report fingerprints must remain intact.
