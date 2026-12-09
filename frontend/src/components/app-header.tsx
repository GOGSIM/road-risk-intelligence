import { GitFork, Info, Monitor, RefreshCw } from "lucide-react"
import { useRef, useState } from "react"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { useReadiness, summarize } from "@/hooks/readiness"
import type { LabSection, Route } from "@/hooks/navigation"
import { IconButton, StatusIndicator } from "./shared"

export function ProjectLogo() {
  return <svg viewBox="0 0 36 36" width="34" height="34" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round"><path d="M4 13h7a2 2 0 0 0 2-2V4M23 4v7a2 2 0 0 0 2 2h7M32 23h-7a2 2 0 0 0-2 2v7M13 32v-7a2 2 0 0 0-2-2H4M18 3v10M23 18h10M18 23v10M3 18h10" /></svg>
}

export function AppHeader({ route, lastLab, onReadiness }: { route: Route; lastLab: LabSection; onReadiness: () => void }) {
  const state = useReadiness(); const summary = summarize(state)
  const [about, setAbout] = useState(false)
  const aboutTrigger = useRef<HTMLButtonElement>(null)
  const model = summary.current?.models.models[0]
  return <><header className="app-header"><a className="project-brand" href="#risk-explorer" aria-label="Road Accident Risk Intelligence home"><ProjectLogo /><span><strong>Road Accident Risk Intelligence</strong><small>Ottawa V2</small></span></a>
    <nav className="primary-navigation" aria-label="Main navigation"><a href="#risk-explorer" aria-current={route.page === "risk" ? "page" : undefined}>Risk Explorer</a><a href={`#model-lab/${lastLab}`} aria-current={route.page === "lab" ? "page" : undefined}>Model Lab</a></nav>
    <div className="header-tools"><span className="local-mode"><Monitor aria-hidden size={14} />Local Mode</span><button className="status-button" onClick={onReadiness} aria-live="polite" aria-label={`View readiness: ${summary.label}`}><StatusIndicator label={summary.label} tone={summary.tone} loading={state.isRefreshing} /></button>
      <Tooltip><TooltipTrigger asChild><span tabIndex={0} className="model-version" aria-label={model ? `Official model ${model.model_version}` : "Model metadata unavailable"}>{model ? "V2 · LR" : "Version N/A"}</span></TooltipTrigger><TooltipContent>{model?.model_version ?? "Connect to load model metadata"}</TooltipContent></Tooltip>
      <span className="header-divider" /><Tooltip><TooltipTrigger asChild><a className="icon-link" href="https://github.com/GOGSIM/road-risk-intelligence" target="_blank" rel="noreferrer" aria-label="GitHub repository"><GitFork size={19} aria-hidden /></a></TooltipTrigger><TooltipContent>Project repository</TooltipContent></Tooltip>
      <IconButton ref={aboutTrigger} label="About this workspace" onClick={() => setAbout(true)}><Info size={18} /></IconButton><IconButton label="Refresh local readiness" disabled={state.isRefreshing} onClick={() => void state.refresh()}><RefreshCw size={16} className={state.isRefreshing ? "animate-spin" : ""} /></IconButton>
    </div></header>
    <Dialog open={about} onOpenChange={setAbout}><DialogContent className="about-dialog" onCloseAutoFocus={event => { event.preventDefault(); aboutTrigger.current?.focus() }}><DialogHeader><DialogTitle>Historical research, local workspace</DialogTitle><DialogDescription>Road Accident Risk Intelligence · Ottawa V2</DialogDescription></DialogHeader><div className="about-copy"><p>This application supports historical replay for a fixed Ottawa cohort. It does not provide live safety predictions or establish causal accident risk.</p><p>The official model is a calibrated Logistic Regression. Artifact integrity, dataset readiness and successful model loading are separate checks. A model marked “Not loaded” has not been used for inference in this server session.</p><p>Data redistribution remains under review. Contemporary geometry does not establish historical road-network continuity. A fresh clone lacks excluded snapshots and detailed prediction references.</p><p>Risk Explorer supports historical inference, an interactive Ottawa map, details, observed outcomes and CSV exports. Model Lab presents verified research analytics and a read-only archive. Local training and experiment history are available in Experiments.</p></div><div className="dialog-actions"><Button variant="outline" onClick={() => { setAbout(false); onReadiness() }}>View local readiness</Button></div></DialogContent></Dialog>
  </>
}
