import { Panel } from "@/components/shared"
import { Button } from "@/components/ui/button"
import type { Schemas } from "@/api/types"
import { CoefficientChart, CurveCharts } from "./charts"
import { Load, ReportTable, Source } from "./shared"
import { integer, metric, number, table, text, type Row } from "./data"
import type { Lab } from "./use-lab"

export function Kpis({ lab: l }: { lab: Lab }) {
  return <Load resource={l.evaluation} name="KPI">{() => {
    const row = l.evaluation.value?.periods.find(value => value.evaluation_year === l.period)
    if (!row) return <p className="lab-empty">No verified scorecard row for this period.</p>
    return <><div className="lab-kpis" aria-label="Official calibrated model KPI" data-kpi-period={l.period}>{([["Average Precision (AP)", "average_precision"], ["Micro Recall@20", "micro_recall_at_20"], ["Brier Score", "brier_score"], ["ROC-AUC", "roc_auc"]] as const).map(([label, key]) => <div key={key}><span>{label}</span><strong data-metric={key} data-value={number(row, key) ?? ""}>{metric(number(row, key))}</strong></div>)}</div><details className="lab-metric-details"><summary>Additional calibrated metrics · {text(row, "period_label")}</summary><dl>{([["AP Lift", "ap_lift"], ["Precision@20", "precision_at_20"], ["Macro Recall@20", "macro_recall_at_20"], ["Log Loss", "log_loss"], ["Prevalence", "prevalence"], ["Mean predicted probability", "mean_probability"], ["Calibration bias", "calibration_bias"], ["Expected / observed", "expected_to_observed_ratio"]] as const).map(([label, key]) => <div key={key}><dt>{label}</dt><dd data-metric={key} title={String(row[key])}>{metric(number(row, key), 6)}</dd></div>)}<div><dt>Observations / positives</dt><dd>{integer(number(row, "observations"))} / {integer(number(row, "positive_observations"))}</dd></div></dl><Source source={l.evaluation.value?.tables[0]?.source} fingerprint={l.evaluation.value?.tables[0]?.fingerprint} note={text(row, "evaluation_protocol")} /></details></>
  }}</Load>
}

const comparisonColumns = [{ key: "model", label: "Model / output" }, { key: "average_precision", label: "AP", format: "metric" }, { key: "ap_lift", label: "AP Lift", format: "metric" }, { key: "roc_auc", label: "ROC-AUC", format: "metric" }, { key: "brier_score", label: "Brier", format: "metric" }] as const
export function Overview({ lab: l }: { lab: Lab }) {
  const row = l.evaluation.value?.periods.find(value => value.evaluation_year === l.period)
  return <><div className="training-actions"><Button asChild size="sm"><a href="#model-lab/experiments">New Experiment</a></Button></div><Kpis lab={l} /><div className="lab-charts three"><Load resource={l.curves} name="Curves">{value => <CurveCharts value={value} prevalence={number(row, "prevalence")} views={["pr", "calibration"]} />}</Load><Panel title="Model Coefficients · leading terms"><Load resource={l.coefficients} name="Coefficients">{value => <><CoefficientChart rows={value.coefficients} compact identity={`overview:${value.fingerprint}`} /><Source source={value.source} fingerprint={value.fingerprint} note="Eight largest absolute raw coefficients, shown with their signs. Transformed features; not causal importance." /></>}</Load></Panel></div>
    <Panel title={`Model Comparison · ${l.period}`}><p className="lab-note">{l.period === 2018 ? "Development/model selection only. LR, HGB, RF, DT, Historical and Dummy were evaluated here; no claim of statistically established superiority." : "Only frozen-model outputs and baselines actually evaluated on this holdout. Historical counts have no probability metrics; the constant training prior is not the development DummyClassifier."}</p><Load resource={l.period === 2018 ? l.comparison : l.probability} name="Model comparison">{bundle => {
      const report = table(bundle, l.period === 2018 ? "final_development_model_comparison.csv" : l.period === 2019 ? "final_test_metrics_2019.csv" : "stress_test_metrics_2020.csv")
      return <><ReportTable label="Model comparison" rows={report?.rows ?? []} columns={[...comparisonColumns]} /><Source source={report?.source} fingerprint={report?.fingerprint} /></>
    }}</Load></Panel><Archive lab={l} preview /></>
}

export function Archive({ lab: l, preview = false }: { lab: Lab; preview?: boolean }) {
  return <Panel title={preview ? "Official Experiment History Preview" : "Official Research Archive"}><p className="lab-note">Read-only verified research records, including repeated evaluations and metric rows. Archive rows are not unique experiments. Local training jobs and saved user results are separate from these official records.</p><Load resource={l.experiments} name="Research archive">{bundle => {
    const report = bundle.tables[0]
    const records = report?.rows ?? []
    const previewRecords = records.filter(row => row.value__experiment_id || row.value__experiment)
    const rows: Row[] = (preview ? previewRecords.slice(0, 6) : records).map(row => ({ source_record: `${text(row, "source_file")} · row ${text(row, "source_row")}`, model: row.value__model ?? row.value__model_family ?? null, experiment: row.value__experiment_id ?? row.value__experiment ?? null, features: row.value__n_features ?? null, training: row.value__train_start && row.value__train_end ? `${text(row, "value__train_start")} – ${text(row, "value__train_end")}` : null, evaluation: row.value__evaluation_split ?? row.value__period ?? row.report_stage ?? null, average_precision: row.value__average_precision ?? row.value__validation_ap ?? row.value__mean_validation_ap ?? null, roc_auc: row.value__roc_auc ?? row.value__mean_roc_auc ?? null, status: row.value__status ?? null }))
    return <><p className="lab-note">{records.length} archive records. {preview ? "Preview shows six source-ordered records with an explicitly recorded experiment identifier." : "All records retain source order. N/A means the source does not record that field or status."}</p><ReportTable label="Official research archive" rows={rows} columns={[{ key: "source_record", label: "Source record" }, { key: "model", label: "Model" }, { key: "experiment", label: "Experiment ID, if recorded" }, { key: "features", label: "Features", format: "integer" }, { key: "training", label: "Training dates" }, { key: "evaluation", label: "Evaluation / report stage" }, { key: "average_precision", label: "AP", format: "metric" }, { key: "roc_auc", label: "ROC-AUC", format: "metric" }, { key: "status", label: "Recorded status" }]} /><Source source={report?.source} fingerprint={report?.fingerprint} /></>
  }}</Load></Panel>
}

export function activeScorecard(value: Schemas["Evaluation"] | null, period: number) { return value?.periods.find(row => row.evaluation_year === period) ?? null }
