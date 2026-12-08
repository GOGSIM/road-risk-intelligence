import { ApiError, type ApiClient } from "@/api/client"
import type { Schemas } from "@/api/types"
import { validIsoDate } from "@/lib/format"

export type Prediction = Schemas["Prediction"]
export type Geography = Schemas["Geography"]
export type RankingRow = Schemas["RankingRow"]
// K-dependent selection always comes from the current applied ranking. Cached
// raw features contain no competing copy of the ranking/selection state.
export type RawDetails = Omit<Schemas["Details"], "ranking">
export type Settings = Pick<Schemas["PredictionRequest"], "period" | "target_date"> & { ranking_method: "model" | "historical" }
export type K = Prediction["top_k"]
export type WindowDays = Schemas["History"]["requested_days"]
export const kOptions: readonly K[] = [5, 10, 20, 50, 100]
export type ExplorerApi = Pick<ApiClient, "dates" | "intersections" | "predict" | "applied" | "topK" | "details" | "appliedHistory" | "explanation" | "outcomes" | "exportCsv">

export function failure(error: unknown): ApiError {
  return error instanceof ApiError ? error : new ApiError("INVALID_RESPONSE", "The local response could not be used.", null, "Refresh local readiness and retry.")
}
export function staleIdentity(error: ApiError | null) { return error?.status === 404 || error?.status === 409 }
function invalid(message: string): never { throw new ApiError("CONTRACT_MISMATCH", message, 409, "Refresh the backend and reapply the historical prediction.") }

export function validateGeography(geo: Geography): Geography {
  if (geo.type !== "FeatureCollection" || geo.crs_name !== "EPSG:4326" || geo.features.length !== 666) invalid("Geography must contain the verified 666 WGS84 points.")
  const ids = new Set<string>()
  for (const feature of geo.features) {
    const [lon, lat] = feature.geometry.coordinates
    const id = feature.properties.intersection_id
    if (feature.geometry.type !== "Point" || !Number.isFinite(lon) || !Number.isFinite(lat) || lon < -180 || lon > 180 || lat < -90 || lat > 90 || !/^[0-9]{7}$/.test(id) || ids.has(id)) invalid("Invalid geographic identity or point coordinates.")
    ids.add(id)
  }
  return geo
}

export function validatePrediction(value: Prediction, geo?: Geography | null): Prediction {
  if (value.cohort_size !== 666 || value.ranking.length !== 666 || !kOptions.includes(value.top_k)) invalid("The applied prediction must contain the full 666-intersection ranking.")
  const ids = new Set<string>(); const cohort = geo ? new Set(geo.features.map(f => f.properties.intersection_id)) : null
  let selected = 0
  value.ranking.forEach((row, position) => {
    if (!/^[0-9]{7}$/.test(row.intersection_id) || ids.has(row.intersection_id) || row.daily_rank !== position + 1 || !Number.isFinite(row.score) || !Number.isFinite(row.risk_percentile) || row.risk_percentile < 0 || row.risk_percentile > 1 || row.selected_top_k !== (row.daily_rank <= value.top_k) || (cohort && !cohort.has(row.intersection_id))) invalid("The ranking identity, cohort or row contract is inconsistent.")
    ids.add(row.intersection_id); if (row.selected_top_k) selected++
  })
  if (selected !== value.top_k) invalid("The API selection does not contain exactly K intersections.")
  return value
}

export function validateKView(previous: Prediction, next: Prediction) {
  validatePrediction(next)
  const identity = ["prediction_id", "target_date", "prediction_date", "period", "ranking_method", "dataset_fingerprint", "configuration_fingerprint", "artifact_fingerprint"] as const
  if (identity.some(key => previous[key] !== next[key])) invalid("TOP-K returned a different applied identity.")
  if (previous.ranking.some((row, i) => {
    const other = next.ranking[i]
    return !other || (["intersection_id", "score", "daily_rank", "risk_percentile", "raw_logit", "raw_probability", "calibrated_probability", "historical_count"] as const).some(key => row[key] !== other[key])
  })) invalid("TOP-K changed existing scores or ranks.")
  return next
}

export function issuedDate(target: string) {
  if (!validIsoDate(target)) return null
  const date = new Date(`${target}T00:00:00Z`)
  if (!Number.isFinite(date.valueOf())) return null
  date.setUTCDate(date.getUTCDate() - 1)
  return date.toISOString().slice(0, 10)
}

/** A transport may ignore abort. The generation is the authority for writes. */
export class RequestGate {
  private generation = 0
  private controller: AbortController | null = null
  start() {
    this.cancel()
    const generation = this.generation
    const controller = new AbortController(); this.controller = controller
    return { signal: controller.signal, current: () => this.generation === generation && !controller.signal.aborted }
  }
  cancel() { this.generation++; this.controller?.abort(); this.controller = null }
}
