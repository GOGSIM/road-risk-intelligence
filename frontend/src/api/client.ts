import type { BackendError, Health, Models, QueryFor, Schemas, Status } from "./types"

type Fetcher = typeof fetch
type Query = Record<string, string | number | boolean | null | undefined>

export class ApiError extends Error {
  constructor(public readonly code: string, message: string, public readonly status: number | null, public readonly nextAction: string, public readonly details: Record<string, unknown> = {}) {
    super(message)
    this.name = "ApiError"
  }
}

function record(value: unknown): value is Record<string, unknown> { return typeof value === "object" && value !== null && !Array.isArray(value) }
const states = ["READY", "MISSING", "HASH_MISMATCH", "SCHEMA_MISMATCH", "PREPARATION_REQUIRED"]
function workflow(value: unknown): boolean { return record(value) && typeof value.status === "string" && states.includes(value.status) }
function snapshot(value: unknown): boolean { return workflow(value) && record(value) && value.status !== "PREPARATION_REQUIRED" && typeof value.local_path === "string" }
function backendError(value: unknown): value is BackendError {
  return record(value) && typeof value.code === "string" && typeof value.message === "string" && record(value.details) && typeof value.next_action === "string"
}
function health(value: unknown): value is Health { return record(value) && value.status === "alive" && typeof value.application_version === "string" }
function status(value: unknown): value is Status {
  if (!record(value) || typeof value.application_version !== "string" || !(value.model_version === null || typeof value.model_version === "string") || value.mode !== "historical" || !["NOT_LOADED", "LOADED", "UNAVAILABLE"].includes(String(value.model_load_state)) || !Array.isArray(value.reasons) || !value.reasons.every(backendError) || !record(value.storage) || typeof value.storage.runtime !== "string" || typeof value.storage.experiments !== "string") return false
  if (value.readiness === null) return true
  const ready = value.readiness
  return record(ready) && Array.isArray(ready.raw_datasets) && ready.raw_datasets.every(snapshot) && Array.isArray(ready.processed_datasets) && ready.processed_datasets.every(snapshot) && record(ready.workflows) && Object.values(ready.workflows).every(workflow) && workflow(ready.geography) && snapshot(ready.model_artifact) && typeof ready.model_artifact_available === "boolean" && typeof ready.publication_note === "string"
}
function models(value: unknown): value is Models {
  return record(value) && Array.isArray(value.models) && value.models.every(model => record(model) && typeof model.model_version === "string" && typeof model.estimator === "string" && [model.original_features, model.transformed_features, model.cohort_size, model.horizon_days, model.training_year, model.calibration_year].every(n => typeof n === "number" && Number.isFinite(n)) && snapshot(model.artifact))
}

export function localBaseUrl(value: string): string {
  if (!value) return ""
  const url = new URL(value)
  if (url.protocol !== "http:" || !["localhost", "127.0.0.1", "[::1]"].includes(url.hostname) || url.username || url.password || url.search || url.hash || url.pathname !== "/") throw new Error("API base URL must be an HTTP localhost origin without a path.")
  return url.origin
}

export class ApiClient {
  private readonly base: string
  constructor(base = "", private readonly fetcher: Fetcher = (...args) => fetch(...args), private readonly timeoutMs = 20000) { this.base = localBaseUrl(base) }

  private async request<T>(path: string, options: { signal?: AbortSignal; body?: Schemas["PredictionRequest"] | Schemas["OfficialRequest"] | Schemas["CustomRequest"]; method?: "POST" | "DELETE" }, consume: (response: Response) => Promise<T>): Promise<T> {
    const controller = new AbortController()
    let timedOut = false
    const abort = () => controller.abort()
    if (options.signal?.aborted) controller.abort()
    options.signal?.addEventListener("abort", abort, { once: true })
    const timer = setTimeout(() => { timedOut = true; controller.abort() }, this.timeoutMs)
    try {
      const response = await this.fetcher(this.base + path, { method: options.method ?? (options.body ? "POST" : "GET"), signal: controller.signal, credentials: "omit", cache: "no-store", ...(options.body ? { headers: { "Content-Type": "application/json" }, body: JSON.stringify(options.body) } : {}) })
      if (!response.ok) {
        const value: unknown = await response.json().catch(() => null)
        if (backendError(value)) throw new ApiError(value.code, value.message, response.status, value.next_action, value.details)
        throw new ApiError("HTTP_ERROR", `The local backend returned HTTP ${response.status}.`, response.status, "Check the backend process and retry.")
      }
      return await consume(response)
    } catch (error) {
      if (options.signal?.aborted) throw new DOMException("Request aborted", "AbortError")
      if (timedOut) throw new ApiError("TIMEOUT", "The local backend did not respond in time.", null, "Wait for local preparation to finish, then retry.")
      if (error instanceof ApiError) throw error
      throw new ApiError("NETWORK_ERROR", "Cannot reach the local backend.", null, "Start the local backend, then use Retry.")
    } finally { clearTimeout(timer); options.signal?.removeEventListener("abort", abort) }
  }

