import { test, expect, type Page, type Route, type APIResponse } from "@playwright/test"
import { readFileSync, writeFileSync, unlinkSync } from "node:fs"
import { join } from "node:path"
import { Services, evidence, uiOrigin, preparedCheckout } from "./services"
import { referenceComparison, specialDays } from "./references"
import { liveBasemap } from "./basemap-transport"
import type { Schemas } from "../src/api/types"
import { timings, applied, map, observe, open, setDate, run, setK, selectRow, clickRealMapPoint, csv, desktopLayout } from "./explorer-helpers"

type Prediction = Schemas["Prediction"]
test.describe.configure({ mode: "serial" })
const services = new Services()
const result: Record<string, unknown> = {}
const output = join(evidence, "risk-explorer-evidence.json")
test.beforeAll(async () => { await services.startBackend(); await services.startVite() })
test.afterAll(async () => { await services.close(); writeFileSync(output, JSON.stringify({ ...result, timings }, null, 2)) })

test("real 666-row predictions, reference equivalence, all K, map synchronization and retained navigation", async ({ page }) => {
  const events = observe(page); await page.setViewportSize({ width: 1440, height: 900 }); await open(page)
  const canvas = await page.locator(".maplibregl-canvas").elementHandle(); if (!canvas) throw new Error("Map canvas missing")
  const first = await run(page, "2019-01-02"); const firstRef = await referenceComparison(first)
  expect(events.requests.filter(request => request.path.endsWith("/outcomes"))).toHaveLength(0)
  const posts = events.requests.filter(request => request.method === "POST").length
  for (const k of [5, 50, 20, 10, 100, 20]) {
    const next = await setK(page, k)
    expect(next.prediction_id).toBe(first.prediction_id); expect(next.coverage).toBe(k / 666)
    expect(next.ranking.filter(row => row.selected_top_k).map(row => row.intersection_id)).toEqual(first.ranking.slice(0, k).map(row => row.intersection_id))
    expect(next.ranking.map(row => [row.score, row.daily_rank, row.raw_logit, row.raw_probability, row.calibrated_probability])).toEqual(first.ranking.map(row => [row.score, row.daily_rank, row.raw_logit, row.raw_probability, row.calibrated_probability]))
    await expect(map(page)).toHaveAttribute("data-rendered-priority", String(k))
  }
  expect(events.requests.filter(request => request.method === "POST")).toHaveLength(posts)
  const top = first.ranking[0]!.intersection_id; await selectRow(page, top)
  const selected = await clickRealMapPoint(page, first)
  expect(first.ranking.find(row => row.intersection_id === selected)!.selected_top_k).toBe(false)
  await expect(page.getByRole("button", { name: "All intersections", exact: true })).toHaveAttribute("aria-pressed", "true")
  const rank30 = first.ranking[29]!.intersection_id; await selectRow(page,rank30)
  const rank30Panel = page.getByRole("complementary",{name:`Intersection details ${rank30}`})
  await expect(rank30Panel.locator(".js-plotly-plot")).toBeVisible({timeout:30000})
  const historyCalls = events.requests.filter(request=>request.path.endsWith("/history")).length
  await setK(page,5); await expect(rank30Panel).toContainText("Outside TOP-5")
  await setK(page,50); await expect(rank30Panel).toContainText("TOP-50 priority")
  expect(events.requests.filter(request=>request.path.endsWith("/history"))).toHaveLength(historyCalls)
  expect(events.requests.filter(request=>request.method==="POST")).toHaveLength(posts)
  await selectRow(page,first.ranking[0]!.intersection_id)
  await selectRow(page,rank30) // same applied ID/K: previously loaded raw details
  const cachedDetailsMs=timings.details_ui.at(-1)!
  expect(cachedDetailsMs).toBeLessThanOrEqual(200)
  await page.locator(`.ranking-row[data-intersection="${rank30}"]`).focus()
  await page.keyboard.press("ArrowDown"); await page.keyboard.press("Enter")
  const keyboardId=first.ranking[30]!.intersection_id
  await expect(map(page)).toHaveAttribute("data-selected-id",keyboardId)
  await selectRow(page,rank30)
  await page.getByRole("searchbox",{name:"Search intersection ID or road"}).fill(rank30)
  await expect(page.locator(".ranking-row")).toHaveCount(1); await expect(page.locator(".ranking-row")).toContainText("30")
  await page.getByRole("searchbox",{name:"Search intersection ID or road"}).fill("")
  const names=await (await page.request.get("/api/v1/intersections")).json() as Schemas["Geography"]
  const road=names.features.find(feature=>feature.properties.intersection_id===rank30)!.properties.primary_road
  await page.getByRole("searchbox",{name:"Search intersection ID or road"}).fill(road)
  const matchingIds=await page.locator(".ranking-row").evaluateAll(rows=>rows.map(row=>row.getAttribute("data-intersection")))
  expect(matchingIds.length).toBeGreaterThan(0)
  expect(matchingIds.every(id=>names.features.find(feature=>feature.properties.intersection_id===id)!.properties.display_name.toLowerCase().includes(road.toLowerCase()))).toBe(true)
  await page.getByRole("searchbox",{name:"Search intersection ID or road"}).fill("")
  await page.getByRole("button",{name:"Fit all intersections"}).click()
  await page.getByRole("radiogroup",{name:"Map visibility"}).getByRole("radio",{name:"TOP-K only",exact:true}).click()
  await expect(map(page)).toHaveAttribute("data-visible-count","50")
  await page.getByRole("radiogroup",{name:"Map visibility"}).getByRole("radio",{name:"All points",exact:true}).click()
  await expect(map(page)).toHaveAttribute("data-visible-count","666")
  const selectedBefore = await map(page).getAttribute("data-selected-id"); const viewBefore = await map(page).getAttribute("data-map-center")
  await page.getByRole("link", { name: "Model Lab", exact: true }).click(); await expect(page.getByRole("heading", { name: "Model overview" })).toBeVisible()
  await page.getByRole("link", { name: "Risk Explorer", exact: true }).click()
  await expect(applied(page)).toHaveAttribute("data-prediction-id", first.prediction_id); await expect(map(page)).toHaveAttribute("data-selected-id", selectedBefore!)
  expect(await map(page).getAttribute("data-map-center")).toBe(viewBefore)
  expect(await canvas.evaluate(element => element === document.querySelector(".maplibregl-canvas"))).toBe(true)
  await setDate(page, "2019-01-03"); await expect(page.getByText("Pending changes", { exact: true })).toBeVisible()
  await expect(applied(page)).toHaveAttribute("data-applied-target", "2019-01-02")
  expect(events.requests.filter(request => request.method === "POST")).toHaveLength(posts)
  const leap = await run(page, "2020-02-29"); const leapRef = await referenceComparison(leap)
  await expect(page.getByRole("complementary", { name: `Intersection details ${rank30}` })).toHaveAttribute("data-target-date", "2020-02-29")
  await expect(page.locator(".map-attribution")).toContainText("OpenStreetMap contributors")
  await expect(page.locator(".map-attribution")).toContainText("OpenMapTiles"); await expect(page.locator(".map-attribution")).toContainText("City of Ottawa")
  const layouts = []; for (const [width, height] of [[1280,720],[1440,900],[1920,1080]] as const) layouts.push(await desktopLayout(page,width,height))
  expect(events.errors).toEqual([]); expect(events.consoleErrors).toEqual([])
  result.predictions = { references: [firstRef, leapRef], kValues: [20,5,50,20,10,100,20,5,50], noPostForK: true, noHistoryInferenceForK: true, cachedDetailsMs, keyboardRanking:true,searchByRoad:true,navigationPreserved: true, canvasPreserved: true, mapToListSelectedOutsideK: selected, layouts, ...events }
})

