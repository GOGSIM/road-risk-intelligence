import { expect, type Page, type Locator } from "@playwright/test"
import { mkdirSync, readFileSync } from "node:fs"
import { join } from "node:path"
import type { Schemas } from "../src/api/types"
import { evidence } from "./services"
import { liveBasemap } from "./basemap-transport"
type Prediction = Schemas["Prediction"]

const timings: Record<"inference" | "k_http" | "k_ui" | "details_http" | "details_ui" | "map_selection" | "frontend_ready", number[]> = { inference: [], k_http: [], k_ui: [], details_http: [], details_ui: [], map_selection: [], frontend_ready: [] }
const applied = (page: Page) => page.locator(".explorer-page")
const map = (page: Page) => page.getByRole("region", { name: "Ottawa map", exact: true })
type BrowserMeasures = { __app06Measures: Record<string, { started: number; duration: number | null }> }
async function armMeasure(trigger: Locator, name: string, selector: string, attribute: string, expected: string) {
  await trigger.evaluate((button, options) => {
    const measurements = (window as Window & Partial<BrowserMeasures>).__app06Measures ??= {}
    const value = { started: 0, duration: null as number | null }; measurements[options.name] = value
    button.addEventListener("click", () => { value.started = performance.now() }, { once: true, capture: true })
    const observer = new MutationObserver(() => {
      const target = document.querySelector(options.selector)
      if (value.started && target?.getAttribute(options.attribute) === options.expected) { value.duration = performance.now() - value.started; observer.disconnect() }
    })
    observer.observe(document.documentElement, { attributes: true, subtree: true, childList: true })
  }, { name, selector, attribute, expected })
}
async function measured(page: Page, name: string) { return page.evaluate(name => (window as Window & Partial<BrowserMeasures>).__app06Measures?.[name]?.duration ?? null,name) }
async function resourceTime(page: Page, url: string) { return page.evaluate(url => performance.getEntriesByName(url).at(-1)?.duration ?? 0,url) }

