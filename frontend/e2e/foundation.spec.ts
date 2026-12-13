import { test, expect, chromium, type Page, type Browser } from "@playwright/test"
import { writeFileSync, unlinkSync } from "node:fs"
import { join } from "node:path"
import { Services, evidence, uiOrigin, emptyCheckout } from "./services"
import { liveBasemap } from "./basemap-transport"

test.describe.configure({ mode: "serial" })
const services = new Services()
const foundationPaths = new Set(["/health", "/api/v1/status", "/api/v1/models", "/api/v1/dates", "/api/v1/intersections"])
const allowed = new Set([...foundationPaths, "/api/v1/training/options", "/api/v1/experiments", "/api/v1/evaluation", "/api/v1/evaluation/curves", "/api/v1/evaluation/comparison", "/api/v1/evaluation/probability-metrics", "/api/v1/evaluation/experiments", "/api/v1/evaluation/validation", "/api/v1/evaluation/top-k", "/api/v1/evaluation/errors", "/api/v1/evaluation/group-contributions", "/api/v1/features", "/api/v1/models/ottawa_v2_lr_01/coefficients"])
const results: Record<string, unknown> = {}
let fresh: Browser | undefined

function observe(page: Page) {
  const requests: { method: string; path: string }[] = []
  const errors: string[] = []; const consoleErrors: string[] = []
  const httpFailures: { path: string; status: number }[] = []
  page.on("response", response => { const url = new URL(response.url()); if (url.pathname.startsWith("/api/") && response.status() >= 400) httpFailures.push({ path: url.pathname, status: response.status() }) })
  page.on("request", request => { const url = new URL(request.url()); if (url.pathname === "/health" || url.pathname.startsWith("/api/")) requests.push({ method: request.method(), path: url.pathname }) })
  page.on("pageerror", error => errors.push(error.message))
  page.on("console", message => { if (message.type() === "error") consoleErrors.push(message.text()) })
  return { requests, errors, consoleErrors, httpFailures }
}
function foundationOnly(requests: { method: string; path: string }[]) {
  expect(requests.length).toBeGreaterThan(2)
  expect(requests.every(request => request.method === "GET" && allowed.has(request.path))).toBe(true)
}
// Observe the actual HTTP prerequisite before the existing UI assertions.
// This includes cold registered-file hashing, not a relaxed latency target.
async function openWorkspace(page: Page, url: string) {
  await liveBasemap(page)
  const status = page.waitForResponse(response => new URL(response.url()).pathname === "/api/v1/status" && response.status() === 200, { timeout: 30000 })
  await page.goto(url); await (await status).finished()
}
async function layout(page: Page) {
  const measurements = await page.evaluate(() => {
    const header = document.querySelector(".app-header")!.getBoundingClientRect()
    const brand = document.querySelector(".project-brand")!.getBoundingClientRect()
    const navigation = document.querySelector(".primary-navigation")!.getBoundingClientRect()
    const tools = document.querySelector(".header-tools")!.getBoundingClientRect()
    return { width: innerWidth, height: innerHeight, scrollWidth: document.documentElement.scrollWidth, scrollHeight: document.documentElement.scrollHeight,
      headerFits: brand.right <= navigation.left && navigation.right <= tools.left && tools.right <= header.right,
      mainFits: document.querySelector("main")!.getBoundingClientRect().bottom <= innerHeight }
  })
  expect(measurements.scrollWidth).toBeLessThanOrEqual(measurements.width)
  expect(measurements.scrollHeight).toBeLessThanOrEqual(measurements.height)
  expect(measurements.headerFits).toBe(true); expect(measurements.mainFits).toBe(true)
  return measurements
}
async function keyboardNavigation(page: Page) {
  await page.getByRole("link", { name: "Risk Explorer", exact: true }).focus()
  await page.keyboard.press("Tab")
  await expect(page.getByRole("link", { name: "Model Lab", exact: true })).toBeFocused()
  const focusStyle = await page.getByRole("link", { name: "Model Lab", exact: true }).evaluate(element => ({ width: getComputedStyle(element).outlineWidth, style: getComputedStyle(element).outlineStyle }))
  expect(focusStyle.style).toBe("solid"); expect(parseFloat(focusStyle.width)).toBeGreaterThanOrEqual(2)
  await page.keyboard.press("Enter"); await expect(page.getByRole("heading", { name: "Model overview" })).toBeVisible()
  const about = page.getByRole("button", { name: "About this workspace" }); await about.focus(); await page.keyboard.press("Enter")
  const dialog = page.getByRole("dialog", { name: "Historical research, local workspace" }); await expect(dialog).toBeVisible()
  for (let i = 0; i < 8; i++) { await page.keyboard.press("Tab"); expect(await dialog.evaluate(element => element.contains(document.activeElement))).toBe(true) }
  await page.keyboard.press("Escape"); await expect(about).toBeFocused()
  await page.getByRole("link", { name: "Skip to workspace" }).focus(); await page.keyboard.press("Enter")
  await expect(page.locator("main")).toBeFocused(); await expect(page).toHaveURL(/#model-lab\/overview$/)
}

test.beforeAll(async () => { await services.startBackend(); await services.startVite() })
test.afterAll(async () => { await fresh?.close(); await services.close(); writeFileSync(join(evidence, "browser-evidence.json"), JSON.stringify(results, null, 2)) })

test("real backend: both pages, shared controls and three desktop layouts", async ({ page }) => {
  const events = observe(page); const layouts = []
  for (const [width, height] of [[1280, 720], [1440, 900], [1920, 1080]] as const) {
    // End the previous document before measuring fresh Risk Explorer startup.
    // Its lazy Model Lab request can otherwise begin during viewport resize.
    await page.goto("about:blank")
    const firstRequest = events.requests.length
    await page.setViewportSize({ width, height }); await openWorkspace(page, "/")
    await expect(page.getByRole("button", { name: "View readiness: Ready to load" })).toBeVisible()
    await expect(page.getByRole("button", { name: "Run prediction" })).toBeEnabled()
    expect(events.requests.slice(firstRequest).every(request => foundationPaths.has(request.path))).toBe(true)
    layouts.push({ page: "risk", ...await layout(page) })
    await page.screenshot({ path: join(evidence, `risk-${width}x${height}.png`), fullPage: true })
    await page.getByRole("link", { name: "Model Lab", exact: true }).click()
    await expect(page.getByRole("heading", { name: "Model overview" })).toBeVisible()
    layouts.push({ page: "lab", ...await layout(page) })
    await page.screenshot({ path: join(evidence, `lab-${width}x${height}.png`), fullPage: true })
  }
  for (const section of ["Experiments", "Features", "Calibration", "Validation", "Overview"]) {
    await page.getByRole("navigation", { name: "Model Lab sections" }).getByRole("link", { name: section }).click()
    await expect(page).toHaveURL(new RegExp(`#model-lab/${section.toLowerCase()}$`))
  }
  await keyboardNavigation(page)
  const opener = page.getByRole("button", { name: "View readiness: Ready to load" })
  await opener.click(); const drawer = page.getByRole("dialog", { name: "Local readiness" })
  await expect(drawer.getByText("Not loaded · expected")).toBeVisible()
  await drawer.getByRole("checkbox", { name: "Show only issues" }).check()
  await expect(drawer.getByText("No matching workflows")).toBeVisible()
  await drawer.getByRole("checkbox", { name: "Show only issues" }).uncheck()
  await drawer.getByRole("combobox", { name: "Workflow category" }).click()
  await page.getByRole("option", { name: "Aggregate analytics" }).click()
  await expect(drawer.getByRole("table")).toContainText("Aggregate research analytics")
  await expect(drawer.getByRole("table")).not.toContainText("2019")
  await drawer.getByRole("radio", { name: "Files", exact: true }).click()
  await drawer.getByRole("searchbox", { name: "Filter readiness" }).fill("cohort")
  await expect(drawer.getByRole("table", { name: "Dataset readiness" })).toContainText("cohort")
  await drawer.getByRole("switch", { name: "Automatic connection checks" }).uncheck()
  await expect(drawer.getByRole("switch")).not.toBeChecked()
  await drawer.getByRole("button", { name: "What these checks mean" }).click()
  await expect(drawer.getByText(/Canonical hash mismatches/)).toBeVisible()
  await page.screenshot({ path: join(evidence, "readiness-controls.png"), fullPage: true })
  await page.keyboard.press("Escape"); await expect(opener).toBeFocused()
  foundationOnly(events.requests); expect(events.errors).toEqual([]); expect(events.consoleErrors).toEqual([]); expect(events.httpFailures).toEqual([])
  expect((await (await page.request.get("/api/v1/status")).json()).model_load_state).toBe("NOT_LOADED")
  results.primary = { ...events, layouts, model_load_state: "NOT_LOADED", keyboard: "passed", dialogs: "focus trapped and restored", screenshots: 7 }
})

test("fresh browser session: owned backend outage and Retry recovery without reload", async () => {
  fresh = await chromium.launch(); const context = await fresh.newContext({ viewport: { width: 1440, height: 900 } }); const page = await context.newPage()
  const events = observe(page); await openWorkspace(page, uiOrigin)
  await expect(page.getByRole("button", { name: "View readiness: Ready to load" })).toBeVisible()
  await keyboardNavigation(page)
  await page.getByRole("link", { name: "Risk Explorer", exact: true }).click()
  await expect(page.getByRole("heading", { name: "Historical risk workspace" })).toBeVisible()
  const origin = await page.evaluate(() => performance.timeOrigin); const route = page.url()
  const before = Date.now(); await services.stopBackend()
  await expect(page.getByRole("button", { name: "View readiness: Backend unavailable" })).toBeVisible({ timeout: 12000 })
  const detectionMs = Date.now() - before
  await expect(page.getByRole("alert")).toContainText("Backend unavailable")
  await page.screenshot({ path: join(evidence, "backend-unavailable.png"), fullPage: true })
  await services.startBackend()
  const retryStatus = page.waitForResponse(response => new URL(response.url()).pathname === "/api/v1/status" && response.status() === 200, { timeout: 30000 })
  await page.getByRole("button", { name: "Retry", exact: true }).click()
  await (await retryStatus).finished()
  await expect(page.getByRole("button", { name: "View readiness: Ready to load" })).toBeVisible()
  expect(await page.evaluate(() => performance.timeOrigin)).toBe(origin); expect(page.url()).toBe(route)
  await page.screenshot({ path: join(evidence, "backend-recovered.png"), fullPage: true })
  foundationOnly(events.requests); expect(events.errors).toEqual([])
  expect(events.consoleErrors.every(error => error.includes("502") || error.includes("Failed to load resource"))).toBe(true)
  expect((await (await page.request.get("/api/v1/status")).json()).model_load_state).toBe("NOT_LOADED")
  results.fresh_session = { ...events, detectionMs, newChromiumProcess: true, bothPages: true, keyboard: "passed", retryWithoutReload: true, model_load_state: "NOT_LOADED", expectedOutageConsoleErrors: events.consoleErrors.length }
  await context.close(); await fresh.close(); fresh = undefined
})

test("real tracked-only checkout: partial readiness and missing model remain independent", async ({ browser }) => {
  await services.stopBackend(); const checkout = emptyCheckout(); await services.startBackend(checkout)
  const context = await browser.newContext({ viewport: { width: 1280, height: 720 } }); const page = await context.newPage(); const events = observe(page)
  await openWorkspace(page, uiOrigin)
  await expect(page.getByRole("button", { name: "View readiness: Data missing" })).toBeVisible()
  await expect(page.getByText("Partial readiness")).toBeVisible()
  await expect(page.getByText(/Aggregate analytics inputs are available/)).toBeVisible()
  const status = await (await page.request.get("/api/v1/status")).json()
  expect(status.readiness.workflows.model_lab_analytics.status).toBe("READY")
  expect(status.readiness.workflows.official_inference_2019.status).not.toBe("READY")
  expect(status.readiness.geography.status).not.toBe("READY"); expect(status.model_load_state).toBe("NOT_LOADED")
  await page.screenshot({ path: join(evidence, "partial-readiness.png"), fullPage: true })
  await page.getByRole("link", { name: "Model Lab", exact: true }).click()
  await expect(page.getByRole("table", { name: "Local workflow readiness" })).toContainText("Inputs ready")
  await expect(page.getByRole("heading", { name: "Curves unavailable", exact: true })).toBeVisible()
  foundationOnly(events.requests); expect(events.errors).toEqual([])
  expect(events.httpFailures).toEqual([{ path: "/api/v1/intersections", status: 503 }, { path: "/api/v1/evaluation/curves", status: 503 }])
  expect(events.consoleErrors).toHaveLength(2); expect(events.consoleErrors.every(error => error.includes("503"))).toBe(true)
  await context.close()
  await services.stopBackend(); unlinkSync(join(checkout, "artifacts", "ottawa", "ottawa_v2_lr_01.joblib")); await services.startBackend(checkout)
  const missingContext = await browser.newContext({ viewport: { width: 1280, height: 720 } })
  const missingPage = await missingContext.newPage(); const missingEvents = observe(missingPage)
  await openWorkspace(missingPage, uiOrigin)
  await expect(missingPage.getByRole("button", { name: "View readiness: Model unavailable" })).toBeVisible()
  const missing = await (await missingPage.request.get("/api/v1/status")).json()
  expect(missing.readiness.model_artifact.status).toBe("MISSING"); expect(missing.readiness.workflows.model_lab_analytics.status).toBe("READY")
  await missingPage.screenshot({ path: join(evidence, "missing-model.png"), fullPage: true })
  foundationOnly(missingEvents.requests); expect(missingEvents.errors).toEqual([])
  expect(missingEvents.httpFailures).toEqual([{ path: "/api/v1/intersections", status: 503 }])
  expect(missingEvents.consoleErrors).toHaveLength(1); expect(missingEvents.consoleErrors[0]).toContain("503")
  results.tracked_only = { ...events, missingModelEvents: missingEvents, ignoredDataAbsent: true, aggregateAnalytics: "READY", inference: status.readiness.workflows.official_inference_2019.status, geography: status.readiness.geography.status, initialModelLoad: status.model_load_state, missingArtifact: missing.readiness.model_artifact.status }
  await missingContext.close()
})
