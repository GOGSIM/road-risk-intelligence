import { test, expect } from "@playwright/test"
import { copyFileSync, unlinkSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import { Services, evidence, emptyCheckout, preparedCheckout, root } from "./services"
import { assertCurveInputs, assertKpi, graph, layout, observeLab, period, section, sourceReports } from "./lab-helpers"
import { applied, csv, map, open, run, selectRow, setK } from "./explorer-helpers"

test.describe.configure({ mode: "serial" })
const services = new Services(), result: Record<string, unknown> = {}
let sources: ReturnType<typeof sourceReports>
test.beforeAll(async () => { sources = sourceReports(); await services.startBackend(); await services.startVite() })
test.afterAll(async () => { await services.close(); writeFileSync(join(evidence, "model-lab-evidence.json"), JSON.stringify(result, null, 2)) })

test("verified 2018/2019/2020 KPI, comparisons and both probability kinds use exact scientific curve inputs", async ({ page }) => {
  test.setTimeout(240000)
  await page.setViewportSize({ width: 1440, height: 900 }); const events = observeLab(page)
  await events.ready; await page.goto("/#model-lab/overview")
  const checked = []
  for (const year of [2019, 2020, 2018] as const) {
    if (year !== 2019) await period(page, year)
    await assertKpi(page, year, sources["final/final_model_scorecard.csv"]!)
    await graph(page, "pr", year, "calibrated"); await events.settled()
    const value = events.curves.filter(row => row.value.period === year && row.value.probability_kind === "calibrated").at(-1)!.value
    checked.push(await assertCurveInputs(page, "pr", value), await assertCurveInputs(page, "calibration", value))
    const expected = sources[year === 2018 ? "final/final_development_model_comparison.csv" : year === 2019 ? "final_test_metrics_2019.csv" : "stress_test_metrics_2020.csv"]!.rows
    const comparison = page.getByRole("table", { name: "Model comparison", exact: true })
    await expect(comparison.locator("tbody tr")).toHaveCount(expected.length)
    expect(await comparison.locator("tbody td:first-child").allTextContents()).toEqual(expected.map(row => String(row.model)))
    for (let i = 0; i < expected.length; i++) expect(await comparison.locator("tbody tr").nth(i).locator("td").nth(1).textContent()).toBe(Number(expected[i]!.average_precision).toFixed(4))
    if (year !== 2018) expect((await comparison.textContent())!).not.toMatch(/RandomForest|DecisionTree|HistGradientBoosting|XGBoost/)
  }
  await section(page, "Calibration")
  const probabilities = []
  for (const year of [2018, 2019, 2020] as const) {
    await period(page, year)
    for (const kind of ["calibrated", "raw"] as const) {
      await page.getByRole("radiogroup", { name: "Probability output" }).getByRole("radio", { name: kind === "raw" ? "Raw" : "Calibrated", exact: true }).click()
      await graph(page, "calibration", year, kind); await events.settled()
      const current = events.curves.filter(row => row.value.period === year && row.value.probability_kind === kind).at(-1)!.value
      checked.push(await assertCurveInputs(page, "calibration", current))
      expect(current.binning_column).toBe(year === 2018 ? "raw_logit" : "calibrated_probability")
      const rows = sources[year === 2018 ? "calibration_metrics_2018.csv" : year === 2019 ? "final_test_metrics_2019.csv" : "stress_test_metrics_2020.csv"]!.rows
      const expected = rows.find(row => row.model === `LogisticRegression_${kind === "raw" ? "Raw" : "Calibrated"}`)!
      const metrics = page.getByRole("table", { name: "Probability metrics", exact: true })
      await expect(metrics.locator("tbody tr")).toHaveCount(1)
      expect(await metrics.locator("tbody td").nth(1).textContent()).toBe(Number(expected.brier_score).toFixed(4))
      expect(await metrics.locator("tbody td").nth(2).textContent()).toBe(Number(expected.log_loss).toFixed(4))
      if (kind === "raw") { expect(await metrics.locator("tbody td").nth(5).textContent()).toBe("N/A"); expect(await metrics.locator("tbody td").nth(6).textContent()).toBe("N/A") }
      probabilities.push({ period: year, kind, brier: expected.brier_score, logLoss: expected.log_loss, bins: current.binning_column })
    }
  }
  const drift = page.getByRole("table", { name: "Temporal calibration drift", exact: true })
  expect(Number(await drift.locator("tbody tr").nth(1).locator("td").last().getAttribute("data-value"))).toBe(sources["temporal_calibration_bias.csv"]!.rows[1]!.expected_to_observed_ratio)
  const layouts = []
  await section(page, "Overview"); await period(page, 2019); await graph(page, "pr", 2019, "calibrated")
  const leading = page.getByRole("img", { name: "Signed transformed model coefficients", exact: true })
  await expect(leading).toHaveAttribute("aria-busy", "false")
  await expect(leading.locator(".barlayer .point path")).toHaveCount(8)
  const leadingAxes = await leading.evaluate(node => ({ xaxis: { type: (node as HTMLElement & { _fullLayout: { xaxis: { type: string } } })._fullLayout.xaxis.type }, yaxis: { type: (node as HTMLElement & { _fullLayout: { yaxis: { type: string } } })._fullLayout.yaxis.type } }))
  expect(leadingAxes.xaxis.type).toBe("linear"); expect(leadingAxes.yaxis.type).toBe("category")
  for (const [width, height] of [[1280,720],[1440,900],[1920,1080]] as const) {
    await page.setViewportSize({ width, height }); layouts.push(await layout(page))
    await page.screenshot({ path: join(evidence, `lab-overview-${width}x${height}.png`), fullPage: true })
  }
  expect(events.errors).toEqual([]); expect(events.consoleErrors).toEqual([])
  expect(events.requests.every(request => request.method === "GET")).toBe(true)
  expect(events.requests.some(request => /predictions|training|jobs/.test(request.path))).toBe(false)
  result.periodsAndKinds = { checked, probabilities, layouts, requests: events.requests, errors: events.errors, consoleErrors: events.consoleErrors, apiCurves: events.curves.map(({ value, ...record }) => ({ ...record, period: value.period, kind: value.probability_kind, fingerprint: value.fingerprint })) }
})

test("all original features, transformed coefficients, contributions, archive, CV, every K and every diagnostic dimension remain read-only", async ({ page }) => {
  test.setTimeout(240000)
  const events = observeLab(page); await events.ready; await page.goto("/#model-lab/features")
  const registry = page.getByRole("table", { name: "Original feature registry", exact: true })
  await expect(registry.locator("tbody tr")).toHaveCount(20)
  expect(await registry.locator("tbody tr td:nth-child(2)").allTextContents()).toEqual(sources["provenance/final_feature_registry.csv"]!.rows.map(row => row.feature_name))
  const registryCells = await registry.locator("tbody tr").evaluateAll(rows => rows.map(row => [...row.querySelectorAll("td")].map(cell => ({ raw: cell.getAttribute("data-value"), display: cell.textContent }))))
  const registryKeys = ["feature_position", "feature_name", "feature_group", "description", "unit", "feature_type", "preprocessing", "temporal_availability_rule", "training_missing_values", "training_missing_fraction", "test_missing_fraction", "stress_missing_fraction"]
  sources["provenance/final_feature_registry.csv"]!.rows.forEach((row, i) => registryKeys.forEach((key, j) => { expect(registryCells[i]![j]!.raw).toBe(String(row[key])); if (key.endsWith("_fraction")) expect(registryCells[i]![j]!.display).toBe(`${(Number(row[key]) * 100).toFixed(2)}%`) }))
  const coeff = page.getByRole("table", { name: "Transformed coefficients", exact: true })
  const expectedCoefficients = sources["error_analysis/final_model_coefficients.csv"]!.rows
  await expect(coeff.locator("tbody tr")).toHaveCount(37)
  for (let i = 0; i < 37; i++) {
    const cells = coeff.locator("tbody tr").nth(i).locator("td")
    expect(await cells.first().textContent()).toBe(expectedCoefficients[i]!.transformed_feature)
    for (const [column, name] of [[4,"coefficient"],[5,"calibrated_coefficient"],[6,"raw_odds_ratio"],[7,"calibrated_odds_ratio"]] as const) expect(await cells.nth(column).textContent()).toBe(Number(expectedCoefficients[i]![name]).toFixed(4))
  }
  const signed = page.getByRole("img", { name: "Signed transformed model coefficients", exact: true }); await expect(signed).toHaveAttribute("aria-busy", "false")
  expect(await signed.evaluate(node => (node as HTMLElement & { data: { x: number[] }[] }).data[0]!.x)).toEqual([...expectedCoefficients].reverse().map(row => row.coefficient))
  await page.getByRole("combobox", { name: "Coefficient direction" }).click(); await page.getByRole("option", { name: "Negative", exact: true }).click()
  await expect(coeff.locator("tbody tr")).toHaveCount(expectedCoefficients.filter(row => Number(row.coefficient) < 0).length)
  await page.getByRole("combobox", { name: "Coefficient group" }).click(); await page.getByRole("option", { name: "Weather", exact: true }).click()
  await expect(coeff.locator("tbody tr")).toHaveCount(expectedCoefficients.filter(row => Number(row.coefficient) < 0 && row.feature_group === "Weather").length)
  await page.getByRole("combobox", { name: "Coefficient direction" }).click(); await page.getByRole("option", { name: "Positive", exact: true }).click()
  await expect(coeff.locator("tbody tr")).toHaveCount(expectedCoefficients.filter(row => Number(row.coefficient) > 0 && row.feature_group === "Weather").length)
  const contributions = []
  for (const year of [2019, 2020] as const) {
    await period(page, year); const report = page.getByRole("table", { name: "Feature group contributions", exact: true })
    await expect(report.locator("tbody tr")).toHaveCount(4)
    const expected = sources["error_analysis/final_model_feature_group_contributions.csv"]!.rows.filter(row => row.year === year)
    expect(await report.locator("tbody td:nth-child(2)").allTextContents()).toEqual(expected.map(row => Number(row.mean_contribution).toFixed(4)))
    contributions.push({ period: year, rows: 4, exact: true })
  }
  await section(page, "Experiments"); await expect(page.getByRole("table", { name: "Official research archive", exact: true }).locator("tbody tr")).toHaveCount(sources["final/experiment_archive.csv"]!.rows.length)
  expect(await page.getByRole("table", { name: "Official research archive", exact: true }).locator("tbody tr").first().locator("td").last().textContent()).toBe("N/A")
  await section(page, "Validation"); await period(page, 2019); await graph(page, "roc", 2019, "calibrated"); await events.settled()
  const value = events.curves.filter(row => row.value.period === 2019 && row.value.probability_kind === "calibrated").at(-1)!.value
  const roc = await assertCurveInputs(page, "roc", value)
  await expect(page.getByRole("table", { name: "Temporal protocol", exact: true }).locator("tbody tr")).toHaveCount(5)
  await expect(page.getByRole("table", { name: "Expanding window folds", exact: true }).locator("tbody tr")).toHaveCount(3)
  for (const name of ["logistic", "decision_tree", "random_forest", "gradient_boosting"]) {
    await page.getByText(`${name}_extended_cv.csv · saved CV results`, { exact: true }).click()
    const report = page.getByRole("table", { name: `${name}_extended_cv.csv`, exact: true })
    await expect(report.locator("tbody tr")).toHaveCount(sources[`${name}_extended_cv.csv`]!.rows.length)
    const cvValues = await report.locator("tbody tr").evaluateAll(rows => rows.map(row => [...row.querySelectorAll("td")].map(cell => cell.getAttribute("data-value"))))
    sources[`${name}_extended_cv.csv`]!.rows.forEach((row, i) => ["fold_1_ap", "fold_2_ap", "fold_3_ap", "mean_validation_ap", "std_validation_ap", "mean_roc_auc"].forEach((key, j) => expect(cvValues[i]![j + 2]).toBe(row[key] == null ? "" : String(row[key]))))
  }
  const topChecks = [], sliceChecks = []
  const dimensions = [["month","Month"],["season","Season"],["weekday","Day of Week"],["temperature","Temperature"],["precipitation","Precipitation"],["snowfall","Snowfall"],["traffic_volume","Traffic Volume"],["truck_percentage","Truck Percentage"],["recent_history","Recent Collision History"],["historical_risk","Historical Risk"],["selection_concentration","Intersection Selection Concentration"],["weather_completeness","Weather Completeness"]] as const
  for (const year of [2018, 2019, 2020] as const) {
    await period(page, year)
    const api = await (await page.request.get(`/api/v1/evaluation/top-k?period=${year}`)).json() as import("../src/api/types").Schemas["TopKEvaluation"]
    const first = events.requests.filter(request => request.path.endsWith("/curves")).length
    for (const k of [5,10,20,50,100]) {
      await page.getByRole("radiogroup", { name: "Evaluation TOP-K" }).getByRole("radio", { name: String(k), exact: true }).click()
      const expected = api.results.filter(row => row.top_k === k)
      const report = page.getByRole("table", { name: "TOP-K evaluation", exact: true }); await expect(report.locator("tbody tr")).toHaveCount(2)
      for (let i = 0; i < 2; i++) expect(Number(await report.locator("tbody tr").nth(i).locator("td").nth(2).getAttribute("data-value"))).toBe(expected[i]!.captured_positives)
      const topValues = await report.locator("tbody tr").evaluateAll(rows => rows.map(row => [...row.querySelectorAll("td")].map(cell => cell.getAttribute("data-value"))))
      expected.forEach((row, i) => ["coverage", "captured_positives", "missed_positives", "precision_at_k", "micro_recall_at_k", "macro_recall_at_k", "precision_lift"].forEach((key, j) => expect(topValues[i]![j + 1]).toBe(row[key] == null ? "" : String(row[key]))))
      const random = page.getByRole("table", { name: "Theoretical random expectation", exact: true })
      expect(Number(await random.locator("tbody td").nth(3).getAttribute("data-value"))).toBe(api.theoretical_random_expectation.find(row => row.top_k === k)!.expected_recall)
      await expect(page.getByRole("heading", { name: "Fixed TOP-20 Analysis", exact: true })).toBeVisible()
      topChecks.push({ period: year, k, models: 2, exact: true })
    }
    expect(events.requests.filter(request => request.path.endsWith("/curves"))).toHaveLength(first)
    if (year === 2018) continue
    for (const [key,label] of dimensions) {
      await page.getByRole("combobox", { name: "Diagnostic dimension" }).click(); await page.getByRole("option", { name: label, exact: true }).click()
      const response = await page.request.get(`/api/v1/evaluation/errors?period=${year}&dimension=${key}`)
      const data = await response.json() as import("../src/api/types").Schemas["ErrorAnalysis"]
      const report = page.getByRole("table", { name: "Fixed TOP-20 diagnostic slices", exact: true })
      await expect(report.locator("tbody tr")).toHaveCount(data.slices.length)
      expect(await report.locator("tbody td:first-child").allTextContents()).toEqual(data.slices.map(row => row.segment))
      const headers = await report.locator("thead th").allTextContents()
      const cells = await report.locator("tbody tr").evaluateAll(rows => rows.map(row => [...row.querySelectorAll("td")].map(cell => cell.getAttribute("data-value"))))
      data.slices.forEach((slice, i) => {
        expect(cells[i]![2]).toBe(slice.observations == null ? "" : String(slice.observations))
        Object.entries(slice.metrics).filter(([key]) => key !== "observations").forEach(([key, value]) => { const column = headers.indexOf(key.replaceAll("_", " ")); expect(column).toBeGreaterThanOrEqual(0); expect(cells[i]![column]).toBe(value == null ? "" : String(value)) })
      })
      sliceChecks.push({ period: year, dimension: key, rows: data.slices.length, evaluationK: 20, source: data.slices[0]?.source })
    }
  }
  const layouts = []
  for (const name of ["Features", "Calibration", "Validation"]) {
    await section(page, name)
    for (const [width,height] of [[1280,720],[1440,900],[1920,1080]] as const) { await page.setViewportSize({ width,height }); layouts.push({ section: name,...await layout(page) }); await page.screenshot({ path: join(evidence, `lab-${name.toLowerCase()}-${width}x${height}.png`),fullPage:true }) }
  }
  const nav = page.getByRole("navigation", { name: "Model Lab sections" }).getByRole("link", { name: "Features", exact: true }); await nav.focus(); await page.keyboard.press("Enter"); await expect(nav).toHaveAttribute("aria-current","page")
  expect(events.errors).toEqual([]); expect(events.consoleErrors).toEqual([]); expect(events.requests.every(request => request.method === "GET")).toBe(true)
  result.featuresValidationArchive = { originalFeatures:20, transformedCoefficients:37, exactCoefficients:true, archiveRecords:310, contributions, roc,topChecks,sliceChecks,layouts,requests:events.requests,errors:events.errors,consoleErrors:events.consoleErrors }
})

test("missing curves and report fixtures preserve KPI; generated data supplies genuine computed curves without saved references", async ({ browser }) => {
  test.setTimeout(180000); await services.stopBackend()
  const checkout = emptyCheckout(), coeffPath = "reports/ottawa/error_analysis/final_model_coefficients.csv"
  unlinkSync(join(checkout, "artifacts/ottawa/ottawa_v2_lr_01.joblib")); unlinkSync(join(checkout, coeffPath)); await services.startBackend(checkout)
  const context = await browser.newContext(), page = await context.newPage(), events = observeLab(page)
  await events.ready; await page.goto("http://127.0.0.1:5173/#model-lab/overview"); await assertKpi(page,2019,sources["final/final_model_scorecard.csv"]!)
  await expect(page.getByRole("heading",{name:"Curves unavailable",exact:true})).toBeVisible()
  await expect(page.getByRole("heading",{name:"Coefficients unavailable",exact:true})).toBeVisible()
  await expect(page.getByText("Artifact not verified",{exact:true})).toBeVisible()
  const state = await (await page.request.get("/api/v1/status")).json(); expect(state.model_load_state).toBe("UNAVAILABLE")
  copyFileSync(join(root,coeffPath),join(checkout,coeffPath)); await page.getByRole("button",{name:"Retry coefficients",exact:true}).click()
  await expect(page.getByRole("img",{name:"Signed transformed model coefficients",exact:true})).toHaveAttribute("aria-busy","false")
  await page.screenshot({path:join(evidence,"lab-kpi-without-curves-or-model.png"),fullPage:true}); expect(events.errors).toEqual([])
  expect(events.consoleErrors.every(error=>error.text.includes("503"))).toBe(true)
  await context.close(); await services.stopBackend()
  const generated = preparedCheckout("generated"); await services.startBackend(generated)
  const next = await browser.newContext(), fresh = await next.newPage(), fallback = observeLab(fresh)
  await fallback.ready; await fresh.goto("http://127.0.0.1:5173/#model-lab/overview"); await assertKpi(fresh,2019,sources["final/final_model_scorecard.csv"]!); await graph(fresh,"pr",2019,"calibrated"); await fallback.settled()
  const curves = fallback.curves.at(-1)!.value; expect(curves.provenance).toBe("inference_on_verified_prepared_features")
  const exact = await assertCurveInputs(fresh,"pr",curves)
  await fresh.screenshot({path:join(evidence,"lab-generated-curves.png"),fullPage:true}); expect(fallback.errors).toEqual([]); expect(fallback.consoleErrors).toEqual([])
  const origin=await fresh.evaluate(()=>performance.timeOrigin)
  await services.stopBackend();await expect(fresh.getByRole("button",{name:"View readiness: Backend unavailable",exact:true})).toBeVisible({timeout:12000})
  await services.startBackend(generated);await fresh.getByRole("button",{name:"Retry",exact:true}).click()
  await assertKpi(fresh,2019,sources["final/final_model_scorecard.csv"]!);await graph(fresh,"pr",2019,"calibrated")
  expect(await fresh.evaluate(()=>performance.timeOrigin)).toBe(origin)
  result.missingAndGenerated = { kpiWithoutDatasetsAndArtifact:true,missingReportRetry:true,expectedUnavailableCurves:true,computedCurve:exact,recoveryWithoutReload:true,requests:events.requests,generatedRequests:fallback.requests }
  await next.close()
})

test("Risk Explorer retains applied ID, selection, K, actual map camera and outcomes through completed Model Lab analytics; CSV uses applied replay",async({page})=>{
  // The preceding isolated test owns a generated-layout server; restore the
  // original verified workspace for this complete cross-workspace scenario.
  await services.stopBackend();await services.startBackend()
  const events=observeLab(page);await events.ready;await page.setViewportSize({width:1440,height:900});await open(page)
  expect(events.requests.some(request=>request.path.startsWith("/api/v1/evaluation"))).toBe(false)
  const prediction=await run(page,"2020-02-29");await setK(page,50)
  const id=prediction.ranking[0]!.intersection_id;await selectRow(page,id)
  await page.getByRole("switch",{name:"Show observed outcomes",exact:true}).click()
  await expect(page.getByLabel("Observed outcome summary",{exact:true})).toHaveAttribute("data-top-k","50")
  const camera={center:await map(page).getAttribute("data-map-center"),zoom:await map(page).getAttribute("data-map-zoom")},canvas=await page.locator(".maplibregl-canvas").elementHandle()
  const posts=events.requests.filter(request=>request.method==="POST").length
  await page.getByRole("link",{name:"Model Lab",exact:true}).click();await assertKpi(page,2019,sources["final/final_model_scorecard.csv"]!);await graph(page,"pr",2019,"calibrated")
  await period(page,2018);await graph(page,"pr",2018,"calibrated")
  await page.getByRole("link",{name:"Risk Explorer",exact:true}).click()
  await expect(applied(page)).toHaveAttribute("data-prediction-id",prediction.prediction_id);await expect(applied(page)).toHaveAttribute("data-applied-target","2020-02-29");await expect(applied(page)).toHaveAttribute("data-applied-k","50")
  await expect(page.getByRole("switch",{name:"Show observed outcomes",exact:true})).toBeChecked();await expect(page.getByLabel("Observed outcome summary",{exact:true})).toHaveAttribute("data-top-k","50")
  expect(await map(page).getAttribute("data-map-center")).toBe(camera.center);expect(await map(page).getAttribute("data-map-zoom")).toBe(camera.zoom)
  expect(await page.locator(".maplibregl-canvas").evaluate((node,original)=>node===original,canvas)).toBe(true)
  const rows=await csv(page,"selected");expect(rows).toHaveLength(1);expect(rows[0]!.intersection_id).toBe(id);expect(rows[0]!.target_date).toBe("2020-02-29");expect(rows[0]!.ranking_method).toBe("model");expect(rows[0]!.target).toBeUndefined()
  expect(events.requests.filter(request=>request.method==="POST")).toHaveLength(posts)
  expect(events.errors).toEqual([]);expect(events.consoleErrors).toEqual([])
  result.crossWorkspace={appliedIdentityPreserved:true,selectedIdPreserved:true,k:50,targetDate:"2020-02-29",labPeriod:2018,cameraPreserved:true,canvasPreserved:true,outcomesPreserved:true,csvRows:1,csvWithoutTargets:true,noNewPrediction:true,requests:events.requests}
})
