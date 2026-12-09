import { useRef, useState } from "react"
import { Database, FileCheck2, RefreshCw, ShieldCheck } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Checkbox } from "@/components/ui/checkbox"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Switch } from "@/components/ui/switch"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion"
import { useReadiness, summarize } from "@/hooks/readiness"
import { workflowNames, workflowLabels } from "@/api/types"
import { formatCheckedAt } from "@/lib/format"
import { EmptyState, ErrorState, LoadingState, SearchInput, SegmentedControl, StateLabel, StatusIndicator } from "./shared"

export function RetryButton() {
  const state = useReadiness()
  return <Button variant="outline" size="sm" disabled={state.isRefreshing} onClick={() => void state.refresh()}><RefreshCw aria-hidden size={14} className={state.isRefreshing ? "animate-spin" : ""} />{state.isRefreshing ? "Retrying…" : "Retry"}</Button>
}

export function ConnectionNotice() {
  const state = useReadiness()
  if (state.isRefreshing) return <LoadingState />
  if (state.phase === "offline" || state.phase === "error") return <ErrorState title={state.phase === "offline" ? "Backend unavailable" : "Readiness unavailable"} message={state.error?.message ?? "The local service could not be checked."} action={<RetryButton />}><p className="state-help">{state.error?.nextAction}</p></ErrorState>
  const summary = summarize(state)
  if (!summary.ready) return <ErrorState title="Repository contracts unavailable" message={state.snapshot?.status.reasons?.[0]?.message ?? "Required local contracts could not be verified."} action={<RetryButton />} />
  if (!summary.allReady) return <div className="partial-notice" role="status"><ShieldCheck aria-hidden size={18} /><div><strong>Partial readiness</strong><p>{summary.analyticsReady ? "Aggregate analytics inputs are available. " : "Analytics inputs need attention. "}{!summary.artifactReady ? "The official model artifact needs attention. Historical baseline does not require the classifier." : !summary.inferenceReady ? "Historical replay inputs are not prepared." : "Some local workflows need preparation."}</p></div></div>
  return null
}

export function WorkflowTable({ compact = false }: { compact?: boolean }) {
  const state = useReadiness(); const { ready } = summarize(state)
  return <Table aria-label="Local workflow readiness"><TableHeader><TableRow><TableHead>Workflow</TableHead><TableHead>Local inputs</TableHead>{!compact && <TableHead>Interface</TableHead>}</TableRow></TableHeader><TableBody>
    {workflowNames.map(name => <TableRow key={name}><TableCell>{workflowLabels[name]}</TableCell><TableCell><StateLabel value={ready?.workflows[name]?.status} /></TableCell>{!compact && <TableCell className="secondary-text">{name === "official_retraining" || name === "custom_experiments" ? "Training interface planned" : name === "full_research_reproduction_inputs" ? "Setup prerequisite" : name === "model_lab_analytics" ? "Model Lab · read-only" : name === "geographic_visualization" ? "Risk Explorer map" : "Risk Explorer"}</TableCell>}</TableRow>)}
  </TableBody></Table>
}

