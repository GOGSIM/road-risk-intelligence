import { test, expect, type Page } from "@playwright/test"
import { writeFileSync, readFileSync } from "node:fs"
import { execFileSync } from "node:child_process"
import { join } from "node:path"
import { Services, evidence } from "./services"
import { liveBasemap } from "./basemap-transport"
import { run } from "./explorer-helpers"
import { layout } from "./lab-helpers"
import { referenceComparison } from "./references"
import type { Schemas } from "../src/api/types"
type Job = Schemas["Experiment"]
const services = new Services()
const proof: Record<string, unknown> = {}
test.describe.configure({ mode: "serial" })
test.beforeAll(async () => { await services.startBackend(); await services.startVite() })
test.afterAll(async () => { await services.close(); writeFileSync(join(evidence, "training-browser-evidence.json"), JSON.stringify(proof, null, 2)) })
const prefix = "/api/v1/experiments"
async function job(page: Page, id: string): Promise<Job> { const response = await page.request.get(`${prefix}/${id}`); expect(response.status()).toBe(200); return await response.json() as Job }
async function terminal(page: Page, id: string) {
  await expect.poll(async () => (await job(page, id)).status, { timeout: 300000, intervals: [300, 1000] }).not.toMatch(/^(QUEUED|RUNNING|CANCELLING)$/)
  return job(page, id)
}
async function choose(page: Page, label: string, value: string) { await page.getByRole("combobox", { name: label, exact: true }).click(); await page.getByRole("option", { name: value, exact: true }).click() }
async function start(page: Page, label: string) {
  const pending = page.waitForResponse(response => response.request().method() === "POST" && new URL(response.url()).pathname === prefix)
  await page.getByRole("button", { name: label, exact: true }).click(); const response = await pending; expect(response.status()).toBe(202); return await response.json() as Job
}
async function training(page: Page) {
  await liveBasemap(page); await page.goto("/#model-lab/experiments")
  await expect(page.getByRole("button", { name: "Reproduce Training", exact: true })).toBeEnabled({ timeout: 45000 })
}
function workerPids(id: string) {
  const command = `Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*backend.training_worker ${id}*' -and $_.Name -eq 'python.exe' } | Select-Object -ExpandProperty ProcessId`
  return execFileSync("powershell.exe", ["-NoProfile", "-Command", command], { windowsHide: true, encoding: "utf8" }).trim().split(/\s+/).filter(Boolean).map(Number)
}