test("real details, all history windows, logit reconstruction, outcomes and applied CSV scopes", async ({ page }) => {
  await page.addInitScript(()=>{
    const stats={created:[] as string[],revoked:[] as string[]}; (window as Window & {__app06Csv?:typeof stats}).__app06Csv=stats
    const create=URL.createObjectURL.bind(URL); const revoke=URL.revokeObjectURL.bind(URL)
    URL.createObjectURL=value=>{const url=create(value);if(value instanceof Blob && value.type.startsWith("text/csv"))stats.created.push(url);return url}
    URL.revokeObjectURL=url=>{if(stats.created.includes(url))stats.revoked.push(url);revoke(url)}
  })
  const events = observe(page); await page.setViewportSize({ width: 1440, height: 900 }); await open(page)
  const prediction = await run(page, "2020-02-29"); const reference = await referenceComparison(prediction)
  const selected = prediction.ranking[0]!.intersection_id; const details = await selectRow(page, selected)
  expect(details.weather_date).toBe("2020-02-26"); expect(details.feature_values_are_imputed).toBe(false)
  const panel = page.getByRole("complementary", { name: `Intersection details ${selected}` })
  const histories = []; const historyBodies = new Map<number,Schemas["History"]>()
  await expect(panel.locator(".js-plotly-plot")).toBeVisible({ timeout: 30000 })
  for (const days of [7,90,365,30]) {
    const response = page.waitForResponse(response => new URL(response.url()).pathname.endsWith(`/${selected}/history`) && new URL(response.url()).searchParams.get("days") === String(days))
    await panel.getByRole("radiogroup", { name: "History window" }).getByRole("radio", { name: `${days}d`, exact: true }).click()
    const history = await (await response).json() as Schemas["History"]
    historyBodies.set(days,history)
    expect(history.points.every(point => point.target_date <= prediction.target_date)).toBe(true)
    expect(history.points.at(-1)?.score).toBe(prediction.ranking[0]!.score); expect(history.actual_end).toBe(prediction.target_date)
    expect(history.points.length).toBeLessThanOrEqual(days)
    histories.push({ days, actualStart: history.actual_start, actualEnd: history.actual_end, points: history.points.length, partial: history.partial_history })
    await expect(panel.locator(".history-range")).toContainText("2020")
  }
  for (const days of [7,90,365]) await panel.getByRole("radiogroup", { name: "History window" }).getByRole("radio", { name: `${days}d`, exact: true }).click()
  await expect(panel.locator(".history-plot")).toHaveAttribute("data-rendered-history",`${prediction.prediction_id}:${selected}:365`)
  const graph=await panel.locator(".js-plotly-plot").evaluate(element=>{const plot=element as HTMLElement & {data?:{x?:string[];y?:number[]}[]};return {x:plot.data?.[0]?.x,y:plot.data?.[0]?.y}})
  expect(graph.x).toEqual(historyBodies.get(365)!.points.map(point=>point.target_date)); expect(graph.y).toEqual(historyBodies.get(365)!.points.map(point=>point.score))
  for (const name of ["Collision history", "Traffic characteristics", "Weather conditions"]) await panel.getByRole("button", { name, exact: true }).click()
  await expect(panel.getByText(/days/).first()).toBeAttached()
  const explanationResponse = page.waitForResponse(response => new URL(response.url()).pathname.endsWith(`/${selected}/explanation`))
  await panel.getByRole("button", { name: "Model explanation", exact: true }).click()
  const explanation = await (await explanationResponse).json() as Schemas["Explanation"]
  expect(Math.abs(explanation.intercept + Object.values(explanation.groups).reduce((sum,value) => sum + value,0) - explanation.raw_logit)).toBeLessThan(1e-10)
  expect(explanation.calibrated_probability).toBe(prediction.ranking[0]!.calibrated_probability)
  await expect(panel.getByText("Actual raw logit")).toBeVisible()
  expect(events.requests.filter(request => request.path.endsWith("/outcomes"))).toHaveLength(0)
  const outcomesResponse = page.waitForResponse(response => new URL(response.url()).pathname.endsWith("/outcomes"))
  await page.getByRole("switch", { name: "Show observed outcomes" }).check()
  const outcomes = await (await outcomesResponse).json() as Schemas["Outcomes"]
  expect(outcomes.positive_ids).toEqual(reference.positive_ids)
  expect(outcomes.total_positives).toBe(reference.positive_ids.length)
  expect(outcomes.captured_positives).toBe(prediction.ranking.filter(row => row.selected_top_k && reference.positive_ids.includes(row.intersection_id)).length)
  expect(outcomes.missed_positives).toBe(outcomes.total_positives - outcomes.captured_positives)
  await expect(map(page)).toHaveAttribute("data-rendered-observed", String(outcomes.total_positives))
  const current = await (await page.request.get(`/api/v1/predictions/${prediction.prediction_id}?top_k=20`)).json() as Prediction
  expect(current.ranking).toEqual(prediction.ranking)
  const exports = []
  for (const scope of ["top-k","all","selected"] as const) {
    const rows = await csv(page,scope)
    expect(rows).toHaveLength(scope === "all" ? 666 : scope === "top-k" ? 20 : 1)
    expect(rows.every(row => row.target_date === "2020-02-29" && row.ranking_method === "model" && /^[0-9]{7}$/.test(row.intersection_id ?? "") && !("target" in row))).toBe(true)
    for (const row of rows) {
      const expected=prediction.ranking.find(item=>item.intersection_id===row.intersection_id)!
      expect(Number(row.score)).toBe(expected.score); expect(Number(row.daily_rank)).toBe(expected.daily_rank)
      expect(row.selected_top_k).toBe(expected.selected_top_k?"True":"False"); expect(row.prediction_date).toBe(prediction.prediction_date)
    }
    if (scope === "selected") expect(rows[0]?.intersection_id).toBe(selected)
    exports.push({ scope, rows: rows.length, outcomes: false })
  }
  const opted = await csv(page,"selected",true); expect(opted[0]).toHaveProperty("target"); expect(Number(opted[0]?.target)).toBe(reference.positive_ids.includes(selected) ? 1 : 0)
  await expect.poll(()=>page.evaluate(()=>{const stats=(window as Window & {__app06Csv?:{created:string[];revoked:string[]}}).__app06Csv;return stats?.created.length===4 && stats.revoked.length===4})).toBe(true)
  await page.screenshot({ path: join(evidence,"details-outcomes.png"),fullPage:true })
  expect(events.errors).toEqual([]); expect(events.consoleErrors).toEqual([])
  result.details = { selected, weatherDate: details.weather_date, trafficAgeUnit: "days", histories, rapidCachedHistoryRendering:true,reconstructionDifference: Math.abs(explanation.reconstructed_logit-explanation.raw_logit), outcomes, exports, csvScoresAndRanksMatch:true,blobUrlsCreatedAndRevoked:4,explicitExportOptIn: true, ...events }
})

