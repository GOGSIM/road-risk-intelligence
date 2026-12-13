import { test, expect, type Page } from "@playwright/test"
import { spawn, execFileSync } from "node:child_process"
import { writeFileSync, existsSync } from "node:fs"
import { join } from "node:path"
import { root, evidence } from "./services"
import { Integrated, basePython, command } from "./integrated-services"
import { open, run, setK, selectRow, csv, map, desktopLayout } from "./explorer-helpers"
import { section, graph, assertKpi, sourceReports } from "./lab-helpers"
import { referenceComparison } from "./references"
import type { Schemas } from "../src/api/types"

const candidate = join(root, ".runtime/app10", `final candidate ${Date.now()}`)
const app = new Integrated(candidate)
const proof: Record<string, unknown> = {basemapMode:process.env.ROAD_RISK_BASEMAP_TEST_MODE??"live"}
let reproductionId = ""
test.use({ baseURL: "http://127.0.0.1:8018" })
test.describe.configure({ mode: "serial" })
test.beforeAll(async () => {
  test.setTimeout(900000)
  proof.snapshot = await command([join(root, "scripts/verify_candidate.py"), "--stage","app10","--destination", candidate, "--report", join(evidence, "candidate-final.json")], "candidate-final")
  proof.freshInstall = await command([join(candidate, "scripts/bootstrap.py"), "--skip-data"], "candidate-bootstrap-a", [2])
  proof.partialReport = app.report()
})
test.afterAll(async () => { try { await app.stop() } finally { writeFileSync(join(evidence, "integrated-evidence.json"), JSON.stringify({ candidate, ...proof }, null, 2)) } })
async function job(page: Page, id: string): Promise<Schemas["Experiment"]> { const response = await page.request.get(`/api/v1/experiments/${id}`); expect(response.status()).toBe(200); return await response.json() as Schemas["Experiment"] }
async function terminal(page: Page, id: string) {
  await expect.poll(async () => (await job(page, id)).status, { timeout: 300000, intervals: [300, 1000] }).not.toMatch(/^(QUEUED|RUNNING|CANCELLING)$/)
  return job(page, id)
}
function workers(id: string) { return execFileSync("powershell.exe", ["-NoProfile", "-Command", `Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*backend.training_worker ${id}*' -and $_.Name -eq 'python.exe' } | Select-Object -ExpandProperty ProcessId`], { windowsHide: true, encoding: "utf8" }).trim().split(/\s+/).filter(Boolean).map(Number) }
async function longJob(page: Page) {
  const response = await page.request.post("/api/v1/experiments", { data: { mode: "custom", configuration: { family: "random_forest", parameters: { n_estimators: 1000, max_depth: 30, min_samples_leaf: 1 } }, groups: ["Calendar", "Collision History", "Traffic", "Weather", "Nonlinear Transformations"] } })
  expect(response.status()).toBe(202); const value = await response.json() as Schemas["Experiment"]
  await expect.poll(async () => (await job(page, value.id)).stage, { timeout: 45000 }).toBe("FIT_CUSTOM_CLASSIFIER")
  expect(workers(value.id).length).toBeGreaterThan(0); return value
}

