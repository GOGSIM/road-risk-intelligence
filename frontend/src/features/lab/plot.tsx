import { useEffect, useRef, useState } from "react"
import type { Data, Layout } from "plotly.js"

export default function LabPlot({ identity, label, data, layout = {}, height = 220 }: { identity: string; label: string; data: Data[]; layout?: Partial<Layout>; height?: number }) {
  const node = useRef<HTMLDivElement>(null)
  const queue = useRef<Promise<void>>(Promise.resolve())
  const generation = useRef(0)
  const [rendered, setRendered] = useState<string | null>(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    const element = node.current
    if (!element) return
    const version = ++generation.current; let active = true
    const owns = () => generation.current === version
    let purge: (() => void) | undefined
    setError(false)
    queue.current = queue.current.catch(() => {}).then(async () => {
      const { default: Plotly } = await import("plotly.js-basic-dist-min")
      if (!active) return
      purge = () => Plotly.purge(element)
      // Plotly mutates trace/layout objects while deriving axis defaults. Keep
      // those mutations away from shared styles, React props and cached reports.
      await Plotly.react(element, structuredClone(data), structuredClone({ autosize: true, height, margin: { l: 51, r: 16, t: 12, b: 48 }, paper_bgcolor: "#FCFBF8", plot_bgcolor: "#FCFBF8", font: { family: "Segoe UI, Arial, sans-serif", size: 10, color: "#77736D" }, legend: { orientation: "h", y: -0.26, font: { size: 9 } }, hovermode: "closest", uirevision: identity, ...layout }), { responsive: true, displayModeBar: false, displaylogo: false })
      if (active && owns()) setRendered(identity)
    }).catch(() => { if (active && owns()) setError(true) })
    const observer = new ResizeObserver(() => {
      void queue.current.then(() => import("plotly.js-basic-dist-min")).then(({ default: Plotly }) => { if (active && element.clientWidth && element.classList.contains("js-plotly-plot")) return Plotly.Plots.resize(element) }).catch(() => { if (active) setError(true) })
    }); observer.observe(element)
    return () => { active = false; observer.disconnect(); void queue.current.then(() => { if (owns()) purge?.() }) }
  }, [identity, data, layout, height])
  return <>{error && <p role="alert">Chart rendering unavailable. Verified tables remain available.</p>}<div className="lab-plot" ref={node} role="img" aria-label={label} aria-busy={rendered !== identity} data-rendered-identity={rendered ?? ""} style={{ height, visibility: rendered === identity ? "visible" : "hidden" }} /></>
}
