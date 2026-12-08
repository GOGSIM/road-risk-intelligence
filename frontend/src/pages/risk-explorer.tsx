import { lazy, Suspense, useState } from "react"
import { Layers3, ShieldCheck } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Switch } from "@/components/ui/switch"
import { Label } from "@/components/ui/label"
import { ConnectionNotice } from "@/components/readiness-panel"
import { EmptyState, ErrorState } from "@/components/shared"
import { formatIsoDate, formatProbability } from "@/lib/format"
import { useExplorer } from "@/features/explorer/use-explorer"
import { PredictionToolbar } from "@/features/explorer/toolbar"
import { RankingPanel } from "@/features/explorer/ranking-panel"
import { DetailsPanel } from "@/features/explorer/details-panel"
import { ExportDialog } from "@/features/explorer/export-dialog"
import { SetupDialog } from "@/components/setup-dialog"
import type { ExplorerApi } from "@/features/explorer/contracts"

const RiskMap = lazy(() => import("@/features/explorer/risk-map"))

export function RiskExplorer({ onReadiness, active = true, api }: { onReadiness: () => void; active?: boolean; api?: ExplorerApi }) {
  const e = useExplorer(active, api)
  const [all, setAll] = useState(false)
  const [centerRequest, setCenterRequest] = useState(0)
  const select = (id: string, fromMap = false) => {
    e.setSelected(id)
    if (fromMap && !e.applied?.ranking.find(row => row.intersection_id === id)?.selected_top_k) setAll(true)
  }
  const closeDetails = () => {
    const id = e.selected; e.setSelected(null)
    requestAnimationFrame(() => { if (id) document.querySelector<HTMLElement>(`.ranking-row[data-intersection="${id}"]`)?.focus() })
  }
  const a = e.applied
  return <div className="risk-page explorer-page" aria-label="Risk Explorer workspace" data-prediction-id={a?.prediction_id ?? ""} data-applied-target={a?.target_date ?? ""} data-applied-method={a?.ranking_method ?? ""} data-applied-k={a?.top_k ?? ""}>
    <h1 className="sr-only">Historical risk workspace</h1><PredictionToolbar explorer={e} />
    <div className="applied-bar" role="status">{a ? <><strong>{e.stale ? "Stale applied result" : "Applied result"}</strong><span>Target {formatIsoDate(a.target_date)}</span><span>Issued {formatIsoDate(a.prediction_date)}</span><span>{a.ranking_method === "model" ? "Ottawa V2 · Calibrated LR" : "Historical Baseline · 365d"}</span><span>TOP-{a.top_k}</span>{e.pending && <b>Pending changes</b>}</> : <><strong>Historical replay</strong><span>No prediction applied · Select a date and run prediction</span></>}<div className="applied-actions"><SetupDialog /><button onClick={onReadiness}><ShieldCheck size={12} aria-hidden />Local readiness</button></div></div>
    <div className="risk-body"><RankingPanel applied={a} geography={e.geography} selected={e.selected} onSelect={e.setSelected} all={all} setAll={setAll} />
      <section className="explorer-workspace" aria-label="Map workspace">
        {e.geography ? <Suspense fallback={<div className="map-loading">Loading interactive map…</div>}><RiskMap geography={e.geography} applied={a} selected={e.selected} outcomes={e.outcomes.value} onSelect={id => select(id, true)} centerRequest={centerRequest} active={active} /></Suspense> : <div className="geography-empty"><EmptyState title={e.geoResource.loading ? "Loading geographic metadata…" : "Geography unavailable"}>{e.geoResource.error?.message ?? "Verified local WGS84 points are required for map display."} Ranking, details and CSV work independently.</EmptyState><Button variant="outline" size="sm" disabled={e.geoResource.loading} onClick={e.geoResource.reload}>Retry geography</Button></div>}
        <div className="explorer-notices"><ConnectionNotice />{e.datesResource.error && <ErrorState title="Historical dates unavailable" message={e.datesResource.error.message} action={<Button size="xs" onClick={e.datesResource.reload}>Retry dates</Button>} />}{e.error && <ErrorState title={e.stale ? "Prediction identity expired" : "Replay request failed"} message={e.error.message} action={<Button size="xs" disabled={!e.canRun} onClick={() => void e.run()}>{e.stale ? "Reapply prediction" : "Retry prediction"}</Button>}><p>{e.stale ? "The backend restarted, evicted this result or detected changed inputs. Reapply explicitly; the old result has not been replaced." : e.error.nextAction}</p></ErrorState>}{e.outcomes.error && !e.stale && <ErrorState title="Observed outcomes unavailable" message={e.outcomes.error.message} action={<Button size="xs" onClick={e.outcomes.reload}>Retry outcomes</Button>} />}</div>
        {a && e.selected && <DetailsPanel explorer={e} onCenter={() => setCenterRequest(value => value + 1)} onClose={closeDetails} />}
        {e.outcomesOn && e.outcomes.value && <div className="outcomes-summary" aria-label="Observed outcome summary" data-top-k={e.outcomes.value.top_k} data-prediction-id={e.outcomes.value.prediction_id}><strong>Observed positive intersection-days: {e.outcomes.value.total_positives}</strong><span>Captured {e.outcomes.value.captured_positives} · Missed {e.outcomes.value.missed_positives}</span><span>Precision {formatProbability(e.outcomes.value.daily_precision)} · Recall {formatProbability(e.outcomes.value.daily_recall)}</span></div>}
      </section>
    </div><footer className="workspace-status explorer-status"><span><Layers3 aria-hidden size={14} />{a ? `${a.cohort_size} intersections` : e.geography ? `${e.geography.features.length} intersections` : "Cohort N/A"}</span><span>{a ? `${a.top_k} selected` : "No applied selection"}</span><span>{a ? `${new Intl.NumberFormat("en-US", { style: "percent", maximumFractionDigits: 1 }).format(a.coverage)} coverage` : "Coverage N/A"}</span><span className="historical-mode">Historical mode</span><span className="status-spacer" /><div className="outcomes-switch"><Switch id="observed-outcomes" checked={e.outcomesOn} onCheckedChange={e.setOutcomesOn} disabled={!a || e.stale || e.busy !== null} /><Label htmlFor="observed-outcomes">Show observed outcomes</Label>{e.outcomes.loading && <small>Loading…</small>}</div><ExportDialog explorer={e} /></footer>
  </div>
}
