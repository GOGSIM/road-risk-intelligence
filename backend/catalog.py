"""Fixed report identities and existing notebook-27 diagnostic dimensions."""

SLICES={
    "month":("monthly_error_analysis.csv","month"),"season":("seasonal_error_analysis.csv","season"),
    "weekday":("weekday_error_analysis.csv","weekday_name"),"temperature":("temperature_error_analysis.csv","temperature_group"),
    "precipitation":("precipitation_error_analysis.csv","precipitation_group"),"snowfall":("snowfall_error_analysis.csv","snowfall_group"),
    "traffic_volume":("traffic_volume_error_analysis.csv","traffic_volume_group"),"truck_percentage":("truck_percentage_error_analysis.csv","truck_percentage_group"),
    "recent_history":("recent_history_error_analysis.csv","recent_history_group"),"historical_risk":("historical_risk_error_analysis.csv","historical_risk_group"),
    "selection_concentration":("intersection_selection_concentration.csv","selection_group"),
    "weather_completeness":("weather_completeness_analysis.csv","weather_completeness")}

REPORTS=frozenset([
    "final/final_model_scorecard.csv","provenance/final_feature_registry.csv","error_analysis/final_model_coefficients.csv",
    "error_analysis/final_model_feature_group_contributions.csv","provenance/temporal_data_protocol.csv",
    "extended_top_k_results.csv","final_test_top_k_2019.csv","stress_test_top_k_2020.csv",
    "final/final_development_model_comparison.csv","final/experiment_archive.csv",
    "logistic_extended_cv.csv","decision_tree_extended_cv.csv","random_forest_extended_cv.csv","gradient_boosting_extended_cv.csv",
    "temporal_generalization.csv","temporal_calibration_bias.csv",
    "calibration_metrics_2018.csv","final_test_metrics_2019.csv","stress_test_metrics_2020.csv",
    *("error_analysis/"+name for name,_ in SLICES.values())])
