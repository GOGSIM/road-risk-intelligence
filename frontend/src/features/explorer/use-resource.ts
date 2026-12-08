import { useCallback, useEffect, useRef, useState } from "react"
import { RequestGate, failure } from "./contracts"
import type { ApiError } from "@/api/client"
import type { MemoryCache } from "./memory-cache"

export function useResource<T>(key: string | null, load: (signal: AbortSignal) => Promise<T>, cache?: MemoryCache<T>) {
  const gate = useRef(new RequestGate())
  const [revision, setRevision] = useState(0)
  const [state, setState] = useState<{ key: string | null; value: T | null; error: ApiError | null; loading: boolean }>({ key: null, value: null, error: null, loading: false })
  useEffect(() => {
    const currentGate = gate.current
    const ticket = currentGate.start()
    if (key !== null) {
      const cached = cache?.get(key) ?? null
      setState(previous => ({ key, value: cached ?? (previous.key === key ? previous.value : null), error: null, loading: true }))
      void load(ticket.signal).then(value => {
        if (ticket.current()) { cache?.set(key, value); setState({ key, value, error: null, loading: false }) }
      }).catch(error => {
        if (ticket.current()) { cache?.delete(key); setState({ key, value: null, error: failure(error), loading: false }) }
      })
    }
    return () => currentGate.cancel()
  }, [key, load, revision, cache])
  const reload = useCallback(() => setRevision(value => value + 1), [])
  // Hide old-key values synchronously, before effect cleanup has a chance to run.
  const value = key === null ? null : state.key === key ? state.value : cache?.get(key) ?? null
  const refreshing = key !== null && (state.key !== key || state.loading)
  return { value, error: key !== null && state.key === key ? state.error : null, loading: refreshing && value === null, refreshing, reload }
}
