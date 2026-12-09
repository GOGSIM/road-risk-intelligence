import type { Schemas } from "@/api/types"
import { ApiError } from "@/api/client"

export type Period = 2018 | 2019 | 2020
export type Kind = "raw" | "calibrated"
export type Row = Schemas["ReportTable"]["rows"][number]
export const periods = [{ value: "2018", label: "2018 — Development / Calibration" }, { value: "2019", label: "2019 — Independent Test" }, { value: "2020", label: "2020 — Stress Test" }] as const
export const periodLabel = (period: Period) => periods.find(value => value.value === String(period))!.label
export const number = (row: Row | null | undefined, name: string): number | null => typeof row?.[name] === "number" && Number.isFinite(row[name]) ? row[name] : null
export const text = (row: Row | null | undefined, name: string): string => row?.[name] === null || row?.[name] === undefined || row?.[name] === "" ? "N/A" : String(row[name])
export const table = (bundle: Schemas["ReportBundle"] | null, name: string) => bundle?.tables.find(value => value.source.endsWith("/" + name)) ?? null
export const metric = (value: number | null | undefined, digits = 4) => typeof value === "number" && Number.isFinite(value) ? value.toFixed(digits) : "N/A"
export const percent = (value: number | null | undefined) => typeof value === "number" && Number.isFinite(value) ? `${(value * 100).toFixed(2)}%` : "N/A"
export const integer = (value: number | null | undefined) => typeof value === "number" && Number.isFinite(value) ? value.toLocaleString("en-US") : "N/A"
export const groupName = (value: string) => ({ collision_history: "Collision History", calendar: "Calendar", traffic: "Traffic", weather: "Weather" }[value] ?? value)
export function probabilityRow(bundle: Schemas["ReportBundle"] | null, period: Period, kind: Kind) {
  return table(bundle, { 2018: "calibration_metrics_2018.csv", 2019: "final_test_metrics_2019.csv", 2020: "stress_test_metrics_2020.csv" }[period])?.rows.find(row => row.model === `LogisticRegression_${kind === "raw" ? "Raw" : "Calibrated"}`) ?? null
}
export function checkedCurves(value: Schemas["Curves"], period: Period, kind: Kind) {
  if (value.period !== period || value.probability_kind !== kind || value.binning_column !== (period === 2018 ? "raw_logit" : "calibrated_probability")) throw new ApiError("CONTRACT_MISMATCH", "Curve identity does not match the selected research view.", 409, "Retry the selected period and probability kind.")
  return value
}

export const diagnostics = [
  ["month", "Month"], ["season", "Season"], ["weekday", "Day of Week"], ["temperature", "Temperature"], ["precipitation", "Precipitation"], ["snowfall", "Snowfall"], ["traffic_volume", "Traffic Volume"], ["truck_percentage", "Truck Percentage"], ["recent_history", "Recent Collision History"], ["historical_risk", "Historical Risk"], ["selection_concentration", "Intersection Selection Concentration"], ["weather_completeness", "Weather Completeness"],
] as const
export type Dimension = (typeof diagnostics)[number][0]
