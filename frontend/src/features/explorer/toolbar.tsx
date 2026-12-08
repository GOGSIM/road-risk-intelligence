import { ChevronLeft, ChevronRight, Layers3, LoaderCircle, Play } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { IconButton, SegmentedControl, Toolbar } from "@/components/shared"
import { formatIsoDate } from "@/lib/format"
import { issuedDate, kOptions, type K } from "./contracts"
import type { Explorer } from "./use-explorer"

export function PredictionToolbar({ explorer: e }: { explorer: Explorer }) {
  const dates = e.periodDates?.target_dates ?? []
  const index = dates.indexOf(e.requested.target_date)
  const changePeriod = (value: string) => {
    const period = value === "2020" ? 2020 : 2019
    const available = e.dates?.periods.find(item => item.period === period)
    const corresponding = `${period}${e.requested.target_date.slice(4)}`
    e.changeSettings({ period, target_date: available?.target_dates.includes(corresponding) ? corresponding : available?.target_dates[0] ?? "" })
  }
  const unavailable = e.readiness.phase !== "connected" ? "Connect to the local backend to replay historical dates." : e.datesResource.loading ? "Checking available dates…" : !dates.includes(e.requested.target_date) ? "Choose a target date present in the prepared dataset." : e.requested.ranking_method === "model" && !e.summary.artifactReady ? "Official artifact unavailable. Historical baseline can use prepared data without the classifier." : null
  return <Toolbar className="prediction-toolbar explorer-toolbar"><div className="toolbar-mode"><Layers3 aria-hidden size={22} /><strong>Historical<br />Risk Replay</strong></div>
    <div className="form-field period-field"><Label htmlFor="replay-period">Evaluation period</Label><Select value={String(e.requested.period)} onValueChange={changePeriod} disabled={!e.dates}><SelectTrigger id="replay-period"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="2019">2019 — Independent Test</SelectItem><SelectItem value="2020">2020 — Stress Test</SelectItem></SelectContent></Select></div>
    <div className="form-field target-field"><Label htmlFor="target-date">Target date</Label><div className="day-control"><IconButton label="Previous day" disabled={index <= 0} onClick={() => { const date = dates[index - 1]; if (date) e.changeSettings({ target_date: date }) }}><ChevronLeft /></IconButton><Input id="target-date" type="date" value={e.requested.target_date} min={dates[0]} max={dates.at(-1)} disabled={!dates.length} onChange={event => e.changeSettings({ target_date: event.target.value })} aria-invalid={!!e.requested.target_date && !dates.includes(e.requested.target_date)} /><IconButton label="Next day" disabled={index < 0 || index >= dates.length - 1} onClick={() => { const date = dates[index + 1]; if (date) e.changeSettings({ target_date: date }) }}><ChevronRight /></IconButton></div><small>Prediction issued: {formatIsoDate(issuedDate(e.requested.target_date))}</small></div>
    <div className="form-field ranking-field"><Label htmlFor="ranking-method">Ranking method</Label><Select value={e.requested.ranking_method} onValueChange={value => e.changeSettings({ ranking_method: value === "historical" ? "historical" : "model" })}><SelectTrigger id="ranking-method"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="model">Ottawa V2 · Calibrated LR</SelectItem><SelectItem value="historical">Historical Baseline · 365d</SelectItem></SelectContent></Select></div>
    <div className="form-field k-field"><Label>TOP-K</Label><SegmentedControl label="TOP-K selection" value={String(e.k)} onChange={value => void e.changeK(Number(value) as K)} disabled={e.busy === "prediction" || e.stale || (e.applied !== null && e.readiness.phase !== "connected")} options={kOptions.map(value => ({ value: String(value), label: String(value) }))} /></div>
    <Button className="run-button" disabled={!e.canRun || e.busy === "prediction"} onClick={() => void e.run()} aria-describedby="replay-help">{e.busy === "prediction" ? <LoaderCircle aria-hidden size={14} className="animate-spin" /> : <Play aria-hidden size={14} />}{e.busy === "prediction" ? "Predicting…" : "Run prediction"}</Button>
    <p id="replay-help" className={`toolbar-note ${e.pending ? "pending-note" : ""}`} role="status">{e.pending ? "Pending changes · previous applied result remains visible" : e.busy === "top-k" ? "Updating TOP-K · scores and ranks remain unchanged" : unavailable ?? "Historical replay only · no model training"}</p>
  </Toolbar>
}