/** Hold a real server response; the browser's fetch override below deliberately
 * ignores AbortSignal so generation guards, not the transport, must reject it. */
function hold() {
  let release!: () => void; let captured!: () => void; let delivered!: () => void
  const releasePromise = new Promise<void>(resolve => { release = resolve })
  const capturedPromise = new Promise<void>(resolve => { captured = resolve })
  const deliveredPromise = new Promise<void>(resolve => { delivered = resolve })
  return { release, captured: capturedPromise, delivered: deliveredPromise, handler: async (route: Route) => {
    const response: APIResponse = await route.fetch(); expect(response.status()).toBe(200)
    captured(); await releasePromise; await route.fulfill({ response }); delivered()
  } }
}
async function twoFrames(page: Page) { await page.evaluate(() => new Promise<void>(done => requestAnimationFrame(() => requestAnimationFrame(() => done())))) }

test("delayed real HTTP responses cannot overwrite newer prediction, K, selection or outcome state", async ({ page }) => {
  await page.addInitScript(() => { const native = window.fetch.bind(window); window.fetch = (input, init) => native(input, { ...init, signal: undefined }) })
  const events = observe(page); await page.setViewportSize({ width: 1440, height: 900 }); await open(page); await run(page,"2019-01-02")
  const predictionHold = hold()
  const postHandler = async (route: Route) => { if (route.request().method() === "POST" && (route.request().postDataJSON() as { target_date: string }).target_date === "2019-01-03") await predictionHold.handler(route); else await route.continue() }
  await page.route("**/api/v1/predictions",postHandler)
  await setDate(page,"2019-01-03"); await page.getByRole("button",{name:"Run prediction",exact:true}).click(); await predictionHold.captured
  const latest = await run(page,"2019-01-04"); predictionHold.release(); await predictionHold.delivered; await twoFrames(page)
  await expect(applied(page)).toHaveAttribute("data-applied-target","2019-01-04"); await page.unroute("**/api/v1/predictions",postHandler)
  const kHold = hold(); const kPattern = `**/predictions/${latest.prediction_id}/top-k?top_k=5`
  await page.route(kPattern,kHold.handler)
  await page.getByRole("radiogroup",{name:"TOP-K selection"}).getByRole("radio",{name:"5",exact:true}).click(); await kHold.captured
  await setK(page,50); kHold.release(); await kHold.delivered; await twoFrames(page)
  await expect(applied(page)).toHaveAttribute("data-applied-k","50"); await page.unroute(kPattern,kHold.handler)
  await page.getByRole("button",{name:"All intersections",exact:true}).click()
  const first = latest.ranking[0]!.intersection_id; const second = latest.ranking[1]!.intersection_id
  await selectRow(page,first)
  const explainHold = hold(); const explainPattern = `**/intersections/${first}/explanation`
  await page.route(explainPattern,explainHold.handler)
  const panel = page.getByRole("complementary",{name:`Intersection details ${first}`})
  await panel.getByRole("button",{name:"Model explanation",exact:true}).click(); await explainHold.captured
  const historyHold = hold(); const historyPattern = `**/intersections/${first}/history?days=365`
  await page.route(historyPattern,historyHold.handler)
  await panel.getByRole("radiogroup",{name:"History window"}).getByRole("radio",{name:"365d",exact:true}).click(); await historyHold.captured
  const rawDetailsBeforeK=events.requests.filter(request=>new RegExp(`/intersections/${first}$`).test(request.path)).length
  await setK(page,10)
  expect(events.requests.filter(request=>new RegExp(`/intersections/${first}$`).test(request.path))).toHaveLength(rawDetailsBeforeK)
  // A genuinely new selection still fetches raw details with the current K.
  // Hold that response, then select another ID to exercise the same stale guard.
  const delayedId=latest.ranking[2]!.intersection_id
  const detailHold = hold(); const detailPattern = `**/intersections/${delayedId}?top_k=10`
  await page.route(detailPattern,detailHold.handler)
  await page.locator(`.ranking-row[data-intersection="${delayedId}"]`).click(); await detailHold.captured
  await selectRow(page,second)
  const newPanel = page.getByRole("complementary",{name:`Intersection details ${second}`})
  await expect(newPanel.getByText("Actual raw logit")).toBeVisible()
  await expect(newPanel.locator(".history-plot")).toHaveAttribute("aria-label",new RegExp(second))
  for (const delayed of [explainHold,historyHold,detailHold]) delayed.release()
  await Promise.all([explainHold.delivered,historyHold.delivered,detailHold.delivered]); await twoFrames(page)
  await expect(newPanel).toBeVisible(); await expect(newPanel).toHaveAttribute("data-top-k","10")
  await expect(map(page)).toHaveAttribute("data-selected-id",second)
  const outcomesHold = hold(); const outcomesPattern = `**/predictions/${latest.prediction_id}/outcomes?top_k=10`
  await page.route(outcomesPattern,outcomesHold.handler)
  const outcomesSwitch = page.getByRole("switch",{name:"Show observed outcomes"})
  await outcomesSwitch.check(); await outcomesHold.captured; await outcomesSwitch.uncheck()
  await expect(page.locator(".outcomes-summary")).toHaveCount(0)
  await setK(page,50); await outcomesSwitch.check(); await expect(page.locator(".outcomes-summary")).toHaveAttribute("data-top-k","50")
  outcomesHold.release(); await outcomesHold.delivered; await twoFrames(page)
  await expect(page.locator(".outcomes-summary")).toHaveAttribute("data-top-k","50")
  expect(events.errors).toEqual([]); expect(events.consoleErrors).toEqual([])
  result.races = { prediction:true,topK:true,details:true,history:true,explanation:true,outcomes:true,transportIgnoredAbort:true,allDelayedBodiesFromRealServer:true,...events }
})

