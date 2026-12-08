import { Blocks, ChartNoAxesColumn, FlaskConical, Gauge, Layers3, ListChecks, ShieldCheck, SlidersHorizontal } from "lucide-react"
import { Button } from "@/components/ui/button"
import type { LabSection } from "@/hooks/navigation"
import { useReadiness, summarize } from "@/hooks/readiness"
import { ConnectionNotice, WorkflowTable } from "@/components/readiness-panel"
import { EmptyState, Panel, StateLabel } from "@/components/shared"

const sections = [
  { id: "overview", label: "Overview", icon: Blocks }, { id: "experiments", label: "Experiments", icon: FlaskConical },
  { id: "features", label: "Features", icon: SlidersHorizontal }, { id: "calibration", label: "Calibration", icon: ChartNoAxesColumn }, { id: "validation", label: "Validation", icon: ListChecks },
] as const
const planned = {
  experiments: { title: "Experiments", heading: "Training workspace is planned", description: "Reproduction and custom experiment forms are not available in this release. Input readiness does not mean a training service is implemented.", icon: FlaskConical },
  features: { title: "Features", heading: "Feature explorer is planned", description: "The feature registry and coefficient views will be added to Model Lab. No feature or coefficient data has been requested by this page.", icon: SlidersHorizontal },
  calibration: { title: "Calibration", heading: "Calibration diagnostics are planned", description: "Raw and calibrated probability diagnostics will retain their research definitions. This page does not load or simulate analytical curves.", icon: ChartNoAxesColumn },
  validation: { title: "Validation", heading: "Validation workspace is planned", description: "Historical evaluation periods, temporal folds and fixed TOP-K diagnostics will be integrated in a later release. No holdout metrics are shown here.", icon: ListChecks },
}

export function ModelLab({ section, onReadiness }: { section: LabSection; onReadiness: () => void }) {
  const state = useReadiness(); const summary = summarize(state); const model = summary.current?.models.models[0]
  const future = section === "overview" ? null : planned[section]
  return <div className="lab-page"><aside className="lab-sidebar"><nav aria-label="Model Lab sections">{sections.map(item => <a key={item.id} href={`#model-lab/${item.id}`} aria-current={section === item.id ? "page" : undefined}><item.icon aria-hidden size={17} />{item.label}</a>)}</nav><div className="lab-sidebar-note"><Layers3 size={21} aria-hidden /><strong>Ottawa V2</strong><span>Local research workspace</span></div></aside>
  <section className="lab-content" aria-label="Model Lab workspace"><div className="lab-title"><div><span className="eyebrow">Model Lab</span><h1>{future?.title ?? "Model overview"}</h1><p className="intro-description">{future ? "A foundation for verified research tools." : "Inspect model metadata and independent local prerequisites."}</p></div><Button variant="outline" size="sm" onClick={onReadiness}><ShieldCheck size={15} aria-hidden />Local readiness</Button></div><ConnectionNotice />
    {section === "overview" ? <><div className="model-summary"><div className="model-mark"><Layers3 aria-hidden size={27} /></div><div className="model-summary-title"><h2>{model ? "Ottawa V2 · Logistic Regression" : "Official model metadata"}</h2><p>{model?.model_version ?? "Connect to the backend to verify metadata."}</p></div><div className="model-metadata"><div><span>Original features</span><strong>{model?.original_features ?? "N/A"}</strong></div><div><span>Transformed</span><strong>{model?.transformed_features ?? "N/A"}</strong></div><div><span>Training / calibration</span><strong>{model ? `${model.training_year} / ${model.calibration_year}` : "N/A"}</strong></div><div><span>Artifact integrity</span><StateLabel value={model?.artifact.status} /></div></div></div>
      <Panel title="Local workflow prerequisites"><div className="panel-description">These are resource checks, not model performance metrics. Model loading is independent of artifact integrity.</div><WorkflowTable /></Panel><div className="analytics-planned"><Gauge size={23} strokeWidth={1.5} aria-hidden /><div><h2>Research analytics are planned</h2><p>Charts, evaluation metrics and experiment history are not loaded in this foundation release.</p></div><span className="planned-label">Not available yet</span></div>
    </> : future && <Panel className="planned-lab-panel"><EmptyState icon={<future.icon size={34} strokeWidth={1.3} />} title={future.heading}>{future.description}</EmptyState><Button variant="outline" size="sm" onClick={onReadiness}>View input readiness</Button></Panel>}
    <p className="research-footnote">Historical replay only · Fixed cohort · Single weather station · No causal inference</p>
  </section></div>
}
