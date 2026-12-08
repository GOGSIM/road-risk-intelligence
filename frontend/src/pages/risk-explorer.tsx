import { Database, FileChartColumn, Layers3, ListOrdered, Map, MapPinned, Play, ShieldCheck } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { useReadiness, summarize } from "@/hooks/readiness"
import { ConnectionNotice } from "@/components/readiness-panel"
import { DateControl, EmptyState, SearchInput, SegmentedControl, StateLabel, Toolbar } from "@/components/shared"
import { SetupDialog } from "@/components/setup-dialog"

export function RiskExplorer({ onReadiness }: { onReadiness: () => void }) {
  const state = useReadiness(); const summary = summarize(state)
  return <div className="risk-page" aria-label="Risk Explorer workspace"><Toolbar className="prediction-toolbar"><div className="toolbar-mode"><Layers3 aria-hidden size={22} /><strong>Historical<br />Risk Replay</strong></div>
    <div className="form-field period-field"><Label htmlFor="replay-period">Evaluation period</Label><Select disabled><SelectTrigger id="replay-period" aria-describedby="replay-unavailable"><SelectValue placeholder="Historical periods" /></SelectTrigger><SelectContent><SelectItem value="2019">2019 — Independent Test</SelectItem><SelectItem value="2020">2020 — Stress Test</SelectItem></SelectContent></Select></div>
    <DateControl label="Target date" value="" disabled />
    <div className="form-field ranking-field"><Label htmlFor="ranking-method">Ranking method</Label><Select disabled><SelectTrigger id="ranking-method" aria-describedby="replay-unavailable"><SelectValue placeholder="Official model" /></SelectTrigger><SelectContent><SelectItem value="model">ML Model</SelectItem><SelectItem value="historical">Historical Baseline</SelectItem></SelectContent></Select></div>
    <div className="form-field k-field"><Label>TOP-K</Label><SegmentedControl label="Planned TOP-K" value="20" onChange={() => {}} disabled options={["5", "10", "20", "50", "100"].map(value => ({ value, label: value }))} /></div>
    <Button disabled aria-describedby="replay-unavailable" className="run-button"><Play aria-hidden size={14} />Run prediction</Button><p id="replay-unavailable" className="toolbar-note">Replay controls are unavailable in this foundation release.</p>
  </Toolbar>
  <div className="risk-body"><aside className="ranking-sidebar" aria-label="Priority intersections"><div className="ranking-heading"><h2>Priority intersections</h2><span>No applied ranking</span></div><SearchInput label="Search intersection ID" placeholder="Search by intersection ID…" disabled /><Table aria-label="Priority intersection ranking"><TableHeader><TableRow><TableHead>#</TableHead><TableHead>Intersection ID</TableHead><TableHead>Risk</TableHead></TableRow></TableHeader><TableBody><TableRow><TableCell colSpan={3}><EmptyState icon={<ListOrdered size={25} />} title="No prediction applied">A historical prediction is required before a ranking can be shown.</EmptyState></TableCell></TableRow></TableBody></Table><div className="sidebar-footnote">Ranking and selection tools are planned.</div></aside>
    <section className="map-workspace" aria-label="Map workspace"><div className="workspace-intro"><span className="eyebrow">Risk Explorer</span><h1>Historical risk workspace</h1><p className="intro-description">Start with verified local inputs.</p><ConnectionNotice />
      {state.phase === "connected" && !state.isRefreshing && <><div className="resource-strip"><div><Database size={17} aria-hidden /><span>Replay inputs</span><StateLabel value={summary.inferenceReady ? "READY" : "PREPARATION_REQUIRED"} /></div><div><FileChartColumn size={17} aria-hidden /><span>Analytics inputs</span><StateLabel value={summary.ready?.workflows.model_lab_analytics?.status} /></div><div><MapPinned size={17} aria-hidden /><span>Geographic data</span><StateLabel value={summary.ready?.geography.status} /></div></div></>}
      <div className="planned-workspace"><Map size={31} strokeWidth={1.3} aria-hidden /><div><h2>Map and ranking tools are planned</h2><p>No map, scores or outcomes have been requested. This workspace will support historical replay in a later release.</p></div></div><div className="workspace-actions"><Button variant="outline" size="sm" onClick={onReadiness}><ShieldCheck aria-hidden size={15} />View local readiness</Button><SetupDialog /></div>
    </div><span className="workspace-caption">Geographic visualization is not implemented in this release.</span></section>
  </div><footer className="workspace-status"><span><Layers3 aria-hidden size={14} />Historical mode</span><span>No prediction applied</span><button onClick={onReadiness}>Data readiness</button><span className="status-spacer" /><span>Observed outcomes: off</span><span>Export unavailable</span></footer></div>
}
