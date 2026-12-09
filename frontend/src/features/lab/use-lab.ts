import { useEffect, useRef, useState } from "react"
import { api as defaultApi } from "@/api/client"
import { useReadiness } from "@/hooks/readiness"
import type { LabSection } from "@/hooks/navigation"
import { checkedCurves, type Dimension, type Kind, type Period } from "./data"
import { LabCache, useLabResource, type LabApi } from "./resources"

export function useLab(section: LabSection, active: boolean, api: LabApi = defaultApi) {
  const readiness = useReadiness()
  const [period, setPeriod] = useState<Period>(2019)
  const [kind, setKind] = useState<Kind>("calibrated")
  const [k, setK] = useState(20)
  const [dimension, setDimension] = useState<Dimension>("month")
  const [cache] = useState(() => new LabCache())
  const epoch = `${readiness.phase}:${readiness.checkedAt}:${readiness.snapshot?.status.model_version}`
  const previous = useRef(epoch)
  useEffect(() => { if (previous.current !== epoch) { cache.clear(); previous.current = epoch } }, [cache, epoch])
  const enabled = active && readiness.phase === "connected"
  const key = (name: string, needed = true) => enabled && needed ? `${name}:${epoch}` : null
  const overview = section === "overview", features = section === "features", calibration = section === "calibration", validation = section === "validation"
  const curveKind = calibration ? kind : "calibrated"
  const model = readiness.snapshot?.models.models[0]
  // Every resource owns its state. In particular, no curve promise gates KPI.
  const evaluation = useLabResource(cache, key("evaluation"), signal => api.evaluation(undefined, signal))
  // Give the lightweight scorecard first access to the existing backend's
  // resource lock. Curves may proceed after either KPI success or KPI failure;
  // the dependency never runs in the opposite direction.
  const curves = useLabResource(cache, key(`curves:${period}:${curveKind}`, (overview || calibration || validation) && !evaluation.loading), async signal => checkedCurves(await api.curves({ period, probability_kind: curveKind }, signal), period, curveKind))
  const coefficients = useLabResource(cache, key(`coefficients:${model?.model_version}`, !!model && (overview || features)), signal => api.coefficients(model!.model_version, signal))
  const comparison = useLabResource(cache, key("comparison", overview && period === 2018), signal => api.comparison(signal))
  const probability = useLabResource(cache, key("probability", calibration || overview && period !== 2018), signal => api.probabilityMetrics(signal))
  const experiments = useLabResource(cache, key("experiments", overview || section === "experiments"), signal => api.experiments(signal))
  const registry = useLabResource(cache, key("features", features), signal => api.features(signal))
  const groups = useLabResource(cache, key("groups", features), signal => api.groupContributions(signal))
  const protocol = useLabResource(cache, key("validation", validation || calibration), signal => api.validation(signal))
  const topK = useLabResource(cache, key(`top-k:${period}`, validation), signal => api.evaluationTopK({ period }, signal))
  const errors = useLabResource(cache, key(`errors:${period}:${dimension}`, validation), signal => api.errors({ period, dimension }, signal))
  return { readiness, period, setPeriod, kind, setKind, curveKind, k, setK, dimension, setDimension, model, evaluation, curves, coefficients, comparison, probability, experiments, registry, groups, protocol, topK, errors }
}
export type Lab = ReturnType<typeof useLab>
