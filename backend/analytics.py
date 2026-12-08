"""Allowlisted, verified aggregate research adapters; no fabricated holdout rows."""
import pandas as pd

from road_risk.ottawa.evaluation import curves, reliability_table

from .resources import LIMITATIONS, clean, records
from .catalog import SLICES

LABELS={2018:"Development / Calibration",2019:"Independent Test",2020:"Stress Test"}


class Analytics:
    def __init__(self, resources): self.r=resources

    def bundle(self, names):
        return dict(tables=[self.r.report_table(name) for name in names],limitations=LIMITATIONS)

    def evaluation(self, period=None):
        table=self.r.report_table("final/final_model_scorecard.csv")
        periods=[{**row,"period_label":LABELS[int(row["evaluation_year"])],"probability_kind":"calibrated","average_precision_is_pr_auc":False} for row in table["rows"] if period is None or row["evaluation_year"]==period]
        return dict(periods=periods,tables=[table],limitations=LIMITATIONS)

    def curves(self, period, kind):
        r=self.r
        with r.lock:
            data,provenance,fingerprint=r.period_predictions(period)
            # Depend on exact period input identity. No fit occurs in either
            # saved-reference or verified-feature inference path.
            key=("curves",period,kind,r.context_token(),id(data),fingerprint)
            def compute():
                col=kind+"_probability"
                values=curves(data["target"],data[col],probabilities=data[col])
                bin_column="raw_logit" if period==2018 else "calibrated_probability"
                reliability=reliability_table(data,bin_column=bin_column)
                return clean(dict(period=period,probability_kind=kind,provenance=provenance,fingerprint=fingerprint,binning_column=bin_column,curves=values,reliability=records(reliability),limitations=LIMITATIONS))
            return r.cache.memo(key,compute)

    def top_k(self, period):
        name={2018:"extended_top_k_results.csv",2019:"final_test_top_k_2019.csv",2020:"stress_test_top_k_2020.csv"}[period]
        table,fingerprint=self.r.report(name)
        table=table.rename(columns={"k":"top_k","precision_macro":"precision_at_k","recall_macro":"macro_recall_at_k","recall_micro":"micro_recall_at_k"})
        label="LogisticRegression_Optimized" if period==2018 else "LogisticRegression_Calibrated"
        selected=table.loc[table["model"].isin([label,"HistoricalRisk_365d"])].copy()
        scorecard,_=self.r.report("final/final_model_scorecard.csv")
        metrics=scorecard.set_index("evaluation_year").loc[period]
        total=int(metrics["positive_observations"])
        if "total_positives" not in selected: selected["total_positives"]=total
        selected["missed_positives"]=selected["total_positives"]-selected["captured_positives"]
        if "prediction_days" not in selected: selected["prediction_days"]=(selected["selected_observations"]/selected["top_k"]).astype(int)
        expected=[dict(top_k=k,coverage=k/666,expected_captured_positives=total*k/666,expected_recall=k/666,expected_precision=float(metrics["prevalence"])) for k in [5,10,20,50,100]]
        return dict(period=period,results=records(selected),theoretical_random_expectation=expected,provenance=f"reports/ottawa/{name}; SHA-256 {fingerprint}; random expectation is mathematical, not a Dummy experiment")

    def errors(self, period=None, dimension=None):
        slices=[]
        names=SLICES if dimension is None else {dimension:SLICES[dimension]}
        for dim,(name,segment) in names.items():
            table,fingerprint=self.r.report("error_analysis/"+name)
            for row in records(table):
                year=int(row["year"])
                if period is not None and year!=period: continue
                slices.append(dict(dimension=dim,segment=str(row[segment]),period=year,observations=int(row["observations"]) if "observations" in row else None,metrics={key:value for key,value in row.items() if key not in {"year",segment}},source="reports/ottawa/error_analysis/"+name,fingerprint=fingerprint,evaluation_k=20))
        return dict(slices=slices,limitations=LIMITATIONS+["Existing notebook 27 slices are fixed TOP-20 reports; unavailable periods are not synthesized."])

    def features(self):
        table,fingerprint=self.r.report("provenance/final_feature_registry.csv")
        return dict(features=records(table.sort_values("feature_position")),source="reports/ottawa/provenance/final_feature_registry.csv",fingerprint=fingerprint)

    def coefficients(self, model_id):
        from .errors import ApiError
        version=self.r.context().config["model_version"]
        if model_id!=version: raise ApiError(404,"MODEL_NOT_FOUND","No such official inference model.")
        report=self.r.report_table("error_analysis/final_model_coefficients.csv")
        return dict(model_version=version,coefficients=report["rows"],source=report["source"],fingerprint=report["fingerprint"],interpretation="Frozen Logistic Regression coefficients and odds ratios; not causal feature importance.")
