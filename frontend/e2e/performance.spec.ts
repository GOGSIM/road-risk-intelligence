import { test, expect } from "@playwright/test"
import { writeFileSync } from "node:fs"
import { join } from "node:path"
import { Services, evidence } from "./services"
import { referenceComparison } from "./references"
import type { Schemas } from "../src/api/types"
import { timings, applied, open, run, selectRow, setK, clickRealMapPoint } from "./explorer-helpers"
type Prediction = Schemas["Prediction"]
// Functional tests retain traces; this separate worker measures warm idle UI.
test.use({ trace: "off" })
const services = new Services()
let performanceResults: Record<string, unknown> = {}
test.beforeAll(async () => { await services.startBackend(); await services.startVite() })
test.afterAll(async () => { await services.close(); writeFileSync(join(evidence, "performance-evidence.json"), JSON.stringify({ ...performanceResults, timings }, null, 2)) })

  test("warm inference, all-row TOP-K, cached details and map response",async({page})=>{
    await page.setViewportSize({width:1440,height:900}); await open(page)
    await run(page,"2019-01-02")
    await expect(page.getByRole("button",{name:"View readiness: Model loaded"})).toBeVisible()
    await page.getByRole("button",{name:"All intersections",exact:true}).click()
    const first=await (await page.request.get(`/api/v1/predictions/${await applied(page).getAttribute("data-prediction-id")}?top_k=20`)).json() as Prediction
    await selectRow(page,first.ranking[0]!.intersection_id)
    await expect(page.locator(".history-plot")).toHaveAttribute("aria-busy","false")
    // Let cold extended-history reads and normal basemap resources finish.
    await expect(page.locator(".map-warning")).toHaveCount(0,{timeout:30000})
    const warm=await run(page,"2019-01-03")
    const warmInferenceMs=timings.inference.at(-1)!
    await expect(page.getByRole("button",{name:"View readiness: Model loaded"})).toBeVisible()
    await selectRow(page,warm.ranking[0]!.intersection_id)
    await expect(page.locator(".history-plot")).toHaveAttribute("aria-busy","false")
    await selectRow(page,warm.ranking[1]!.intersection_id)
    await expect(page.locator(".history-plot")).toHaveAttribute("aria-busy","false")
    const kStart=timings.k_ui.length
    for(const k of [5,50,20,100,10,20]) await setK(page,k)
    await selectRow(page,warm.ranking[0]!.intersection_id)
    const cachedDetailsMs=timings.details_ui.at(-1)!
    await clickRealMapPoint(page,warm)
    const mapResponseMs=timings.map_selection.at(-1)!
    const kUi=timings.k_ui.slice(kStart); const kHttp=timings.k_http.slice(kStart)
    expect(warmInferenceMs).toBeLessThanOrEqual(2000); expect(cachedDetailsMs).toBeLessThanOrEqual(200)
    performanceResults={basemapMode:process.env.ROAD_RISK_BASEMAP_TEST_MODE??"live",conditions:`Windows AMD64, 1440x900, ${process.env.ROAD_RISK_BASEMAP_TEST_MODE === "fixture" ? "neutral fixture (not live basemap)" : "real Positron basemap"}, all 666 ranking rows, warm datasets/model/extended history, no concurrent training, trace off`,warmInferenceMs,kUiMs:kUi,kHttpMs:kHttp,cachedDetailsMs,mapResponseMs,kTargetMet:kUi.every(value=>value<=200),reference:await referenceComparison(warm)}
  })
