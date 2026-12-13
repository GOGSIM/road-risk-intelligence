import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react"
import { ChartColumn, CloudSun, Layers3, LocateFixed, TrafficCone, X } from "lucide-react"
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion"
import { Button } from "@/components/ui/button"
import { ErrorState, IconButton, LoadingState, SegmentedControl } from "@/components/shared"
import { formatCount, formatIsoDate, formatPercentile, formatProbability, NA } from "@/lib/format"
import { staleIdentity, type WindowDays } from "./contracts"
import type { Explorer } from "./use-explorer"
import { useResource } from "./use-resource"

const HistoryPlot = lazy(() => import("./history-plot"))
const number = (value: number | null | undefined, unit = "", digits = 1) => value === null || value === undefined || !Number.isFinite(value) ? NA : `${new Intl.NumberFormat("en-US", { maximumFractionDigits: digits }).format(value)}${unit}`
const yesNo = (value: number | null) => value === null ? NA : value === 1 ? "Yes" : value === 0 ? "No" : NA
function Facts({ values }: { values: readonly (readonly [string, string])[] }) { return <dl className="detail-facts">{values.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl> }

export function DetailsPanel({ explorer: e, onCenter, onClose }: { explorer: Explorer; onCenter: () => void; onClose: () => void }) {
  const { applied, selected, api } = e
  const [days, setDays] = useState<WindowDays>(30)
  const [sections, setSections] = useState<string[]>([])
  const [loadedIdentity, setLoadedIdentity] = useState<string | null>(null)
  const id = applied?.prediction_id ?? ""; const k = applied?.top_k
  const appliedRef = useRef(applied); appliedRef.current = applied
  const readinessEpoch = e.readiness.checkedAt; const geographicIdentity = e.geography?.fingerprint
  const method = applied?.ranking_method
  const key = id && selected && !e.stale ? `${id}:${selected}` : null
  const loadDetails = useCallback(async (signal: AbortSignal) => {
    const { ranking, ...raw } = await api.details(id, selected ?? "", { top_k: appliedRef.current?.top_k }, signal)
    void ranking // current applied.ranking is the sole source of rank/selection
    return raw
  }, [api, id, selected])
  // Raw features belong to applied identity/selection, not K. Read the current
  // K when an actual load/retry starts; a K-only update must not refetch them.
  const loadHistory = useCallback((signal: AbortSignal) => api.appliedHistory(id, selected ?? "", { days }, signal), [api, id, selected, days])
  const loadExplanation = useCallback((signal: AbortSignal) => api.explanation(id, selected ?? "", signal), [api, id, selected])
  const detailsKey = key ? `${key}:${readinessEpoch}:${geographicIdentity ?? "no-geography"}` : null
  const details = useResource(detailsKey, loadDetails, e.caches.details)
  useEffect(() => { if (details.value && key) setLoadedIdentity(key) }, [details.value, key])
  // Give raw details priority over cold history reads. K does not change this
  // identity, so changing selection coverage cannot restart history inference.
  const history = useResource(key && loadedIdentity === key ? `${key}:${days}` : null, loadHistory, e.caches.history)
  const explanation = useResource(key && method === "model" && sections.includes("explanation") ? key : null, loadExplanation, e.caches.explanation)
  const markError = e.markError
  useEffect(() => { for (const error of [details.error, history.error, explanation.error]) if (error && staleIdentity(error)) markError(error) }, [details.error, history.error, explanation.error, markError])
  if (!applied || !selected) return null
  const row = applied.ranking.find(item => item.intersection_id === selected)
  if (!row) return null
  const name = e.geography?.features.find(feature => feature.properties.intersection_id === selected)?.properties.display_name
  const d = details.value; const h = history.value; const x = explanation.value
  return <aside className="intersection-details" aria-label={`Intersection details ${selected}`} aria-busy={details.loading} data-prediction-id={id} data-selected-id={selected} data-target-date={applied.target_date} data-top-k={k}>
    <header className="details-heading"><div><h2>{name || `Intersection ${selected}`}</h2><span>Intersection {selected}</span></div><IconButton label="Center on map" disabled={!e.geography} onClick={onCenter}><LocateFixed /></IconButton><IconButton label="Close intersection details" onClick={onClose}><X /></IconButton></header>
    <div className="details-scroll"><div className="detail-applied">Applied target {formatIsoDate(applied.target_date)} · {method === "model" ? "Calibrated LR" : "Historical baseline"}</div>
      <div className="risk-indicator"><div><span>{method === "model" ? "Estimated next-day risk" : "Collisions during previous 365 days"}</span><strong>{method === "model" ? formatProbability(row.calibrated_probability) : formatCount(row.historical_count)}</strong></div><div><span>Rank</span><b>{row.daily_rank} <small>of 666</small></b><small>{formatPercentile(row.risk_percentile)}</small><span className={row.selected_top_k ? "priority-tag" : "outside-tag"}>{row.selected_top_k ? `TOP-${k} priority` : `Outside TOP-${k}`}</span></div></div>
      <section className="risk-history"><div className="detail-section-heading"><h3>{method === "model" ? "Risk history" : "Historical count history"}</h3><SegmentedControl label="History window" value={String(days)} onChange={value => setDays(Number(value) as WindowDays)} options={[7, 30, 90, 365].map(value => ({ value: String(value), label: `${value}d` }))} /></div>
        {history.loading && <LoadingState />}{history.error && <ErrorState title="History unavailable" message={history.error.message} action={<Button size="xs" onClick={history.reload}>Retry history</Button>} />}
        {h && <><p className="history-range">{formatIsoDate(h.actual_start)} – {formatIsoDate(h.actual_end)}{h.partial_history ? " · Partial history" : ` · ${h.points.length} days`}</p><Suspense fallback={<p>Loading interactive history…</p>}><HistoryPlot history={h} /></Suspense><p className="detail-note">Through applied target date, inclusive. {h.partial_history && `Requested from ${h.requested_start}. `}{method === "model" ? "Calibrated probabilities" : "Historical counts"}; verified prepared features.</p></>}
      </section>
      {details.loading && <LoadingState />}{details.error && <ErrorState title="Details unavailable" message={details.error.message} action={<Button size="xs" onClick={details.reload}>Retry details</Button>} />}
      {d && <><p className="detail-note">{d.geographic_available ? "Verified WGS84 geography" : "Geographic metadata unavailable"} · Raw features; missing values shown as N/A.{details.refreshing && " Cached features · verifying applied identity."}</p><Accordion type="multiple" value={sections} onValueChange={setSections}>
        <AccordionItem value="collisions"><AccordionTrigger><span><ChartColumn size={15} />Collision history</span></AccordionTrigger><AccordionContent><Facts values={[["Total recorded", formatCount(d.collision_history.historical_collision_count)], ["Last 7 days", formatCount(d.collision_history.collisions_7d)], ["Last 30 days", formatCount(d.collision_history.collisions_30d)], ["Last 90 days", formatCount(d.collision_history.collisions_90d)], ["Last 365 days", formatCount(d.collision_history.collisions_365d)]]} /></AccordionContent></AccordionItem>
        <AccordionItem value="traffic"><AccordionTrigger><span><TrafficCone size={15} />Traffic characteristics</span></AccordionTrigger><AccordionContent><Facts values={[["AADT", number(d.traffic.aadt, " vehicles/day", 0)], ["Trucks", number(d.traffic.truck_percentage, "%")], ["Pedestrian volume", number(d.traffic.pedestrian_volume, "", 0)], ["Bicycle volume", number(d.traffic.bicycle_volume, "", 0)], ["Measurement age", number(d.traffic.traffic_measurement_age, " days", 0)]]} /><p className="detail-note">{d.traffic_note}</p></AccordionContent></AccordionItem>
        <AccordionItem value="weather"><AccordionTrigger><span><CloudSun size={15} />Weather conditions</span></AccordionTrigger><AccordionContent><Facts values={[["Mean temperature", number(d.weather.temperature_lag_2d, " °C")], ["Precipitation", number(d.weather.precipitation_lag_2d, " mm")], ["Snowfall", number(d.weather.snowfall_lag_2d, " cm")], ["Freezing", yesNo(d.weather.is_freezing)], ["Weather missing", yesNo(d.weather.weather_missing)]]} /><p className="detail-note">Observed weather: {d.weather_date}. Two-day lag relative to prediction date {applied.prediction_date}; not target-day weather.</p></AccordionContent></AccordionItem>
        {method === "model" && <AccordionItem value="explanation"><AccordionTrigger><span><Layers3 size={15} />Model explanation</span></AccordionTrigger><AccordionContent>{explanation.loading && <p>Loading logit contributions…</p>}{explanation.error && <ErrorState title="Explanation unavailable" message={explanation.error.message} action={<Button size="xs" onClick={explanation.reload}>Retry explanation</Button>} />}{x && <><p className="detail-note">Additive raw logit contributions, not causal influence.</p><Facts values={[["Raw intercept", number(x.intercept, "", 8)], ...["Collision History", "Traffic", "Calendar", "Weather"].map(group => [group, number(x.groups[group], "", 8)] as const), ["Reconstructed raw logit", number(x.reconstructed_logit, "", 8)], ["Actual raw logit", number(x.raw_logit, "", 8)]]} /><h4>Separate calibration transformation</h4><p className="calibration-formula">logit = {number(x.calibration_slope, "", 6)} × raw logit + {number(x.calibration_intercept, "", 6)}</p><Facts values={[["Calibrated logit", number(x.calibrated_logit, "", 8)], ["Calibrated probability", formatProbability(x.calibrated_probability)]]} /></>}</AccordionContent></AccordionItem>}
      </Accordion></>}
      <p className="detail-note research-limit">Historical replay · Fixed cohort · Historical traffic · Single weather station · Calibration drift and selection concentration may affect interpretation. No geographic-generalization claim.</p>
    </div>
  </aside>
}