test("blocked basemap keeps real local points, baseline, selection and export; real edge days remain honest", async ({ page }) => {
  await page.route("https://tiles.openfreemap.org/**", route => route.abort("failed"))
  const events = observe(page); await page.setViewportSize({width:1440,height:900}); await open(page,true,false)
  await expect(page.getByText("Basemap unavailable · local WGS84 points remain available")).toBeVisible()
  await page.getByRole("combobox",{name:"Ranking method"}).click(); await page.getByRole("option",{name:"Historical Baseline · 365d"}).click()
  const baseline = await run(page,"2019-01-02")
  expect(baseline.score_kind).toBe("count"); expect(baseline.model_version).toBeNull()
  expect(baseline.ranking.every(row => row.score === row.historical_count && row.calibrated_probability === null)).toBe(true)
  const selected = baseline.ranking[0]!.intersection_id
  const baselineHistoryResponse=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith(`/${selected}/history`))
  await selectRow(page,selected)
  const baselineHistory=await (await baselineHistoryResponse).json() as Schemas["History"]
  expect(baselineHistory.score_kind).toBe("count"); expect(baselineHistory.points.at(-1)?.score).toBe(baseline.ranking[0]!.historical_count)
  const panel = page.getByRole("complementary",{name:`Intersection details ${selected}`})
  await expect(panel.getByText("Collisions during previous 365 days")).toBeVisible()
  await expect(panel.getByRole("button",{name:"Model explanation",exact:true})).toHaveCount(0)
  expect(events.requests.filter(request => request.path.endsWith("/explanation"))).toHaveLength(0)
  const rows = await csv(page,"top-k"); expect(rows).toHaveLength(20); expect(rows.every(row => row.ranking_method === "historical" && row.score_kind === "count")).toBe(true)
  await expect(map(page)).toHaveAttribute("data-point-count","666"); await expect.poll(async()=>Number(await map(page).getAttribute("data-visible-count"))).toBeGreaterThan(0)
  await page.getByRole("button",{name:"Zoom in",exact:true}).click(); await page.getByRole("button",{name:"Reset map view",exact:true}).click()
  await page.getByRole("button",{name:"Toggle map fullscreen"}).click(); await expect.poll(()=>page.evaluate(()=>!!document.fullscreenElement)).toBe(true)
  await page.evaluate(()=>document.exitFullscreen()); await page.getByRole("button",{name:"Fit all intersections"}).click()
  await page.getByRole("combobox",{name:"Ranking method"}).click(); await page.getByRole("option",{name:"Ottawa V2 · Calibrated LR"}).click()
  const modelAgain=await run(page,"2019-01-02"); expect(modelAgain.score_kind).toBe("probability"); await referenceComparison(modelAgain)
  await expect(panel.getByText("Estimated next-day risk")).toBeVisible()
  const edges = specialDays(); const checks=[]
  for (const edge of edges) {
    if (edge.no_positive) {
      await run(page,edge.no_positive)
      await page.getByRole("switch",{name:"Show observed outcomes"}).check(); await expect(page.locator(".outcomes-summary")).toContainText("Recall N/A")
      await expect(page.locator(".outcomes-summary")).toContainText("intersection-days: 0")
      await page.getByRole("switch",{name:"Show observed outcomes"}).uncheck()
    }
    if (edge.missing_weather) {
      const prediction = await run(page,edge.missing_weather); await page.getByRole("button",{name:"TOP-K",exact:true}).click()
      const row = prediction.ranking[0]!.intersection_id; const details=await selectRow(page,row)
      expect(details.weather.weather_missing).toBe(1)
      const card = page.getByRole("complementary",{name:`Intersection details ${row}`})
      await card.getByRole("button",{name:"Weather conditions",exact:true}).click()
      expect(Object.values(details.weather).some(value=>value===null)).toBe(true)
      await expect(card).toContainText("N/A")
    }
    checks.push(edge)
  }
  await page.screenshot({path:join(evidence,"basemap-blocked.png"),fullPage:true})
  expect(events.errors).toEqual([])
  expect(events.consoleErrors.every(error=>error.url.startsWith("https://tiles.openfreemap.org/") && error.text.includes("Failed to load resource"))).toBe(true)
  result.fallback = { localPoints:666,baselineWithoutProbabilities:true,baselineToModelRestored:true,exportRows:rows.length,fullscreen:true,edgeDays:checks,expectedBlockedBasemapErrors:events.consoleErrors.length,...events }
})

