import { Blocks, ChartNoAxesColumn, FlaskConical, Layers3, ListChecks, ShieldCheck, SlidersHorizontal } from "lucide-react"
import { Button } from "@/components/ui/button"
import type { LabSection } from "@/hooks/navigation"
import { ConnectionNotice, WorkflowTable } from "@/components/readiness-panel"
import { Panel, StatusIndicator } from "@/components/shared"
import { summarize } from "@/hooks/readiness"
import { Overview } from "@/features/lab/overview"
import { Experiments } from "@/features/training/experiments"
import { Features } from "@/features/lab/features"
import { Calibration } from "@/features/lab/calibration"
import { Validation } from "@/features/lab/validation"
import { Choose } from "@/features/lab/shared"
import { periods, type Period } from "@/features/lab/data"
import { useLab } from "@/features/lab/use-lab"
import type { LabApi } from "@/features/lab/resources"

const sections = [
  { id: "overview", label: "Overview", icon: Blocks }, { id: "experiments", label: "Experiments", icon: FlaskConical },
  { id: "features", label: "Features", icon: SlidersHorizontal }, { id: "calibration", label: "Calibration", icon: ChartNoAxesColumn }, { id: "validation", label: "Validation", icon: ListChecks },
] as const

export function ModelLab({ section, onReadiness, active = true, api }: { section: LabSection; onReadiness: () => void; active?: boolean; api?: LabApi }) {
  const lab = useLab(section, active, api)
  const model = lab.model
  return <div className="lab-page analytics-page" data-lab-period={lab.period} data-lab-kind={lab.curveKind}>
    <aside className="lab-sidebar"><nav aria-label="Model Lab sections">{sections.map(item => <a key={item.id} href={`#model-lab/${item.id}`} aria-current={section === item.id ? "page" : undefined}><item.icon aria-hidden size={17} />{item.label}</a>)}</nav><div className="lab-sidebar-note"><Layers3 size={21} aria-hidden /><strong>Ottawa V2</strong><span>Research analytics · Local experiments</span><span>Frozen model · Historical mode</span></div></aside>
    <section className="lab-content" aria-label="Model Lab workspace"><div className="lab-title"><div><span className="eyebrow">Model Lab</span><h1>{section === "overview" ? "Model overview" : section === "experiments" ? "Experiments" : sections.find(item => item.id === section)!.label}</h1><p className="intro-description">Explore verified research results, protocols and limitations.</p></div><div className="lab-toolbar"><Choose label="Model Lab evaluation period" value={String(lab.period)} options={periods} onChange={value => { if (["2018", "2019", "2020"].includes(value)) lab.setPeriod(Number(value) as Period) }} /><Button variant="outline" size="sm" onClick={onReadiness}><ShieldCheck size={15} aria-hidden />Local readiness</Button></div></div>
      {active && <ConnectionNotice />}
      <div className="lab-model-header"><div className="model-mark"><Layers3 aria-hidden size={24} /></div><div><h2>{model ? "Ottawa V2 (LR)" : "Official model metadata unavailable"}</h2><p>Calibrated Logistic Regression · {model?.model_version ?? "N/A"}</p></div><StatusIndicator label="Frozen Model" /><StatusIndicator label={model?.artifact.status === "READY" ? "Artifact Verified" : "Artifact not verified"} tone={model?.artifact.status === "READY" ? "success" : "warning"} /><span className="lab-model-facts">{model?.original_features ?? "N/A"} original / {model?.transformed_features ?? "N/A"} transformed features · Training {model?.training_year ?? "N/A"} · Calibration {model?.calibration_year ?? "N/A"}</span></div>
      <p className="lab-note">Artifact identity and model loading are separate. NOT_LOADED is expected until a workflow needs the artifact; verified aggregate reports remain available independently.</p>
      {section === "overview" && <Overview lab={lab} />}{section === "experiments" && <Experiments active={active} lab={lab} />}{section === "features" && <Features lab={lab} />}{section === "calibration" && <Calibration lab={lab} />}{section === "validation" && <Validation lab={lab} />}
      {active && !summarize(lab.readiness).allReady && <Panel title="Local workflow prerequisites"><WorkflowTable /></Panel>}
      <p className="research-footnote">Historical replay only · Fixed cohort · Traffic 2015–2016 · Single weather station · No causal inference</p>
    </section>
  </div>
}