function observe(page: Page) {
  const requests: { method: string; path: string; query: string }[] = []
  const errors: string[] = []; const consoleErrors: { text: string; url: string }[] = []
  page.on("request", request => { const url = new URL(request.url()); if (url.pathname.startsWith("/api/") || url.pathname === "/health") requests.push({ method: request.method(), path: url.pathname, query: url.search }) })
  page.on("pageerror", error => errors.push(error.message))
  page.on("console", message => { if (message.type() === "error") consoleErrors.push({ text: message.text(), url: message.location().url }) })
  return { requests, errors, consoleErrors }
}
async function open(page: Page, points = true, retryBasemap = true) {
  const start = Date.now()
  if (retryBasemap) await liveBasemap(page)
  await page.goto("/")
  // Cold registered-file hashing measured 16.2 s on this environment. Observe
  // actual readiness before the unchanged Run assertion; all startup time still
  // remains in frontend_ready and inference/K/details thresholds are unchanged.
  await expect(page.getByRole("button", { name: /^View readiness: (Ready to load|Model loaded)$/ })).toBeVisible({ timeout: 30000 })
  await expect(page.getByRole("button", { name: "Run prediction", exact: true })).toBeEnabled()
  if (points) { await expect(map(page)).toHaveAttribute("data-point-count", "666"); await expect.poll(async () => Number(await map(page).getAttribute("data-visible-count")), { timeout: 30000 }).toBeGreaterThan(0) }
  timings.frontend_ready.push(Date.now()-start)
}
async function setDate(page: Page, date: string) {
  const period = date.slice(0, 4)
  const trigger = page.getByRole("combobox", { name: "Evaluation period" })
  if (!(await trigger.textContent())?.includes(period)) { await trigger.click(); await page.getByRole("option", { name: period === "2020" ? "2020 — Stress Test" : "2019 — Independent Test" }).click() }
  await page.getByLabel("Target date", { exact: true }).fill(date)
}
async function run(page: Page, date: string) {
  await setDate(page, date)
  const response = page.waitForResponse(response => response.request().method() === "POST" && new URL(response.url()).pathname === "/api/v1/predictions")
  const start = Date.now(); await page.getByRole("button", { name: "Run prediction", exact: true }).click()
  const http = await response; expect(http.status()).toBe(200)
  const payload = await http.json() as Prediction
  timings.inference.push(Date.now() - start)
  await expect(applied(page)).toHaveAttribute("data-applied-target", date)
  await expect(applied(page)).toHaveAttribute("data-prediction-id", payload.prediction_id)
  if (await map(page).count()) await expect(map(page)).toHaveAttribute("data-rendered-prediction", payload.prediction_id)
  expect(payload.ranking).toHaveLength(666); expect(new Set(payload.ranking.map(row => row.intersection_id)).size).toBe(666)
  expect(payload.ranking.every(row => /^[0-9]{7}$/.test(row.intersection_id) && !("target" in row))).toBe(true)
  return payload
}
async function setK(page: Page, k: number) {
  const response = page.waitForResponse(response => new URL(response.url()).pathname.endsWith("/top-k") && new URL(response.url()).searchParams.get("top_k") === String(k))
  const trigger = page.getByRole("radiogroup", { name: "TOP-K selection" }).getByRole("radio", { name: String(k), exact: true })
  await armMeasure(trigger,"k",await map(page).count() ? ".risk-map" : ".explorer-page",await map(page).count() ? "data-rendered-k" : "data-applied-k",String(k))
  await trigger.click()
  const http = await response; expect(http.status()).toBe(200); const payload = await http.json() as Prediction
  timings.k_http.push(await resourceTime(page,http.url()))
  await expect(applied(page)).toHaveAttribute("data-applied-k", String(k))
  if (await map(page).count()) await expect(map(page)).toHaveAttribute("data-rendered-k", String(k))
  const elapsed=await measured(page,"k"); if(elapsed!==null) timings.k_ui.push(elapsed)
  return payload
}
async function selectRow(page: Page, id: string) {
  if (await page.locator(`.intersection-details[data-selected-id="${id}"]`).count()) await page.getByRole("button", { name: "Close intersection details" }).click()
  const response = page.waitForResponse(response => new URL(response.url()).pathname.endsWith(`/intersections/${id}`))
  const trigger=page.locator(`.ranking-row[data-intersection="${id}"]`)
  await armMeasure(trigger,"details",`.intersection-details[data-selected-id="${id}"]`,"aria-busy","false")
  await trigger.click()
  const http = await response; expect(http.status()).toBe(200); const details = await http.json() as Schemas["Details"]
  timings.details_http.push(await resourceTime(page,http.url()))
  await expect(page.getByRole("complementary", { name: `Intersection details ${id}` }).getByText(/Raw features/)).toBeVisible()
  const elapsed=await measured(page,"details"); if(elapsed!==null) timings.details_ui.push(elapsed)
  if (await map(page).count()) await expect(map(page)).toHaveAttribute("data-selected-id", id)
  return details
}
async function clickRealMapPoint(page: Page, prediction: Prediction) {
  const geo = await (await page.request.get("/api/v1/intersections")).json() as Schemas["Geography"]
  const center = (await map(page).getAttribute("data-map-center"))!.split(",").map(Number)
  const zoom = Number(await map(page).getAttribute("data-map-zoom")); const bounds = await map(page).boundingBox(); if (!bounds) throw new Error("Map bounds missing")
  const y = (latitude: number) => (1 - Math.log(Math.tan(Math.PI / 4 + latitude * Math.PI / 360)) / Math.PI) / 2
  const scale = 512 * 2 ** zoom
  const candidates = geo.features.map(feature => ({ feature, x: bounds.width / 2 + (feature.geometry.coordinates[0] - center[0]!) / 360 * scale, y: bounds.height / 2 + (y(feature.geometry.coordinates[1]) - y(center[1]!)) * scale }))
  const point = candidates.find(point => point.x > 90 && point.x < bounds.width - 390 && point.y > 110 && point.y < bounds.height - 155 && !prediction.ranking.find(row => row.intersection_id === point.feature.properties.intersection_id)?.selected_top_k && candidates.every(other => other === point || Math.hypot(point.x - other.x, point.y - other.y) > 10))
  if (!point) throw new Error("No isolated verified point available in uncovered map viewport")
  const id = point.feature.properties.intersection_id
  await armMeasure(page.locator(".maplibregl-canvas"),"map-selection",".risk-map","data-rendered-selected",id)
  await page.mouse.click(bounds.x + point.x, bounds.y + point.y)
  await expect(page.getByRole("complementary", { name: `Intersection details ${id}` })).toBeVisible()
  await expect(page.locator(`.ranking-row[data-intersection="${id}"]`)).toHaveAttribute("aria-pressed", "true")
  await expect(map(page)).toHaveAttribute("data-rendered-selected",id)
  const elapsed=await measured(page,"map-selection"); if(elapsed!==null) timings.map_selection.push(elapsed)
  return id
}
async function csv(page: Page, scope: "top-k" | "all" | "selected", outcomes = false) {
  await page.getByRole("button", { name: "Export CSV", exact: true }).click()
  const dialog = page.getByRole("dialog", { name: "Export applied prediction" })
  await expect(dialog.getByRole("checkbox", { name: "Include observed outcomes (target)" })).not.toBeChecked()
  if (scope !== "top-k") {
    await dialog.getByRole("combobox", { name: "Rows to export" }).click()
    await page.getByRole("option", { name: scope === "all" ? "All intersections (666)" : /^Selected intersection/ }).click()
  }
  if (outcomes) await dialog.getByRole("checkbox", { name: "Include observed outcomes (target)" }).check()
  const download = page.waitForEvent("download"); await dialog.getByRole("button", { name: "Download CSV" }).click()
  const file = await download; expect(file.suggestedFilename()).toMatch(/^[a-zA-Z0-9._-]+\.csv$/)
  mkdirSync(join(evidence, "exports"), { recursive: true }); const path = join(evidence, "exports", `${scope}-${outcomes}-${Date.now()}.csv`)
  await file.saveAs(path)
  const lines = readFileSync(path, "utf8").trimEnd().split(/\r?\n/); const fields = lines.shift()!.split(",")
  return lines.map(line => Object.fromEntries(line.split(",").map((value, i) => [fields[i]!, value])))
}
async function desktopLayout(page: Page, width: number, height: number) {
  await page.setViewportSize({ width, height })
  await expect.poll(()=>page.evaluate(()=>{const plot=document.querySelector(".history-plot");const svg=plot?.querySelector(".svg-container");return !plot || !svg || svg.getBoundingClientRect().width <= plot.getBoundingClientRect().width+1})).toBe(true)
  const checks = await page.evaluate(() => {
    const card = document.querySelector(".intersection-details")?.getBoundingClientRect()
    const workspace = document.querySelector(".explorer-workspace")!.getBoundingClientRect()
    const status = document.querySelector(".explorer-status")!.getBoundingClientRect()
    return { width: innerWidth, height: innerHeight, scrollWidth: document.documentElement.scrollWidth, scrollHeight: document.documentElement.scrollHeight, cardFits: !card || card.top >= workspace.top && card.bottom <= workspace.bottom && card.right <= workspace.right, footerFits: status.bottom <= innerHeight, mapWidth: workspace.width, mapHeight: workspace.height }
  })
  expect(checks.scrollWidth).toBeLessThanOrEqual(width); expect(checks.scrollHeight).toBeLessThanOrEqual(height)
  expect(checks.cardFits).toBe(true); expect(checks.footerFits).toBe(true)
  await page.screenshot({ path: join(evidence, `explorer-applied-${width}x${height}.png`), fullPage: true })
  return checks
}


export { timings, applied, map, observe, open, setDate, run, setK, selectRow, clickRealMapPoint, csv, desktopLayout }