test("owned backend outage recovers through Retry and explicitly invalidates the old prediction ID", async ({ page }) => {
  const events=observe(page); await page.setViewportSize({width:1440,height:900}); await open(page); const old=await run(page,"2019-01-02")
  const origin=await page.evaluate(()=>performance.timeOrigin)
  await services.stopBackend(); await expect(page.getByRole("button",{name:"View readiness: Backend unavailable"})).toBeVisible({timeout:15000})
  await services.startBackend()
  const recoveredStatus=page.waitForResponse(response=>new URL(response.url()).pathname==="/api/v1/status" && response.status()===200,{timeout:30000})
  await page.getByRole("button",{name:"Retry",exact:true}).click(); await (await recoveredStatus).finished()
  await expect(page.getByText("Prediction identity expired",{exact:true})).toBeVisible()
  await expect(applied(page)).toHaveAttribute("data-prediction-id",old.prediction_id)
  await expect(page.getByRole("button",{name:"Export CSV",exact:true})).toBeDisabled()
  const response=page.waitForResponse(response=>response.request().method()==="POST" && new URL(response.url()).pathname==="/api/v1/predictions")
  await page.getByRole("button",{name:"Reapply prediction",exact:true}).click()
  const reapplied=await (await response).json() as Prediction
  expect(reapplied.prediction_id).not.toBe(old.prediction_id); expect(reapplied.ranking).toEqual(old.ranking)
  await expect(applied(page)).toHaveAttribute("data-prediction-id",reapplied.prediction_id)
  expect(await page.evaluate(()=>performance.timeOrigin)).toBe(origin); expect(events.errors).toEqual([])
  expect(events.consoleErrors.every(error=> {
    const url=new URL(error.url)
    if(url.origin!==uiOrigin) return false
    // Vite reports 502; an actually stopped same-origin production listener
    // reports connection refused. Only the deliberately exercised resources
    // may fail, and the recovered stale applied ID must still return 404.
    return (url.pathname==="/health" && (error.text.includes("502") || error.text.includes("net::ERR_CONNECTION_REFUSED"))) || (url.pathname.startsWith("/api/v1/predictions/") && error.text.includes("404"))
  })).toBe(true)
  result.recovery={withoutReload:true,oldIdentityRejected:true,explicitReapply:true,identicalRankingAfterReapply:true,...events}
})

