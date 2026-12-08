export const NA = "N/A"
const finite = (value: number | null | undefined): value is number => typeof value === "number" && Number.isFinite(value)
const probabilityFormat = new Intl.NumberFormat("en-US", { style: "percent", minimumFractionDigits: 2, maximumFractionDigits: 2 })
const countFormat = new Intl.NumberFormat("en-US")
const ordinalRules = new Intl.PluralRules("en", { type: "ordinal" })

export function formatProbability(value: number | null | undefined): string {
  return finite(value) && value >= 0 && value <= 1 ? probabilityFormat.format(value) : NA
}
export function formatCount(value: number | null | undefined): string {
  return finite(value) && Number.isInteger(value) && value >= 0 ? countFormat.format(value) : NA
}
export function formatAP(value: number | null | undefined): string {
  return finite(value) && value >= 0 && value <= 1 ? value.toFixed(4) : NA
}
export function formatPercentile(value: number | null | undefined): string {
  if (!finite(value) || value < 0 || value > 1) return NA
  const ordinal = Math.round(value * 100)
  const endings: Record<string, string> = { one: "st", two: "nd", few: "rd", other: "th" }
  return `${ordinal}${endings[ordinalRules.select(ordinal)] ?? "th"} percentile`
}
export function validIsoDate(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false
  const [year, month, day] = value.split("-").map(Number)
  if (year === undefined || month === undefined || day === undefined || year < 1000) return false
  const date = new Date(Date.UTC(year, month - 1, day))
  return date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day
}
export function formatIsoDate(value: string | null | undefined): string {
  if (!value || !validIsoDate(value)) return NA
  const [year, month, day] = value.split("-").map(Number)
  return new Intl.DateTimeFormat("en-US", { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" }).format(new Date(Date.UTC(year!, month! - 1, day!)))
}
export function formatCheckedAt(value: number | null): string {
  return value === null ? "Not checked" : new Intl.DateTimeFormat("en-US", { hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(value)
}
