import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react"
import { api as defaultApi, ApiError, type FoundationApi } from "@/api/client"
import { workflowNames, type FoundationSnapshot } from "@/api/types"

type Phase = "loading" | "connected" | "offline" | "error"
export type ReadinessState = { phase: Phase; snapshot: FoundationSnapshot | null; error: ApiError | null; isRefreshing: boolean; checkedAt: number | null }
type Context = ReadinessState & { refresh: () => Promise<void>; autoCheck: boolean; setAutoCheck: (value: boolean) => void }
const ReadinessContext = createContext<Context | null>(null)

export function ReadinessProvider({ children, api = defaultApi, pollMs = 5000 }: { children: ReactNode; api?: FoundationApi; pollMs?: number }) {
  const [state, setState] = useState<ReadinessState>({ phase: "loading", snapshot: null, error: null, isRefreshing: true, checkedAt: null })
  const [autoCheck, setAutoCheck] = useState(true)
  const stateRef = useRef(state)
  stateRef.current = state
  const generation = useRef(0)
  const request = useRef<AbortController | null>(null)
  const probe = useRef<AbortController | null>(null)
  const activeRequest = useRef(false)
  const cancelPending = useCallback(() => {
    generation.current++
    activeRequest.current = false
    request.current?.abort(); probe.current?.abort(); probe.current = null
  }, [])

  const refresh = useCallback(async () => {
    const version = ++generation.current
    request.current?.abort(); probe.current?.abort(); probe.current = null
    activeRequest.current = true
    const controller = new AbortController()
    request.current = controller
    setState(previous => ({ ...previous, isRefreshing: true, error: null, phase: previous.snapshot ? previous.phase : "loading" }))
    let alive = false
    try {
      const health = await api.health(controller.signal)
      alive = true
      const [status, models] = await Promise.all([api.status(controller.signal), api.models(controller.signal)])
      if (version !== generation.current || controller.signal.aborted) return
      setState({ phase: "connected", snapshot: { health, status, models }, error: null, isRefreshing: false, checkedAt: Date.now() })
    } catch (error) {
      if (version !== generation.current || controller.signal.aborted) return
      controller.abort()
      const failure = error instanceof ApiError ? error : new ApiError("NETWORK_ERROR", "Cannot reach the local backend.", null, "Start the local backend, then use Retry.")
      setState(previous => ({ ...previous, phase: alive ? "error" : "offline", error: failure, isRefreshing: false }))
    } finally { if (version === generation.current) activeRequest.current = false }
  }, [api])

  useEffect(() => {
    void refresh()
    return cancelPending
  }, [refresh, cancelPending])

  useEffect(() => {
    if (!autoCheck) return
    const timer = setInterval(() => {
      if (stateRef.current.phase !== "connected" || activeRequest.current || probe.current) return
      const version = generation.current
      const controller = new AbortController(); probe.current = controller
      void api.health(controller.signal).catch(error => {
        if (controller.signal.aborted || version !== generation.current) return
        const failure = error instanceof ApiError ? error : new ApiError("NETWORK_ERROR", "Cannot reach the local backend.", null, "Start the local backend, then use Retry.")
        setState(previous => ({ ...previous, phase: "offline", isRefreshing: false, error: failure }))
      }).finally(() => { if (probe.current === controller) probe.current = null })
    }, pollMs)
    return () => { clearInterval(timer); probe.current?.abort(); probe.current = null }
  }, [api, autoCheck, pollMs])

  const value = useMemo(() => ({ ...state, refresh, autoCheck, setAutoCheck }), [state, refresh, autoCheck])
  return <ReadinessContext.Provider value={value}>{children}</ReadinessContext.Provider>
}

export function useReadiness(): Context {
  const context = useContext(ReadinessContext)
  if (!context) throw new Error("ReadinessProvider is required")
  return context
}

export function summarize(state: ReadinessState) {
  const current = state.phase === "connected" ? state.snapshot : null
  const ready = current?.status.readiness
  const artifactReady = ready?.model_artifact_available === true && ready.model_artifact.status === "READY"
  const inferenceReady = ready?.workflows.official_inference_2019?.status === "READY" && ready?.workflows.official_inference_2020?.status === "READY"
  const analyticsReady = ready?.workflows.model_lab_analytics?.status === "READY"
  const geometryReady = ready?.geography.status === "READY"
  const allReady = !!ready && workflowNames.every(name => ready.workflows[name]?.status === "READY") && artifactReady
  const label = state.isRefreshing ? "Checking readiness" : state.phase === "offline" ? "Backend unavailable" : state.phase === "error" ? "Readiness unavailable" : !artifactReady ? "Model unavailable" : !inferenceReady ? "Data missing" : current?.status.model_load_state === "UNAVAILABLE" ? "Model unavailable" : current?.status.model_load_state === "LOADED" ? "Model loaded" : "Ready to load"
  const tone = state.isRefreshing ? "neutral" : state.phase === "offline" || state.phase === "error" || !artifactReady || current?.status.model_load_state === "UNAVAILABLE" ? "error" : !inferenceReady ? "warning" : "success"
  return { current, ready, artifactReady, inferenceReady, analyticsReady, geometryReady, allReady, label, tone } as const
}
