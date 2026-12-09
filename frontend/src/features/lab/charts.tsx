import { lazy, Suspense, useMemo } from "react"
import type { Data, Layout, PlotData } from "plotly.js"
import type { Schemas } from "@/api/types"
import { Panel } from "@/components/shared"
import { number, type Kind, type Row } from "./data"
import { Source } from "./shared"

const Plot = lazy(() => import("./plot"))
const color = "#A34E32"
const axis = { gridcolor: "#ECE7DF", zerolinecolor: "#DED8D0", tickfont: { size: 10 } }
const line = (x: (number | null)[], y: (number | null)[], name: string, extra: Partial<PlotData> = {}): Data => ({ type: "scatter", mode: "lines", x: [...x], y: [...y], name, line: { color, width: 1.6, simplify: false }, ...extra })

export function CurveCharts({ value, prevalence, views }: { value: Schemas["Curves"]; prevalence: number | null; views: ("pr" | "roc" | "calibration")[] }) {
  const identity = `${value.period}:${value.probability_kind}:${value.fingerprint}`
  const models = useMemo(() => {
    const result: Record<string, { data: Data[]; layout: Partial<Layout>; title: string }> = {}
    const pr = value.curves.precision_recall; const roc = value.curves.roc
    if (pr) result.pr = { title: "Precision–Recall Curve", data: [line(pr.recall ?? [], pr.precision ?? [], `Ottawa V2 · ${value.probability_kind}`), ...(prevalence === null ? [] : [line([0, 1], [prevalence, prevalence], "Prevalence", { line: { color: "#8D8982", dash: "dash" } })])], layout: { xaxis: { ...axis, type: "linear", title: { text: "Recall" }, range: [0, 1] }, yaxis: { ...axis, type: "linear", title: { text: "Precision" }, range: [0, 1] } } }
    if (roc) result.roc = { title: "ROC Curve", data: [line(roc.false_positive_rate ?? [], roc.true_positive_rate ?? [], "Ottawa V2"), line([0, 1], [0, 1], "Chance diagonal", { line: { color: "#8D8982", dash: "dash" } })], layout: { xaxis: { ...axis, type: "linear", title: { text: "False positive rate" }, range: [0, 1] }, yaxis: { ...axis, type: "linear", title: { text: "True positive rate" }, range: [0, 1] } } }
    if (value.reliability.length) {
      const x = value.reliability.map(row => number(row, `mean_${value.probability_kind}_probability`))
      const y = value.reliability.map(row => number(row, "observed_rate"))
      // Axis extent only; scientific bin values remain unchanged.
      const bound = Math.max(0.001, ...[...x, ...y].filter((n): n is number => n !== null)) * 1.1
      result.calibration = { title: "Calibration Curve", data: [line(x, y, value.probability_kind, { mode: "lines+markers" }), line([0, bound], [0, bound], "Perfect calibration", { line: { color: "#8D8982", dash: "dash" } })], layout: { xaxis: { ...axis, type: "linear", title: { text: "Mean predicted probability" }, tickformat: ".1%", range: [0, bound] }, yaxis: { ...axis, type: "linear", title: { text: "Observed positive rate" }, tickformat: ".1%", range: [0, bound] } } }
    }
    return result
  }, [value, prevalence])
  return <>{views.map(view => <Panel key={view} title={models[view]?.title ?? `${view} curve`} className="lab-chart-panel"><Suspense fallback={<p className="lab-loading">Loading chart renderer…</p>}>{models[view] ? <Plot identity={`${identity}:${view}`} label={`${view} chart · ${value.period} · ${value.probability_kind}`} data={models[view].data} layout={models[view].layout} /> : <p className="lab-empty">No defined curve for this selection.</p>}</Suspense><Source source={value.provenance} fingerprint={value.fingerprint} note={`Period ${value.period}; ${value.probability_kind}. ${view === "calibration" ? `Original quantile bins: ${value.binning_column}; changing displayed probabilities does not re-bin observations.` : "Unmodified API arrays; AP is Average Precision, not PR-AUC. No frontend metric calculation, smoothing or downsampling."}`} /></Panel>)}</>
}

export function CoefficientChart({ rows, compact = false, identity }: { rows: Schemas["Coefficient"][]; compact?: boolean; identity: string }) {
  const data = useMemo<Data[]>(() => {
    const selected = compact ? [...rows].sort((a, b) => b.absolute_coefficient - a.absolute_coefficient).slice(0, 8).reverse() : [...rows].reverse()
    return [{ type: "bar", orientation: "h", x: selected.map(row => row.coefficient), y: selected.map(row => row.transformed_feature), marker: { color: selected.map(row => row.coefficient >= 0 ? color : "#8A9991") }, hovertemplate: "%{y}<br>Raw coefficient %{x:.6f}<extra></extra>" }]
  }, [rows, compact])
  const layout = useMemo<Partial<Layout>>(() => ({ margin: { l: compact ? 140 : 190, r: 12, t: 10, b: 40 }, xaxis: { ...axis, type: "linear", title: { text: "Signed raw coefficient (logit units)" }, zeroline: true }, yaxis: { ...axis, type: "category", automargin: true }, showlegend: false }), [compact])
  return <Suspense fallback={<p className="lab-loading">Loading coefficient chart…</p>}><Plot identity={identity} label="Signed transformed model coefficients" data={data} layout={layout} height={compact ? 220 : Math.max(240, rows.length * 22)} /></Suspense>
}

export function TemporalChart({ rows, kind = "performance" }: { rows: Row[]; kind?: "performance" | "drift" }) {
  const data = useMemo<Data[]>(() => kind === "drift" ? [
    { type: "bar", name: "Observed rate", x: rows.map(row => String(row.year)), y: rows.map(row => number(row, "observed_rate")), marker: { color: "#8A9991" } },
    { type: "bar", name: "Calibrated mean probability", x: rows.map(row => String(row.year)), y: rows.map(row => number(row, "mean_probability")), marker: { color } },
  ] : ["average_precision", "roc_auc"].map(key => ({ type: "bar", name: key === "average_precision" ? "Average Precision" : "ROC-AUC", x: rows.map(row => String(row.period)), y: rows.map(row => number(row, key)), marker: { color: key === "average_precision" ? color : "#8A9991" } })), [rows, kind])
  const layout = useMemo<Partial<Layout>>(() => ({ barmode: "group", xaxis: { ...axis, type: "category" }, yaxis: { ...axis, type: "linear", title: { text: kind === "drift" ? "Positive intersection-day rate" : "Metric value" }, tickformat: kind === "drift" ? ".1%" : ".2f", rangemode: "tozero" } }), [kind])
  return <Suspense fallback={<p className="lab-loading">Loading temporal chart…</p>}><Plot identity={`temporal:${kind}`} label={kind === "drift" ? "Temporal calibration drift" : "Temporal metric comparison"} data={data} layout={layout} /></Suspense>
}

export function ReliabilityTable({ value, kind }: { value: Schemas["Curves"]; kind: Kind }) {
  return <div className="lab-reliability-values"><strong>Original bins: {value.binning_column}</strong><table aria-label="Reliability bins"><thead><tr><th>Bin</th><th>Observations</th><th>Mean {kind} probability</th><th>Observed rate</th></tr></thead><tbody>{value.reliability.map(row => <tr key={String(row.risk_bin)}><td>{String(row.risk_bin)}</td><td>{String(row.observations)}</td><td>{String(row[`mean_${kind}_probability`])}</td><td>{String(row.observed_rate)}</td></tr>)}</tbody></table></div>
}