test("isolated canonical/generated layouts: missing geography, baseline without model and generated-copy inference", async ({ browser }) => {
  const checks=[]
  for (const variant of ["no-geography","no-model","generated"] as const) {
    await services.stopBackend(); const fixture=preparedCheckout(variant==="generated"?"generated":"canonical",variant!=="no-geography")
    if (variant==="no-model") unlinkSync(join(fixture,"artifacts/ottawa/ottawa_v2_lr_01.joblib"))
    await services.startBackend(fixture)
    const context=await browser.newContext({viewport:{width:1440,height:900}}); const page=await context.newPage(); const events=observe(page)
    await page.route("https://tiles.openfreemap.org/**",route=>route.abort("failed"))
    await liveBasemap(page)
    const initialStatus=page.waitForResponse(response=>new URL(response.url()).pathname==="/api/v1/status" && response.status()===200,{timeout:30000})
    await page.goto(uiOrigin); await (await initialStatus).finished()
    if (variant==="no-model") {
      await expect(page.getByRole("button",{name:"View readiness: Model unavailable"})).toBeVisible()
      await expect(page.getByRole("button",{name:"Run prediction",exact:true})).toBeDisabled()
      await page.getByRole("combobox",{name:"Ranking method"}).click(); await page.getByRole("option",{name:"Historical Baseline · 365d"}).click()
    }
    await expect(page.getByRole("button",{name:"Run prediction",exact:true})).toBeEnabled()
    if (variant==="no-geography") await expect(page.getByRole("heading",{name:"Geography unavailable",exact:true})).toBeVisible()
    const prediction=await run(page,"2019-01-02")
    const comparisons=[]
    if (variant!=="no-model") comparisons.push(await referenceComparison(prediction))
    else { expect(prediction.score_kind).toBe("count"); const status=await (await page.request.get("/api/v1/status")).json(); expect(status.model_load_state).toBe("UNAVAILABLE"); expect(status.readiness.model_artifact.status).toBe("MISSING") }
    const id=prediction.ranking[0]!.intersection_id; const details=await selectRow(page,id)
    if (variant==="no-geography") {
      expect(details.geographic_available).toBe(false); expect(await csv(page,"all")).toHaveLength(666)
      const path=join(fixture,"data/processed/ottawa/ottawa_test_2019.csv"); const original=readFileSync(path)
      try {
        writeFileSync(path,Buffer.concat([original,Buffer.from("\n")]))
        const conflict=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith("/top-k"))
        await page.getByRole("radiogroup",{name:"TOP-K selection"}).getByRole("radio",{name:"5",exact:true}).click()
        expect((await conflict).status()).toBe(409); await expect(page.getByText("Prediction identity expired",{exact:true})).toBeVisible()
      } finally { writeFileSync(path,original) }
    }
    if (variant==="generated") { const leap=await run(page,"2020-02-29"); comparisons.push(await referenceComparison(leap)); expect(readFileSync(join(fixture,".runtime/preparation/generated/ottawa/ottawa_stress_2020.csv")).length).toBeGreaterThan(1000) }
    expect(events.errors).toEqual([])
    expect(events.consoleErrors.every(error=>error.url.startsWith("https://tiles.openfreemap.org/") && error.text.includes("Failed to load resource") || variant==="no-geography" && (error.text.includes("503") || error.text.includes("409")))).toBe(true)
    checks.push({variant,rows:prediction.ranking.length,scoreKind:prediction.score_kind,geographicAvailable:details.geographic_available,referenceComparisons:comparisons,...events})
    await page.screenshot({path:join(evidence,`layout-${variant}.png`),fullPage:true}); await context.close()
  }
  result.isolatedLayouts=checks
})