test("real official fit, concurrent prediction, cancellation, durable restart and local result actions", async ({ page }) => {
  test.setTimeout(600000)
  const errors: string[] = []; page.on("pageerror", error => errors.push(error.message))
  await page.setViewportSize({ width: 1440, height: 900 }); await training(page)
  const began = Date.now(); const reproduction = await start(page, "Reproduce Training")
  const reproduced = await terminal(page, reproduction.id)
  expect(reproduced.status).toBe("COMPLETED"); expect(reproduced.result?.verification?.observations).toBe(727938)
  expect(reproduced.result?.verification?.registered_reference_observations).toBe(727938)
  writeFileSync(join(evidence, "official-browser-result.json"), JSON.stringify(reproduced, null, 2))
  proof.reproduction = { id: reproduction.id, elapsedMs: Date.now() - began, result: reproduced.result }
  await expect(page.locator(`[data-experiment-id="${reproduction.id}"]`)).toContainText("COMPLETED", { timeout: 15000 })
  await choose(page, "Training model family", "Random Forest")
  await page.getByRole("spinbutton", { name: "Training n_estimators", exact: true }).fill("1000")
  await page.getByRole("spinbutton", { name: "Training max_depth", exact: true }).fill("30")
  await page.getByRole("spinbutton", { name: "Training min_samples_leaf", exact: true }).fill("1")
  const long = await start(page, "Train Model")
  await expect.poll(async () => (await job(page, long.id)).stage, { timeout: 45000 }).toBe("FIT_CUSTOM_CLASSIFIER")
  const owned = workerPids(long.id); expect(owned.length).toBeGreaterThan(0)
  expect((await job(page, long.id)).status).toBe("RUNNING")
  const conflict = await page.request.post(prefix, { data: { mode: "custom", configuration: { family: "decision_tree" }, groups: ["Traffic"] } })
  expect(conflict.status()).toBe(409); expect((await conflict.json()).details.active_id).toBe(long.id)
  expect(workerPids(long.id)).toEqual(owned)
  const healthStart = Date.now(); expect((await page.request.get("/health")).status()).toBe(200)
  const healthMs = Date.now() - healthStart
  await page.getByRole("link", { name: "Risk Explorer", exact: true }).click()
  await expect(page.getByRole("button", { name: "Run prediction", exact: true })).toBeEnabled()
  const inferenceStart = Date.now(); const prediction = await run(page, "2019-01-02"); const inferenceMs = Date.now() - inferenceStart
  expect(prediction.model_version).toBe("ottawa_v2_lr_01")
  const aligned = await referenceComparison(prediction)
  expect((await job(page, long.id)).status).toBe("RUNNING")
  expect((await page.request.get("/api/v1/evaluation?period=2019")).status()).toBe(200)
  await page.screenshot({ path: join(evidence, "prediction-during-real-training.png") })
  await page.getByRole("link", { name: "Model Lab", exact: true }).click()
  await expect(page.getByRole("button", { name: "Cancel Training", exact: true })).toBeEnabled({ timeout: 10000 })
  const cancelStart = Date.now(); await page.getByRole("button", { name: "Cancel Training", exact: true }).click()
  await expect.poll(async () => (await job(page, long.id)).status).toBe("CANCELLED")
  const cancelMs = Date.now() - cancelStart
  await expect.poll(() => workerPids(long.id), { timeout: 10000 }).toEqual([])
  proof.parallel = { id: long.id, workerPids: owned, conflict: 409, healthMs, inferenceMs, reference: aligned, stillRunningAfterPrediction: true, cancellationMs: cancelMs, ownedProcessesAfterCancel: [] }
  const restartStart = Date.now(); await services.stopBackend(); await services.startBackend()
  await page.reload(); await expect(page.getByRole("table", { name: "Local Experiment History", exact: true })).toContainText(reproduction.id, { timeout: 45000 })
  const history = await (await page.request.get(prefix)).json() as Schemas["Experiments"]
  expect(history.active_id).toBeNull(); expect((await job(page, long.id)).status).toBe("CANCELLED"); expect((await job(page, reproduction.id)).status).toBe("COMPLETED")
  proof.restart = { elapsedMs: Date.now() - restartStart, phantomActive: false, reproductionPreserved: true, cancelledPreserved: true }
  await choose(page, "Training model family", "Decision Tree")
  await page.getByText("Temporal CV · three expanding-window folds within 2017", { exact: true }).click()
  const fresh = await start(page, "Train Model"); const completed = await terminal(page, fresh.id)
  expect(completed.status).toBe("COMPLETED"); expect(completed.result?.temporal_cv).toHaveLength(3)
  const row = page.locator(`[data-experiment-id="${fresh.id}"]`); await expect(row).toContainText("COMPLETED")
  await row.getByRole("button", { name: "View Details", exact: true }).click()
  await expect(page.locator(`[data-result-id="${fresh.id}"]`)).toContainText('"probability_kind": "raw"')
  await row.getByRole("checkbox", { name: `Compare ${fresh.id}`, exact: true }).check()
  await expect(page.getByRole("table", { name: "Local development comparison", exact: true })).toContainText(fresh.id)
  await row.getByRole("button", { name: "Save", exact: true }).click()
  await expect.poll(async () => (await job(page, fresh.id)).saved_at).not.toBeNull()
  await row.getByRole("button", { name: "Load Configuration", exact: true }).click()
  await expect(page.getByRole("combobox", { name: "Training model family", exact: true })).toHaveText("Decision Tree")
  const downloads = []
  for (const label of ["Export Configuration JSON", "Export Result JSON", "Export Result CSV"]) {
    const pending = page.waitForEvent("download"); await page.getByRole("button", { name: label, exact: true }).click(); const download = await pending
    const path = join(evidence, download.suggestedFilename()); await download.saveAs(path)
    const body = readFileSync(path, "utf8"); expect(body).toContain(label.includes("Configuration") ? '"custom"' : fresh.id); downloads.push({ label, bytes: Buffer.byteLength(body), name: download.suggestedFilename() })
  }
  const layouts=[]
  for (const [width, height] of [[1280,720],[1440,900],[1920,1080]] as const) {
    await page.setViewportSize({width,height}); layouts.push(await layout(page)); await page.screenshot({ path: join(evidence, `training-${width}x${height}.png`) })
  }
  await page.getByRole('button',{name:'Reset Parameters',exact:true}).focus();await page.keyboard.press('Shift+Tab');await expect(page.getByRole('button',{name:'Train Model',exact:true})).toBeFocused()
  proof.layouts=layouts
  await row.getByRole("button", { name: "Delete", exact: true }).click(); await page.getByRole("button", { name: "Keep Experiment", exact: true }).click(); expect((await job(page, fresh.id)).status).toBe("COMPLETED")
  await row.getByRole("button", { name: "Delete", exact: true }).click(); await page.getByRole("button", { name: "Confirm Delete", exact: true }).click()
  await expect(page.locator(`[data-experiment-id="${fresh.id}"]`)).toHaveCount(0)
  expect((await page.request.get(`${prefix}/${fresh.id}`)).status()).toBe(404)
  proof.actions = { freshId: fresh.id, temporalFolds: 3, saved: true, compared: true, loaded: true, exports: downloads, deleteConfirmation: true, deleted: true }
  expect(errors).toEqual([])
})

test("abrupt backend interruption fails active training and allows a fresh successful job", async ({ page }) => {
  test.setTimeout(240000); await training(page)
  await choose(page, "Training model family", "Random Forest")
  await page.getByRole("spinbutton", { name: "Training n_estimators", exact: true }).fill("1000")
  await page.getByRole("spinbutton", { name: "Training max_depth", exact: true }).fill("30")
  await page.getByRole("spinbutton", { name: "Training min_samples_leaf", exact: true }).fill("1")
  const active = await start(page, "Train Model")
  await expect.poll(async () => (await job(page, active.id)).stage, { timeout: 45000 }).toBe("FIT_CUSTOM_CLASSIFIER")
  const pids = workerPids(active.id); expect(pids.length).toBeGreaterThan(0)
  const startTime = Date.now(); await services.crashBackend()
  await expect.poll(() => workerPids(active.id), { timeout: 10000 }).toEqual([])
  await services.startBackend(); const failed = await job(page, active.id)
  expect(failed.status).toBe("FAILED"); expect(failed.error?.code).toBe("BACKEND_INTERRUPTED"); expect(failed.result).toBeNull()
  const fresh = await page.request.post(prefix, { data: { mode: "custom", configuration: { family: "decision_tree", parameters: { max_depth: 3 } }, groups: ["Calendar", "Traffic"] } })
  expect(fresh.status()).toBe(202); const completed = await terminal(page, (await fresh.json()).id); expect(completed.status).toBe("COMPLETED")
  proof.crash = { interruptedId: active.id, pidsBefore: pids, processesAfter: [], recoveredStatus: failed.status, code: failed.error?.code, recoveryAndFreshJobMs: Date.now() - startTime, freshCompleted: completed.id }
})