export function ReadinessPanel({ open, onOpenChange }: { open: boolean; onOpenChange: (value: boolean) => void }) {
  const state = useReadiness(); const summary = summarize(state)
  const [view, setView] = useState<"workflows" | "files">("workflows")
  const [search, setSearch] = useState("")
  const [issuesOnly, setIssuesOnly] = useState(false)
  const [category, setCategory] = useState("all")
  const returnFocus = useRef<HTMLElement | null>(null)
  const ready = summary.ready
  const workflows = workflowNames.filter(name => workflowLabels[name].toLowerCase().includes(search.toLowerCase()) && (!issuesOnly || ready?.workflows[name]?.status !== "READY") && (category === "all" || (category === "replay" ? name.startsWith("official_inference") : name === "model_lab_analytics")))
  const files = [...(ready?.raw_datasets ?? []), ...(ready?.processed_datasets ?? [])].filter(file => file.local_path.toLowerCase().includes(search.toLowerCase()) && (!issuesOnly || file.status !== "READY"))
  return <Dialog open={open} onOpenChange={onOpenChange}><DialogContent className="readiness-drawer" onOpenAutoFocus={() => { returnFocus.current = document.activeElement instanceof HTMLElement ? document.activeElement : null }} onCloseAutoFocus={event => { event.preventDefault(); const target = returnFocus.current?.isConnected ? returnFocus.current : document.querySelector<HTMLElement>(".status-button"); target?.focus() }}><DialogHeader><DialogTitle>Local readiness</DialogTitle><DialogDescription>Verified prerequisites, independent of model loading.</DialogDescription></DialogHeader>
    <div className="drawer-scroll"><ConnectionNotice />
      <div className="readiness-facts"><div><span>Connection</span><StatusIndicator label={state.phase === "connected" ? "Connected" : state.isRefreshing ? "Checking" : "Unavailable"} tone={state.phase === "connected" ? "success" : "neutral"} /></div><div><span>Artifact integrity</span><StateLabel value={ready?.model_artifact.status} /></div><div><span>Model load state</span><strong>{summary.current?.status.model_load_state === "NOT_LOADED" ? "Not loaded · expected" : summary.current?.status.model_load_state === "LOADED" ? "Loaded" : summary.current ? "Unavailable" : "Not checked"}</strong></div><div><span>Last complete check</span><span>{formatCheckedAt(state.checkedAt)}</span></div></div>
      <p className="muted-note">Not loaded is normal before inference. No inference is run by a readiness check.</p>
      <div className="drawer-tools"><SegmentedControl label="Readiness view" value={view} onChange={setView} options={[{ value: "workflows", label: "Workflows" }, { value: "files", label: "Files" }]} /><SearchInput label="Filter readiness" placeholder="Filter by name…" value={search} onChange={event => setSearch(event.target.value)} />
        {view === "workflows" && <Select value={category} onValueChange={setCategory}><SelectTrigger aria-label="Workflow category"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="all">All workflows</SelectItem><SelectItem value="replay">Historical replay</SelectItem><SelectItem value="analytics">Aggregate analytics</SelectItem></SelectContent></Select>}
        <div className="check-row"><Checkbox id="issues-only" checked={issuesOnly} onCheckedChange={value => setIssuesOnly(value === true)} /><Label htmlFor="issues-only">Show only issues</Label></div>
      </div>
      {view === "workflows" ? workflows.length ? <Table aria-label="Filtered workflow readiness"><TableHeader><TableRow><TableHead>Workflow</TableHead><TableHead>Inputs</TableHead></TableRow></TableHeader><TableBody>{workflows.map(name => <TableRow key={name}><TableCell>{workflowLabels[name]}<p className="table-note">{ready?.workflows[name]?.next_action ?? ready?.workflows[name]?.scope}</p></TableCell><TableCell><StateLabel value={ready?.workflows[name]?.status} /></TableCell></TableRow>)}</TableBody></Table> : <EmptyState icon={<FileCheck2 size={26} />} title="No matching workflows">{issuesOnly ? "No issues match this filter." : "Try another search or category."}</EmptyState> : files.length ? <Table aria-label="Dataset readiness"><TableHeader><TableRow><TableHead>Registered dataset</TableHead><TableHead>Status</TableHead></TableRow></TableHeader><TableBody>{files.map(file => <TableRow key={file.local_path}><TableCell><code className="file-path">{file.local_path}</code><p className="table-note">{file.status === "READY" ? `SHA-256 ${file.actual_sha256?.slice(0, 12)}…` : file.next_action}</p></TableCell><TableCell><StateLabel value={file.status} /></TableCell></TableRow>)}</TableBody></Table> : <EmptyState icon={<Database size={26} />} title="No matching datasets">Connect to the backend or adjust the filter.</EmptyState>}
      <Accordion type="single" collapsible className="readiness-help"><AccordionItem value="checks"><AccordionTrigger>What these checks mean</AccordionTrigger><AccordionContent><p>Input readiness does not mean a training or prediction interface is implemented. Aggregate reports can be available while datasets or geography are missing.</p><p>Canonical hash mismatches require investigation; generated files cannot silently replace a damaged reference.</p></AccordionContent></AccordionItem></Accordion>
      <div className="switch-row"><div><Label htmlFor="automatic-checks">Automatic connection checks</Label><p className="table-note">Lightweight health check every 5 seconds.</p></div><Switch id="automatic-checks" checked={state.autoCheck} onCheckedChange={state.setAutoCheck} /></div>
      <p className="muted-note">Data redistribution remains under review. Geometry is contemporary, not proof of historical network continuity.</p>
    </div><div className="drawer-footer"><Button variant="outline" onClick={() => void state.refresh()} disabled={state.isRefreshing}><RefreshCw size={14} aria-hidden />{state.isRefreshing ? "Refreshing…" : "Refresh readiness"}</Button></div>
  </DialogContent></Dialog>
}
