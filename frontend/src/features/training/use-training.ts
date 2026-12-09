import { useEffect, useRef, useState } from "react"
import { api as defaultApi, ApiError, type ApiClient } from "@/api/client"
import type { Schemas } from "@/api/types"
import type { Job, Options } from "./form"
export type TrainingApi = Pick<ApiClient, "trainingOptions" | "localExperiments" | "startExperiment" | "cancelExperiment" | "saveExperiment" | "deleteExperiment" | "exportExperiment">

export function useTraining(active: boolean, api: TrainingApi = defaultApi) {
  const [options, setOptions] = useState<Options | null>(null)
  const [history, setHistory] = useState<Schemas["Experiments"] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [optionsError, setOptionsError] = useState<string | null>(null)
  const [historyError, setHistoryError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [revision, setRevision] = useState(0)
  const generation = useRef(0)
  const operations = useRef<AbortController | null>(null)
  const mounted = useRef(true)
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; operations.current?.abort() } }, [])
  useEffect(() => {
    const current = ++generation.current
    if (!active) return
    const controller = new AbortController(); let timer: ReturnType<typeof setTimeout> | undefined
    void api.trainingOptions(controller.signal).then(value => { if (generation.current === current) { setOptions(value); setOptionsError(null) } }, problem => { if (generation.current === current && !controller.signal.aborted) setOptionsError(problem instanceof Error ? problem.message : "Training options unavailable.") })
    const poll = async () => {
      try {
        const value = await api.localExperiments(controller.signal)
        if (generation.current !== current) return
        setHistory(value); setHistoryError(null)
        timer = setTimeout(() => { void poll() }, value.active_id ? 1000 : 5000)
      } catch (problem) {
        if (generation.current !== current || controller.signal.aborted) return
        setHistoryError(problem instanceof ApiError ? `${problem.message} ${problem.nextAction}` : "Local history unavailable.")
        timer = setTimeout(() => { void poll() }, 5000)
      }
    }
    void poll()
    return () => { generation.current = current + 1; controller.abort(); clearTimeout(timer) }
  }, [active, api, revision])
  async function action(run: (signal: AbortSignal) => Promise<unknown>) {
    operations.current?.abort(); const controller = new AbortController(); operations.current = controller
    setBusy(true); setError(null)
    try { await run(controller.signal); if (mounted.current && operations.current === controller) setRevision(value => value + 1) }
    catch (problem) { if (mounted.current && operations.current === controller && !controller.signal.aborted) setError(problem instanceof ApiError ? `${problem.message} ${problem.nextAction}` : problem instanceof Error ? problem.message : "Training action failed.") }
    finally { if (mounted.current && operations.current === controller) setBusy(false) }
  }
  const start = (request: Schemas["OfficialRequest"] | Schemas["CustomRequest"]) => action(signal => api.startExperiment(request, signal))
  const cancel = (job: Job) => action(signal => api.cancelExperiment(job.id, signal))
  const save = (job: Job) => action(signal => api.saveExperiment(job.id, signal))
  const remove = (job: Job) => action(signal => api.deleteExperiment(job.id, signal))
  const download = (job: Job, format: "json" | "csv", scope: "configuration" | "result") => action(async signal => {
    const file = await api.exportExperiment(job.id, format, scope, signal)
    if (!mounted.current || signal.aborted) return
    const url = URL.createObjectURL(file.blob)
    try { const link = document.createElement("a"); link.href = url; link.download = file.filename; document.body.append(link); link.click(); link.remove() }
    finally { URL.revokeObjectURL(url) }
  })
  return { options, history, error: error ?? optionsError ?? historyError, busy, start, cancel, save, remove, download, retry: () => { setError(null); setRevision(value => value + 1) } }
}