test("A: fresh tracked-only installation provides same-origin UI and aggregate analytics with honest missing data", async ({ page }) => {
  await app.start()
  const requests: string[] = []; const errors: string[] = []
  page.on("request", request => requests.push(`${request.method()} ${request.url()}`)); page.on("pageerror", error => errors.push(error.message))
  await page.goto("/#risk-explorer")
  await expect(page.getByRole("button", { name: "View readiness: Data missing" })).toBeVisible({ timeout: 45000 })
  await expect(page.getByRole("button", { name: "Run prediction", exact: true })).toBeDisabled()
  const status = await (await page.request.get("/api/v1/status")).json() as Schemas["Status"]
  expect(status.readiness?.workflows.model_lab_analytics?.status).toBe("READY")
  expect((await page.request.get("/openapi.json")).status()).toBe(200)
  expect(Object.keys((await (await page.request.get("/openapi.json")).json()).paths)).toHaveLength(31)
  await page.getByRole("link", { name: "Model Lab", exact: true }).click()
  await expect(page.locator(".lab-kpis")).toHaveAttribute("data-kpi-period", "2019", { timeout: 45000 })
  await expect(page.getByRole("heading", { name: "Curves unavailable", exact: true })).toBeVisible({ timeout: 45000 })
  await section(page, "Experiments"); await expect(page.getByRole("button", { name: "Reproduce Training", exact: true })).toBeDisabled()
  await page.goto("/model-lab/features"); await expect(page).toHaveURL(/#model-lab\/features$/); await page.reload()
  await expect(page.getByRole("heading", { name: "Original Feature Registry · frozen order", exact: true })).toBeVisible()
  expect(requests.some(url => url.includes(":5173"))).toBe(false)
  expect(requests.some(url => /^POST .*\/(predictions|experiments)$/.test(url))).toBe(false)
  expect(errors).toEqual([])
  await page.screenshot({ path: join(evidence, "integrated-a.png"), fullPage: true })
  proof.a = { requests, errors, aggregateReady: true, inferenceAndTrainingDisabled: true, openapiPaths: 31, noVite: true, startupMs:app.startups.at(-1) }
  await app.stop()
})

test("B: verified local raw import, reconstruction, real replay, analytics, reproduction and repeat bootstrap", async ({ page }) => {
  test.setTimeout(900000)
  proof.localPreparation = await command([join(candidate, "scripts/bootstrap.py"), "--local-data", root], "candidate-bootstrap-b")
  proof.preparedReport = app.report()
  expect(existsSync(join(candidate, "reports/ottawa/final_test_predictions_2019.csv"))).toBe(false)
  await app.start()
  const requests: string[] = []; const errors: string[] = []
  const basemapResponses: {url:string;status:number}[] = []
  page.on("request", request => requests.push(`${request.method()} ${request.url()}`)); page.on("pageerror", error => errors.push(error.message))
  page.on("response", response => { if (new URL(response.url()).hostname === "tiles.openfreemap.org") basemapResponses.push({url:response.url(),status:response.status()}) })
  await open(page)
  const liveBasemapState = await page.locator(".map-warning").count() ? await page.locator(".map-warning").textContent() : "ready"
  const comparisons = []
  for (const date of ["2019-01-02", "2020-02-29"]) {
    const prediction = await run(page, date); comparisons.push(await referenceComparison(prediction))
    const before = requests.filter(url => url.startsWith("POST ") && url.includes("/predictions")).length
    for (const k of [5, 10, 20, 50, 100]) {
      const ranked = await setK(page, k); expect(ranked.prediction_id).toBe(prediction.prediction_id)
      expect(ranked.ranking.filter(row => row.selected_top_k)).toHaveLength(k)
      expect(ranked.ranking.map(row => [row.intersection_id, row.score, row.daily_rank])).toEqual(prediction.ranking.map(row => [row.intersection_id, row.score, row.daily_rank]))
    }
    expect(requests.filter(url => url.startsWith("POST ") && url.includes("/predictions")).length).toBe(before)
    await selectRow(page, prediction.ranking[0]!.intersection_id)
    expect(await csv(page, "selected")).toHaveLength(1)
    await expect(map(page)).toHaveAttribute("data-point-count", "666")
  }
  proof.integratedLayouts = []
  for (const [width, height] of [[1280,720],[1440,900],[1920,1080]] as const) (proof.integratedLayouts as unknown[]).push(await desktopLayout(page,width,height))
  await page.getByRole("link", { name: "Model Lab", exact: true }).click()
  await assertKpi(page, 2019, sourceReports()["final/final_model_scorecard.csv"]!)
  await graph(page, "pr", 2019, "calibrated")
  for (const name of ["Features", "Calibration", "Validation", "Experiments"]) { await section(page, name); await expect(page.locator(".lab-content")).toBeVisible() }
  await expect(page.getByRole("button", { name: "Reproduce Training", exact: true })).toBeEnabled()
  const response = page.waitForResponse(response => response.request().method() === "POST" && new URL(response.url()).pathname === "/api/v1/experiments")
  const began = Date.now(); await page.getByRole("button", { name: "Reproduce Training", exact: true }).click()
  const started = await response; expect(started.status()).toBe(202); reproductionId = (await started.json()).id as string
  const result = await terminal(page, reproductionId); expect(result.status).toBe("COMPLETED")
  expect(result.result?.verification?.observations).toBe(727938)
  expect(result.result?.verification?.registered_reference_observations).toBe(0)
  proof.reproduction = { elapsedMs: Date.now()-began, result }
  await page.screenshot({ path: join(evidence, "integrated-b-reproduction.png"), fullPage: true })
  expect(errors).toEqual([]); expect(requests.some(url => url.includes(":5173"))).toBe(false)
  proof.b = { comparisons, requests, errors, noVite: true, directReferencesAbsent: true, externalReferenceOracleRows: 1332, liveBasemapState, basemapResponses }
  await app.stop()
  proof.repeat = await command([join(candidate, "scripts/bootstrap.py"), "--local-data", root], "candidate-bootstrap-repeat")
  const repeated = app.report(); expect(repeated.environment_reused).toBe(true); expect(repeated.frontend_dependencies_reused).toBe(true); expect(repeated.frontend_build_reused).toBe(true)
  expect((repeated.data as {events:unknown[]}).events).toEqual([])
  proof.repeatReport = repeated
  await app.start(); expect((await job(page,reproductionId)).status).toBe("COMPLETED")
  await page.goto("/#model-lab/experiments"); await page.reload()
  await expect(page.locator(`[data-experiment-id="${reproductionId}"]`)).toContainText("COMPLETED", { timeout: 45000 })
  await app.stop()
})

test("C: occupied foreign port survives; owned training stops on normal shutdown and supervisor failure", async ({ page }) => {
  test.setTimeout(300000)
  const foreign = spawn(basePython, ["-u", "-c", "from http.server import BaseHTTPRequestHandler,HTTPServer\nclass H(BaseHTTPRequestHandler):\n def do_GET(self):\n  self.send_response(200);self.end_headers();self.wfile.write(b'{\"status\":\"ok\"}')\nHTTPServer(('127.0.0.1',8017),H).serve_forever()"], { windowsHide: true, stdio: "ignore" })
  try {
    await expect.poll(async () => { try { return (await fetch("http://127.0.0.1:8017/health")).ok } catch { return false } }).toBe(true)
    proof.occupied = await command([join(candidate,"scripts/run_app.py"),"--no-browser","--port","8017"], "occupied-port", [3])
    expect(foreign.exitCode).toBeNull(); expect((await fetch("http://127.0.0.1:8017/health")).ok).toBe(true)
    await app.start(); const active = await longJob(page); const pids = workers(active.id); const began = Date.now()
    await app.stop(); await expect.poll(() => workers(active.id)).toEqual([])
    await app.start(); const stopped = await job(page, active.id)
    expect(stopped.status).toBe("FAILED"); expect(stopped.error?.code).toBe("BACKEND_SHUTDOWN")
    expect((await job(page,reproductionId)).status).toBe("COMPLETED")
    const normalMs = Date.now()-began
    const interrupted = await longJob(page); const interruptedPids=workers(interrupted.id); const crashAt=Date.now()
    await app.crash(); await expect.poll(() => workers(interrupted.id), { timeout: 15000 }).toEqual([])
    await app.start(); const failed = await job(page,interrupted.id)
    expect(failed.status).toBe("FAILED"); expect(failed.error?.code).toBe("BACKEND_INTERRUPTED"); expect(failed.result).toBeNull()
    const fresh = await page.request.post("/api/v1/experiments", { data: { mode:"custom", configuration:{ family:"decision_tree",parameters:{max_depth:3}},groups:["Traffic"] } })
    expect(fresh.status()).toBe(202); expect((await terminal(page,(await fresh.json()).id)).status).toBe("COMPLETED")
    proof.c = { foreignStillAlive:foreign.exitCode===null, normal:{id:active.id,pids,elapsedMs:normalMs,status:stopped.status,code:stopped.error?.code}, crash:{id:interrupted.id,pids:interruptedPids,elapsedMs:Date.now()-crashAt,status:failed.status,code:failed.error?.code}, processesAfter:[], freshCompleted:true }
    await app.stop()
  } finally { foreign.kill(); await app.stop() }
})