  private async json<T>(path: string, signal?: AbortSignal, guard?: (value: unknown) => value is T, body?: Schemas["PredictionRequest"] | Schemas["OfficialRequest"] | Schemas["CustomRequest"], method?: "POST" | "DELETE"): Promise<T> {
    return this.request(path, { signal, body, method }, async response => {
      let value: unknown
      try { value = await response.json() } catch { throw new ApiError("INVALID_RESPONSE", "The backend returned invalid JSON.", response.status, "Check backend compatibility and retry.") }
      if (guard && !guard(value)) throw new ApiError("CONTRACT_MISMATCH", "The backend response does not match the foundation contract.", response.status, "Check the API version and retry.")
      // Generated from Pydantic OpenAPI; foundation responses are also checked
      // at runtime. Future methods trust the verified backend response schemas.
      return value as T
    })
  }

  health = (signal?: AbortSignal) => this.json<Health>("/health", signal, health)
  status = (signal?: AbortSignal) => this.json<Status>("/api/v1/status", signal, status)
  models = (signal?: AbortSignal) => this.json<Models>("/api/v1/models", signal, models)
  dates = (signal?: AbortSignal) => this.json<Schemas["Dates"]>("/api/v1/dates", signal)
  intersections = (signal?: AbortSignal) => this.json<Schemas["Geography"]>("/api/v1/intersections", signal)
  predict = (body: Schemas["PredictionRequest"], signal?: AbortSignal) => this.json<Schemas["Prediction"]>("/api/v1/predictions", signal, undefined, body)
  applied = (id: string, query?: QueryFor<"/api/v1/predictions/{prediction_id}">, signal?: AbortSignal) => this.json<Schemas["Prediction"]>(params(`/api/v1/predictions/${encodeURIComponent(id)}`, query), signal)
  topK = (id: string, query?: QueryFor<"/api/v1/predictions/{prediction_id}/top-k">, signal?: AbortSignal) => this.json<Schemas["Prediction"]>(params(`/api/v1/predictions/${encodeURIComponent(id)}/top-k`, query), signal)
  details = (id: string, intersection: string, query?: QueryFor<"/api/v1/predictions/{prediction_id}/intersections/{intersection_id}">, signal?: AbortSignal) => this.json<Schemas["Details"]>(params(`${intersectionPath(id, intersection)}`, query), signal)
  explanation = (id: string, intersection: string, signal?: AbortSignal) => this.json<Schemas["Explanation"]>(`${intersectionPath(id, intersection)}/explanation`, signal)
  outcomes = (id: string, query?: QueryFor<"/api/v1/predictions/{prediction_id}/outcomes">, signal?: AbortSignal) => this.json<Schemas["Outcomes"]>(params(`/api/v1/predictions/${encodeURIComponent(id)}/outcomes`, query), signal)
  history = (intersection: string, query: QueryFor<"/api/v1/intersections/{intersection_id}/history">, signal?: AbortSignal) => this.json<Schemas["History"]>(params(`/api/v1/intersections/${encodeURIComponent(intersection)}/history`, query), signal)
  appliedHistory = (id: string, intersection: string, query?: QueryFor<"/api/v1/predictions/{prediction_id}/intersections/{intersection_id}/history">, signal?: AbortSignal) => this.json<Schemas["History"]>(params(`${intersectionPath(id, intersection)}/history`, query), signal)
  evaluation = (query?: QueryFor<"/api/v1/evaluation">, signal?: AbortSignal) => this.json<Schemas["Evaluation"]>(params("/api/v1/evaluation", query), signal)
  curves = (query?: QueryFor<"/api/v1/evaluation/curves">, signal?: AbortSignal) => this.json<Schemas["Curves"]>(params("/api/v1/evaluation/curves", query), signal)
  evaluationTopK = (query?: QueryFor<"/api/v1/evaluation/top-k">, signal?: AbortSignal) => this.json<Schemas["TopKEvaluation"]>(params("/api/v1/evaluation/top-k", query), signal)
  errors = (query?: QueryFor<"/api/v1/evaluation/errors">, signal?: AbortSignal) => this.json<Schemas["ErrorAnalysis"]>(params("/api/v1/evaluation/errors", query), signal)
  comparison = (signal?: AbortSignal) => this.json<Schemas["ReportBundle"]>("/api/v1/evaluation/comparison", signal)
  experiments = (signal?: AbortSignal) => this.json<Schemas["ReportBundle"]>("/api/v1/evaluation/experiments", signal)
  validation = (signal?: AbortSignal) => this.json<Schemas["ReportBundle"]>("/api/v1/evaluation/validation", signal)
  groupContributions = (signal?: AbortSignal) => this.json<Schemas["ReportBundle"]>("/api/v1/evaluation/group-contributions", signal)
  probabilityMetrics = (signal?: AbortSignal) => this.json<Schemas["ReportBundle"]>("/api/v1/evaluation/probability-metrics", signal)
  features = (signal?: AbortSignal) => this.json<Schemas["Features"]>("/api/v1/features", signal)
  coefficients = (id: string, signal?: AbortSignal) => this.json<Schemas["Coefficients"]>(`/api/v1/models/${encodeURIComponent(id)}/coefficients`, signal)
  trainingOptions = (signal?: AbortSignal) => this.json<Schemas["TrainingOptions"]>("/api/v1/training/options", signal)
  localExperiments = (signal?: AbortSignal) => this.json<Schemas["Experiments"]>("/api/v1/experiments", signal)
  startExperiment = (body: Schemas["OfficialRequest"] | Schemas["CustomRequest"], signal?: AbortSignal) => this.json<Schemas["Experiment"]>("/api/v1/experiments", signal, undefined, body)
  localExperiment = (id: string, signal?: AbortSignal) => this.json<Schemas["Experiment"]>(`/api/v1/experiments/${encodeURIComponent(id)}`, signal)
  cancelExperiment = (id: string, signal?: AbortSignal) => this.json<Schemas["Experiment"]>(`/api/v1/experiments/${encodeURIComponent(id)}/cancel`, signal, undefined, undefined, "POST")
  saveExperiment = (id: string, signal?: AbortSignal) => this.json<Schemas["Experiment"]>(`/api/v1/experiments/${encodeURIComponent(id)}/save`, signal, undefined, undefined, "POST")
  deleteExperiment = (id: string, signal?: AbortSignal) => this.json<Schemas["DeletedExperiment"]>(`/api/v1/experiments/${encodeURIComponent(id)}?confirm=true`, signal, undefined, undefined, "DELETE")
  exportExperiment = (id: string, format: "json" | "csv", scope: "configuration" | "result", signal?: AbortSignal) => this.request(`/api/v1/experiments/${encodeURIComponent(id)}/export?format=${format}&scope=${scope}`, { signal }, async response => {
    const type = format === "json" ? "application/json" : "text/csv"
    if (!response.headers.get("Content-Type")?.startsWith(type)) throw new ApiError("INVALID_RESPONSE", "Unexpected experiment export format.", response.status, "Check backend compatibility and retry.")
    const match = /filename="([A-Za-z0-9._-]+)"/.exec(response.headers.get("Content-Disposition") ?? "")
    return { blob: await response.blob(), filename: match?.[1] ?? `local-experiment.${format}` }
  })
  async exportCsv(query: QueryFor<"/api/v1/exports">, signal?: AbortSignal) {
    return this.request(params("/api/v1/exports", query), { signal }, async response => {
      if (!response.headers.get("Content-Type")?.startsWith("text/csv")) throw new ApiError("INVALID_RESPONSE", "Expected a CSV response.", response.status, "Check backend compatibility.")
      const match = /filename="([A-Za-z0-9._-]+)"/.exec(response.headers.get("Content-Disposition") ?? "")
      return { blob: await response.blob(), filename: match?.[1] ?? "ottawa-export.csv" }
    })
  }
}

function intersectionPath(id: string, intersection: string) { return `/api/v1/predictions/${encodeURIComponent(id)}/intersections/${encodeURIComponent(intersection)}` }
function params(path: string, query?: Query): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(query ?? {})) if (value !== undefined && value !== null) search.set(key, String(value))
  return path + (search.size ? `?${search}` : "")
}

export type FoundationApi = Pick<ApiClient, "health" | "status" | "models">
export const api = new ApiClient(import.meta.env.VITE_API_BASE_URL ?? "")
