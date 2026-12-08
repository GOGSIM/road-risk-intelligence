import { useEffect, useRef, useState } from "react"
import { Download, LoaderCircle } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import { Checkbox } from "@/components/ui/checkbox"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { RequestGate, failure, staleIdentity } from "./contracts"
import type { Explorer } from "./use-explorer"
import type { ApiError } from "@/api/client"

export function ExportDialog({ explorer: e }: { explorer: Explorer }) {
  const [open, setOpen] = useState(false)
  const [scope, setScope] = useState<"top-k" | "all" | "selected">("top-k")
  const [includeOutcomes, setIncludeOutcomes] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<ApiError | null>(null)
  const gate = useRef(new RequestGate())
  const identity = `${e.applied?.prediction_id}:${e.applied?.top_k}:${e.selected}`
  useEffect(() => { const current = gate.current; current.cancel(); setBusy(false); setError(null); return () => current.cancel() }, [identity, open])
  const download = async () => {
    if (!e.applied) return
    const ticket = gate.current.start(); setBusy(true); setError(null)
    try {
      const { blob, filename } = await e.api.exportCsv({ prediction_id: e.applied.prediction_id, top_k: e.applied.top_k, scope, ...(scope === "selected" && e.selected ? { intersection_id: e.selected } : {}), include_outcomes: includeOutcomes }, ticket.signal)
      if (!ticket.current()) return
      const url = URL.createObjectURL(blob)
      try {
        const anchor = document.createElement("a"); anchor.href = url; anchor.download = filename; document.body.append(anchor); anchor.click(); anchor.remove()
      } finally { setTimeout(() => URL.revokeObjectURL(url), 0) }
      setOpen(false)
    } catch (problem) { if (ticket.current()) { const issue = failure(problem); setError(issue); if (staleIdentity(issue)) e.markError(issue) } }
    finally { if (ticket.current()) setBusy(false) }
  }
  return <Dialog open={open} onOpenChange={value => { setOpen(value); if (value) { setIncludeOutcomes(false); if (scope === "selected" && !e.selected) setScope("top-k") } }}><DialogTrigger asChild><Button variant="outline" size="sm" disabled={!e.applied || e.stale || e.busy !== null || e.readiness.phase !== "connected"}><Download size={15} aria-hidden />Export CSV</Button></DialogTrigger><DialogContent className="export-dialog"><DialogHeader><DialogTitle>Export applied prediction</DialogTitle><DialogDescription>{e.applied?.target_date} · {e.applied?.ranking_method === "historical" ? "Historical counts" : "Calibrated LR"} · TOP-{e.applied?.top_k}</DialogDescription></DialogHeader>
    <div className="export-fields"><Label htmlFor="export-scope">Rows to export</Label><Select value={scope} onValueChange={value => { if (value === "top-k" || value === "all" || value === "selected") setScope(value) }}><SelectTrigger id="export-scope"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="top-k">Current TOP-K ({e.applied?.top_k})</SelectItem><SelectItem value="all">All intersections (666)</SelectItem><SelectItem value="selected" disabled={!e.selected}>Selected intersection {e.selected ?? "(none)"}</SelectItem></SelectContent></Select>
      <div className="check-row"><Checkbox id="export-outcomes" checked={includeOutcomes} onCheckedChange={value => setIncludeOutcomes(value === true)} /><Label htmlFor="export-outcomes">Include observed outcomes (target)</Label></div><p className="detail-note">Independent explicit opt-in; map outcomes visibility does not change this choice.</p>
      <p className="detail-note">Import intersection_id as text in spreadsheets to preserve leading zeros. Data redistribution remains under review.</p>
      {error && <div role="alert"><strong>{error.message}</strong><p>{error.nextAction}</p></div>}
    </div><div className="dialog-actions"><Button disabled={busy || e.stale || !e.applied || (scope === "selected" && !e.selected)} onClick={() => void download()}>{busy ? <LoaderCircle size={15} className="animate-spin" aria-hidden /> : <Download size={15} aria-hidden />}{busy ? "Downloading…" : "Download CSV"}</Button></div>
  </DialogContent></Dialog>
}
