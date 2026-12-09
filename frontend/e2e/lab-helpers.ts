import { execFileSync } from "node:child_process"
import { createHash } from "node:crypto"
import { join } from "node:path"
import { expect, type Page } from "@playwright/test"
import { root } from "./services"
import type { Schemas } from "../src/api/types"

export type Period = 2018 | 2019 | 2020
export type Kind = "raw" | "calibrated"
export function sourceReports(): Record<string, Schemas["ReportTable"]> {
  return JSON.parse(execFileSync(join(root, ".venv-backend/Scripts/python.exe"), ["-c", "import json;from backend.resources import Resources;from backend.settings import Settings;from backend.catalog import REPORTS;r=Resources(Settings());print(json.dumps({name:r.report_table(name) for name in sorted(REPORTS)},allow_nan=False))"], { cwd: root, encoding: "utf8", windowsHide: true, maxBuffer: 8 * 1024 * 1024 })) as Record<string, Schemas["ReportTable"]>
}
export const kpi = (page: Page) => page.locator(".lab-kpis")
export async function period(page: Page, year: Period) {
  await page.getByRole("combobox", { name: "Model Lab evaluation period" }).click()
  await page.getByRole("option", { name: year === 2018 ? "2018 — Development / Calibration" : year === 2019 ? "2019 — Independent Test" : "2020 — Stress Test", exact: true }).click()
  await expect(page.locator(".analytics-page")).toHaveAttribute("data-lab-period", String(year))
}
export async function section(page: Page, name: string) { await page.getByRole("navigation", { name: "Model Lab sections" }).getByRole("link", { name, exact: true }).click() }
export async function graph(page: Page, view: string, year: Period, kind: Kind) {
  const plot = page.getByRole("img", { name: `${view} chart · ${year} · ${kind}`, exact: true })
  await expect(plot).toHaveAttribute("aria-busy", "false", { timeout: 60000 })
  await expect(plot).toHaveAttribute("data-rendered-identity", new RegExp(`^${year}:${kind}:`))
  return plot
}
export async function assertKpi(page: Page, year: Period, scorecard: Schemas["ReportTable"]) {
  await expect(kpi(page)).toHaveAttribute("data-kpi-period", String(year), { timeout: 30000 })
  const row = scorecard.rows.find(row => row.evaluation_year === year)!
  for (const name of ["average_precision", "micro_recall_at_20", "brier_score", "roc_auc"]) {
    await expect(kpi(page).locator(`[data-metric="${name}"]`)).toHaveText(Number(row[name]).toFixed(4))
    expect(Number(await kpi(page).locator(`[data-metric="${name}"]`).getAttribute("data-value"))).toBe(row[name])
  }
  const details = page.locator(".lab-metric-details")
  await details.locator("summary").first().click()
  for (const name of ["ap_lift", "precision_at_20", "macro_recall_at_20", "log_loss", "prevalence", "mean_probability", "calibration_bias", "expected_to_observed_ratio"]) await expect(details.locator(`[data-metric="${name}"]`)).toHaveText(Number(row[name]).toFixed(6))
  await details.locator("summary").first().click()
}
export function observeLab(page: Page) {
  const requests: { method: string; path: string; query: string; at: number }[] = [], errors: string[] = [], consoleErrors: { text: string; url: string }[] = []
  const curves: { url: string; status: number; bodyBytes: number; contentLength: string | undefined; requestAt: number; finishedAt: number; value: Schemas["Curves"] }[] = []
  const pending: Promise<void>[] = []
  page.on("request", request => { const url = new URL(request.url()); if (url.pathname.startsWith("/api/") || url.pathname === "/health") requests.push({ method: request.method(), path: url.pathname, query: url.search, at: Date.now() }) })
  page.on("pageerror", error => errors.push(error.message)); page.on("console", message => { if (message.type() === "error") consoleErrors.push({ text: message.text(), url: message.location().url }) })
  const bodyErrors: string[] = []
  // Curve bodies exceed Chromium's default inspector resource buffer. Own a
  // bounded large-response CDP buffer instead of re-fetching scientific data.
  const ready = page.context().newCDPSession(page).then(async session => {
    const responses = new Map<string, { url: string; status: number; headers: Record<string, string | number> }>()
    session.on("Network.responseReceived", (event: { requestId: string; response: { url: string; status: number; headers: Record<string, string | number> } }) => {
      if (new URL(event.response.url).pathname === "/api/v1/evaluation/curves" && event.response.status === 200) responses.set(event.requestId, event.response)
    })
    session.on("Network.loadingFinished", (event: { requestId: string }) => {
      const response = responses.get(event.requestId)
      if (!response) return
      responses.delete(event.requestId)
      pending.push((async () => {
        try {
          const captured = await session.send("Network.getResponseBody", { requestId: event.requestId })
          const body = Buffer.from(captured.body, captured.base64Encoded ? "base64" : "utf8")
          curves.push({ url: response.url, status: response.status, bodyBytes: body.length, contentLength: String(response.headers["content-length"] ?? ""), requestAt: requests.filter(request => request.path.endsWith("/curves") && request.query === new URL(response.url).search).at(-1)?.at ?? 0, finishedAt: Date.now(), value: JSON.parse(body.toString()) as Schemas["Curves"] })
        } catch (error) { bodyErrors.push(String(error)) }
      })())
    })
    await session.send("Network.enable", { maxTotalBufferSize: 128 * 1024 * 1024, maxResourceBufferSize: 32 * 1024 * 1024 })
  })
  return { requests, errors, consoleErrors, curves, bodyErrors, ready, settled: () => Promise.all(pending) }
}
export async function assertCurveInputs(page: Page, view: "pr" | "roc" | "calibration", value: Schemas["Curves"]) {
  const plot = await graph(page, view, value.period, value.probability_kind)
  const arrays = view === "pr" ? [value.curves.precision_recall?.recall, value.curves.precision_recall?.precision] : view === "roc" ? [value.curves.roc?.false_positive_rate, value.curves.roc?.true_positive_rate] : [value.reliability.map(row => row[`mean_${value.probability_kind}_probability`]), value.reliability.map(row => row.observed_rate)]
  const expected = createHash("sha256").update(JSON.stringify(arrays)).digest("hex")
  const actual = await plot.evaluate(async element => {
    const data = (element as HTMLElement & { data: { x: unknown[]; y: unknown[] }[] }).data[0]!
    const buffer = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(JSON.stringify([data.x, data.y])))
    return { hash: [...new Uint8Array(buffer)].map(value => value.toString(16).padStart(2, "0")).join(""), length: data.x.length }
  })
  expect(actual.hash).toBe(expected)
  return { view, period: value.period, kind: value.probability_kind, points: actual.length, exactInputSha256: actual.hash, apiFingerprint: value.fingerprint, provenance: value.provenance, bins: value.binning_column }
}
export async function layout(page: Page) {
  const result = await page.evaluate(() => ({ width: innerWidth, height: innerHeight, scrollWidth: document.documentElement.scrollWidth, scrollHeight: document.documentElement.scrollHeight, contentScrollWidth: document.querySelector(".lab-content")!.scrollWidth, contentWidth: document.querySelector(".lab-content")!.clientWidth }))
  expect(result.scrollWidth).toBe(result.width); expect(result.scrollHeight).toBe(result.height); expect(result.contentScrollWidth).toBeLessThanOrEqual(result.contentWidth)
  return result
}
export async function marks(page: Page) {
  await page.addInitScript(() => {
    const evidence = { kpi: null as number | null, chart: null as number | null }
    Object.assign(window, { __labMarks: evidence })
    new MutationObserver(() => {
      const kpi = document.querySelector<HTMLElement>(".lab-kpis")
      if (evidence.kpi === null && kpi?.offsetParent) evidence.kpi = performance.now()
      const plot = document.querySelector<HTMLElement>('.lab-plot[aria-label^="pr chart"][aria-busy="false"]')
      if (evidence.chart === null && plot?.offsetParent && plot.style.visibility !== "hidden") evidence.chart = performance.now()
    }).observe(document, { childList: true, subtree: true, attributes: true })
  })
}
