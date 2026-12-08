import { useCallback, useEffect, useRef, useState } from "react"
import { api as defaultApi, type ApiError } from "@/api/client"
import { useReadiness, summarize } from "@/hooks/readiness"
import type { Schemas } from "@/api/types"
import { RequestGate, failure, staleIdentity, validateGeography, validateKView, validatePrediction, type ExplorerApi, type Geography, type K, type Prediction, type RawDetails, type Settings } from "./contracts"
import { useResource } from "./use-resource"
import { MemoryCache } from "./memory-cache"

export function useExplorer(active: boolean, api: ExplorerApi = defaultApi) {
  const readiness = useReadiness(); const summary = summarize(readiness)
  const refreshReadiness = readiness.refresh
  const [caches] = useState(() => ({ details: new MemoryCache<RawDetails>(), history: new MemoryCache<Schemas["History"]>(), explanation: new MemoryCache<Schemas["Explanation"]>() }))
  useEffect(() => { Object.values(caches).forEach(cache => cache.clear()) }, [caches, readiness.checkedAt, readiness.phase])
  const [resourceKey, setResourceKey] = useState<string | null>(null)
  const [dates, setDates] = useState<Schemas["Dates"] | null>(null)
  const [geography, setGeography] = useState<Geography | null>(null)
  const [requested, setRequested] = useState<Settings>({ period: 2019, target_date: "", ranking_method: "model" })
  const [k, setK] = useState<K>(20)
  const [applied, setApplied] = useState<Prediction | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  const [outcomesOn, setOutcomesOn] = useState(false)
  const [busy, setBusy] = useState<"prediction" | "top-k" | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const [stale, setStale] = useState(false)
  const gate = useRef(new RequestGate())
  const busyRef = useRef(busy); busyRef.current = busy
  const appliedRef = useRef(applied); appliedRef.current = applied
  const geoRef = useRef(geography); geoRef.current = geography

  useEffect(() => {
    if (active && readiness.phase === "connected" && readiness.checkedAt) setResourceKey(String(readiness.checkedAt))
  }, [active, readiness.phase, readiness.checkedAt])
  const loadDates = useCallback((signal: AbortSignal) => api.dates(signal), [api])
  const loadGeo = useCallback(async (signal: AbortSignal) => validateGeography(await api.intersections(signal)), [api])
  const datesResource = useResource(resourceKey, loadDates)
  const geoResource = useResource(resourceKey, loadGeo)
  useEffect(() => {
    if (!datesResource.value) return
    const value = datesResource.value; setDates(value)
    setRequested(previous => {
      if (previous.target_date) return previous
      const period = value.periods.find(p => p.period === 2019 && p.status === "READY") ?? value.periods.find(p => p.status === "READY")
      if (!period) return previous
      const date = period.target_dates.includes("2019-01-02") ? "2019-01-02" : period.target_dates[0]
      return date ? { ...previous, period: period.period, target_date: date } : previous
    })
  }, [datesResource.value])
  useEffect(() => { if (geoResource.value) setGeography(geoResource.value); else if (geoResource.error) setGeography(null) }, [geoResource.value, geoResource.error])
  useEffect(() => { if (datesResource.error) setDates(null) }, [datesResource.error])
  const cancel = useCallback(() => gate.current.cancel(), [])
  useEffect(() => cancel, [cancel])

  const markError = useCallback((problem: ApiError) => { setError(problem); if (staleIdentity(problem)) { setStale(true); Object.values(caches).forEach(cache => cache.clear()) } }, [caches])
  const changeSettings = useCallback((next: Partial<Settings>) => {
    if (busyRef.current === "prediction") { gate.current.cancel(); setBusy(null) }
    setRequested(previous => ({ ...previous, ...next }))
  }, [])
  const run = useCallback(async () => {
    const ticket = gate.current.start(); setBusy("prediction"); setError(null)
    const settings = { ...requested, top_k: k }
    try {
      const result = validatePrediction(await api.predict(settings, ticket.signal), geoRef.current)
      if (!ticket.current()) return
      if (result.period !== settings.period || result.target_date !== settings.target_date || result.ranking_method !== settings.ranking_method || result.top_k !== settings.top_k) throw failure(null)
      setApplied(result); setStale(false)
      void refreshReadiness()
    } catch (problem) { if (ticket.current()) markError(failure(problem)) }
    finally { if (ticket.current()) setBusy(null) }
  }, [api, requested, k, refreshReadiness, markError])
  const changeK = useCallback(async (next: K) => {
    setK(next)
    const previous = appliedRef.current
    if (!previous) return
    const ticket = gate.current.start(); setBusy("top-k"); setError(null)
    try {
      const result = validateKView(previous, await api.topK(previous.prediction_id, { top_k: next }, ticket.signal))
      if (ticket.current()) { setApplied(result); setStale(false) }
    } catch (problem) { if (ticket.current()) { setK(previous.top_k); markError(failure(problem)) } }
    finally { if (ticket.current()) setBusy(null) }
  }, [api, markError])

  // Manual readiness refresh/recovery revalidates the session-scoped identity.
  const appliedId = applied?.prediction_id; const appliedK = applied?.top_k
  const validateApplied = useCallback(async (signal: AbortSignal) => appliedId ? api.applied(appliedId, { top_k: appliedRef.current?.top_k }, signal) : null, [api, appliedId])
  const validation = useResource(appliedId && readiness.phase === "connected" ? `${readiness.checkedAt}:${appliedId}` : null, validateApplied)
  useEffect(() => { if (validation.error) markError(validation.error) }, [validation.error, markError])
  const loadOutcomes = useCallback((signal: AbortSignal) => api.outcomes(appliedId ?? "", { top_k: appliedK }, signal), [api, appliedId, appliedK])
  const outcomes = useResource(outcomesOn && applied && !stale ? `${applied.prediction_id}:${applied.top_k}` : null, loadOutcomes)
  useEffect(() => { if (outcomes.error && staleIdentity(outcomes.error)) markError(outcomes.error) }, [outcomes.error, markError])
  const periodDates = dates?.periods.find(p => p.period === requested.period)
  const validDate = periodDates?.status === "READY" && periodDates.target_dates.includes(requested.target_date)
  const canRun = readiness.phase === "connected" && validDate && (requested.ranking_method === "historical" || summary.artifactReady) && busy !== "top-k"
  const pending = !!applied && (applied.target_date !== requested.target_date || applied.period !== requested.period || applied.ranking_method !== requested.ranking_method)
  return { api, caches, requested, changeSettings, k, changeK, applied, selected, setSelected, outcomesOn, setOutcomesOn, outcomes, busy, error, stale, markError, run, pending, canRun, dates, periodDates, datesResource, geoResource, geography, readiness, summary }
}

export type Explorer = ReturnType<typeof useExplorer>
