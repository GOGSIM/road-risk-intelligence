import { useEffect, useRef, useState } from "react"
import { ApiError, type ApiClient } from "@/api/client"

export type LabApi = Pick<ApiClient, "evaluation" | "curves" | "comparison" | "experiments" | "features" | "coefficients" | "validation" | "probabilityMetrics" | "evaluationTopK" | "errors" | "groupContributions">
type Entry = { controller: AbortController; users: number; promise: Promise<unknown>; value?: unknown; expires: number }

/** Deduplicated session memory only. At most two large curve responses and
 * twelve lightweight resources; failures and cancelled orphan requests expire. */
export class LabCache {
  private entries = new Map<string, Entry>()
  constructor(private readonly lifetime = 60000) {}
  acquire<T>(key: string, load: (signal: AbortSignal) => Promise<T>) {
    let entry = this.entries.get(key)
    if (entry?.value !== undefined && entry.expires <= Date.now()) { this.remove(key); entry = undefined }
    if (!entry) {
      const current: Entry = { controller: new AbortController(), users: 0, expires: 0, promise: Promise.resolve() }
      entry = current; this.entries.set(key, current)
      current.promise = Promise.resolve().then(() => load(current.controller.signal)).then(value => {
        if (this.entries.get(key) === current && !current.controller.signal.aborted) { current.value = value; current.expires = Date.now() + this.lifetime; this.trim() }
        return value
      }, error => { if (this.entries.get(key) === current) this.entries.delete(key); throw error })
    }
    this.entries.delete(key); this.entries.set(key, entry); entry.users++
    const current = entry
    return { value: current.value as T | undefined, promise: current.promise as Promise<T>, release: () => {
      current.users--
      // StrictMode's immediate resubscription reuses the same actual request.
      queueMicrotask(() => { if (!current.users && current.value === undefined && this.entries.get(key) === current) this.remove(key) })
    } }
  }
  remove(key: string) { this.entries.get(key)?.controller.abort(); this.entries.delete(key) }
  clear() { for (const key of this.entries.keys()) this.remove(key) }
  private trim() {
    for (const curves of [true, false]) {
      const entries = [...this.entries].filter(([key, entry]) => key.startsWith("curves:") === curves && entry.value !== undefined)
      const limit = curves ? 2 : 12
      while (entries.length > limit) { const item = entries.shift(); if (item) this.remove(item[0]) }
    }
  }
  get size() { return this.entries.size }
}

export type Resource<T> = { value: T | null; loading: boolean; error: ApiError | null; retry: () => void }
export function useLabResource<T>(cache: LabCache, key: string | null, load: (signal: AbortSignal) => Promise<T>): Resource<T> {
  const [revision, retry] = useState(0)
  const [state, setState] = useState<{ key: string | null; value: T | null; loading: boolean; error: ApiError | null }>({ key: null, value: null, loading: false, error: null })
  const loader = useRef(load); loader.current = load
  useEffect(() => {
    if (!key) return
    let active = true
    const subscription = cache.acquire(key, loader.current)
    setState({ key, value: subscription.value ?? null, loading: subscription.value === undefined, error: null })
    void subscription.promise.then(value => { if (active) setState({ key, value, loading: false, error: null }) }, problem => {
      if (active) setState({ key, value: null, loading: false, error: problem instanceof ApiError ? problem : new ApiError("ANALYTICS_UNAVAILABLE", "The research resource could not be loaded.", null, "Check local report readiness and retry.") })
    })
    return () => { active = false; subscription.release() }
  }, [cache, key, revision])
  const matches = state.key === key && key !== null
  return { value: matches ? state.value : null, loading: !!key && (!matches || state.loading), error: matches ? state.error : null, retry: () => { if (key) cache.remove(key); retry(value => value + 1) } }
}
