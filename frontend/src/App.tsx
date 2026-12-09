import { useState } from "react"
import { TooltipProvider } from "@/components/ui/tooltip"
import { AppHeader } from "@/components/app-header"
import { ReadinessPanel } from "@/components/readiness-panel"
import { RiskExplorer } from "@/pages/risk-explorer"
import { ModelLab } from "@/pages/model-lab"
import { useNavigation } from "@/hooks/navigation"

export default function App() {
  const { route, lastLab } = useNavigation()
  const [readinessOpen, setReadinessOpen] = useState(false)
  return <TooltipProvider delayDuration={250}><div className="application-shell"><a className="skip-link" href="#main-content" onClick={event => { event.preventDefault(); document.getElementById("main-content")?.focus() }}>Skip to workspace</a><AppHeader route={route} lastLab={lastLab} onReadiness={() => setReadinessOpen(true)} /><main id="main-content" tabIndex={-1}><div className="explorer-page-slot" hidden={route.page !== "risk"}><RiskExplorer active={route.page === "risk"} onReadiness={() => setReadinessOpen(true)} /></div><div className="lab-page-slot" hidden={route.page !== "lab"}><ModelLab active={route.page === "lab"} section={route.page === "lab" ? route.section : lastLab} onReadiness={() => setReadinessOpen(true)} /></div></main><ReadinessPanel open={readinessOpen} onOpenChange={setReadinessOpen} /></div></TooltipProvider>
}
