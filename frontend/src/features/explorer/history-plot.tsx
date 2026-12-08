import { useEffect, useRef, useState } from "react"
import type { Schemas } from "@/api/types"

export default function HistoryPlot({ history }: { history: Schemas["History"] }) {
  const ref = useRef<HTMLDivElement>(null)
  const generation = useRef(0)
  const renderQueue = useRef<Promise<void>>(Promise.resolve())
  const identity = `${history.prediction_id}:${history.intersection_id}:${history.requested_days}`
  const [renderedIdentity, setRenderedIdentity] = useState<string | null>(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const element = ref.current
    if (!element) return
    let active = true
    const version = ++generation.current
    const ownsNode = () => generation.current === version
    let dispose: (() => void) | undefined
    setError(false)
    // Plotly rendering is asynchronous too. Serialize updates and guard cleanup
    // so an old cached window cannot purge a newer graph on the same DOM node.
    const task = renderQueue.current.catch(() => {}).then(async () => {
      const { default: Plotly } = await import("plotly.js-basic-dist-min")
      if (!active) return
      dispose = () => Plotly.purge(element)
      const probability = history.score_kind === "probability"
      await Plotly.react(element, [{ x: history.points.map(point => point.target_date), y: history.points.map(point => point.score), type: "bar", marker: { color: "#a34e32", opacity: 0.8 }, hovertemplate: `Target %{x|%Y-%m-%d}<br>${probability ? "Probability %{y:.2%}" : "Historical count %{y:,d}"}<extra></extra>` }], { autosize: true, height: 145, margin: { l: 43, r: 8, t: 8, b: 28 }, paper_bgcolor: "#FCFBF8", plot_bgcolor: "#FCFBF8", font: { family: "Segoe UI, Arial, sans-serif", size: 10, color: "#716d67" }, xaxis: { type: "date", gridcolor: "#efede8", tickformat: "%b %d", fixedrange: false }, yaxis: { tickformat: probability ? ".1%" : ",d", rangemode: "tozero", gridcolor: "#efede8", fixedrange: false }, showlegend: false, dragmode: "zoom", uirevision: `${history.prediction_id}:${history.intersection_id}:${history.requested_days}` }, { responsive: true, displayModeBar: false, scrollZoom: false, displaylogo: false })
      if (active && ownsNode()) setRenderedIdentity(identity)
    })
    renderQueue.current = task.catch(() => { if (active && ownsNode()) setError(true) })
    const resize = new ResizeObserver(() => {
      if (element.clientWidth) void renderQueue.current.then(() => import("plotly.js-basic-dist-min")).then(({ default: Plotly }) => { if (active && element.classList.contains("js-plotly-plot")) return Plotly.Plots.resize(element) }).catch(() => { if (active) setError(true) })
    })
    resize.observe(element)
    return () => { active = false; resize.disconnect(); void renderQueue.current.then(() => { if (ownsNode()) dispose?.() }) }
  }, [history, identity])
  return <>{error && <p role="alert">History chart unavailable; the verified range and values remain available below.</p>}<div ref={ref} className="history-plot" role="img" aria-busy={renderedIdentity !== identity} data-rendered-history={renderedIdentity ?? ""} style={{ visibility: renderedIdentity === identity ? "visible" : "hidden" }} aria-label={`${history.score_kind === "count" ? "Historical collision count" : "Calibrated probability"} history for ${history.intersection_id}`} /><details className="history-values"><summary>History values ({history.points.length})</summary><table><thead><tr><th>Target date</th><th>{history.score_kind === "count" ? "Count" : "Probability"}</th></tr></thead><tbody>{history.points.map(point => <tr key={point.target_date}><td>{point.target_date}</td><td>{point.score}</td></tr>)}</tbody></table></details></>
}
