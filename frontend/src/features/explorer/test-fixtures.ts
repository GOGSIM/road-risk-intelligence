/** Synthetic contract fixtures for unit tests only; never imported by application code. */
import { vi } from "vitest"
import type { Schemas } from "@/api/types"
import type { ExplorerApi, Geography, K, Prediction } from "./contracts"

export const identifier = (index: number) => String(index + 1).padStart(7, "0")
export function prediction(date = "2019-01-02", k: K = 20, method: "model" | "historical" = "model"): Prediction {
  return { prediction_id: `p_${(date.replaceAll("-", "") + (method === "model" ? "a" : "b")).padEnd(32, "0")}`, period: date.startsWith("2020") ? 2020 : 2019, prediction_date: date === "2020-02-29" ? "2020-02-28" : `2019-01-${String(Number(date.slice(-2)) - 1).padStart(2, "0")}`, target_date: date, ranking_method: method, score_kind: method === "model" ? "probability" : "count", model_version: method === "model" ? "synthetic_fixture" : null, artifact_fingerprint: method === "model" ? "synthetic" : null, configuration_fingerprint: "synthetic", dataset_fingerprint: "synthetic", cohort_size: 666, top_k: k, coverage: k / 666, ranking: Array.from({ length: 666 }, (_, i) => ({ intersection_id: identifier(i), score: method === "model" ? 1 / (i + 2) : 666 - i, daily_rank: i + 1, risk_percentile: 1 - i / 665, selected_top_k: i < k, raw_logit: method === "model" ? -i : null, raw_probability: method === "model" ? 1 / (i + 2) : null, calibrated_probability: method === "model" ? 1 / (i + 2) : null, historical_count: method === "historical" ? 666 - i : null })) }
}
export function geography(): Geography {
  return { type: "FeatureCollection", crs_name: "EPSG:4326", fingerprint: "synthetic", attribution: "Synthetic unit fixture", provenance: {}, basemap: {}, features: Array.from({ length: 666 }, (_, i) => ({ type: "Feature", geometry: { type: "Point", coordinates: [-75.8 + (i % 20) / 1000, 45.3 + Math.floor(i / 20) / 1000] }, properties: { intersection_id: identifier(i), display_name: `Synthetic road ${i}`, primary_road: "Synthetic", secondary_road: String(i) } })) }
}
export function dates(): Schemas["Dates"] {
  return { date_kind: "target", prediction_offset_days: -1, periods: [2019, 2020].map(year => {
    const period = year === 2019 ? 2019 : 2020
    const values = period === 2019 ? ["2019-01-02", "2019-01-03", "2019-01-04"] : ["2020-02-29", "2020-03-01"]
    return { period, status: "READY", target_dates: values, first_target_date: values[0]!, last_target_date: values.at(-1)!, day_count: values.length, dataset_fingerprint: "synthetic" }
  }) }
}
export function explorerApi() {
  const predictions = new Map<string, Prediction>()
  const api = {
    dates: vi.fn<ExplorerApi["dates"]>().mockResolvedValue(dates()),
    intersections: vi.fn<ExplorerApi["intersections"]>().mockResolvedValue(geography()),
    predict: vi.fn<ExplorerApi["predict"]>().mockImplementation(async body => { const result = prediction(body.target_date, body.top_k, body.ranking_method); predictions.set(result.prediction_id, result); return result }),
    applied: vi.fn<ExplorerApi["applied"]>().mockImplementation(async (id, query) => { const value = predictions.get(id); if (!value) throw new Error("Synthetic identity missing"); return { ...value, top_k: query?.top_k ?? value.top_k } }),
    topK: vi.fn<ExplorerApi["topK"]>().mockImplementation(async (id, query) => { const value = predictions.get(id); if (!value) throw new Error("Synthetic identity missing"); const k = query?.top_k ?? 20; return { ...value, top_k: k, coverage: k / 666, ranking: value.ranking.map(row => ({ ...row, selected_top_k: row.daily_rank <= k })) } }),
    details: vi.fn<ExplorerApi["details"]>(), appliedHistory: vi.fn<ExplorerApi["appliedHistory"]>(), explanation: vi.fn<ExplorerApi["explanation"]>(),
    outcomes: vi.fn<ExplorerApi["outcomes"]>().mockImplementation(async (id, query) => ({ prediction_id: id, target_date: predictions.get(id)?.target_date ?? "2019-01-02", top_k: query?.top_k ?? 20, positive_ids: [], total_positives: 0, captured_positives: 0, missed_positives: 0, daily_precision: 0, daily_recall: null, unit: "intersection-days" })),
    exportCsv: vi.fn<ExplorerApi["exportCsv"]>(),
  }
  return api
}
