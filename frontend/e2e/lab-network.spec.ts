import { test, expect } from "@playwright/test"
import { writeFileSync } from "node:fs"
import { join } from "node:path"
import { Services, evidence } from "./services"
import { assertCurveInputs, graph, kpi, marks, observeLab, period } from "./lab-helpers"

test.use({ trace: "off" })
test.describe.configure({ mode: "serial" })
const services = new Services(), result: Record<string, unknown> = {}
type Marks = { __labMarks: { kpi: number | null; chart: number | null } }
test.beforeAll(async () => { await services.startBackend(); await services.startVite() })
test.afterAll(async () => { await services.close(); writeFileSync(join(evidence,"lab-network-evidence.json"),JSON.stringify(result,null,2)) })

test("fresh contexts measure normal cold/warm KPI and chart timings, body/transfer sizes and one required curve request", async ({ browser }) => {
  const runs = []
  for (const condition of ["cold backend report/curve cache", "warm backend cache, fresh browser context"] as const) {
    const context = await browser.newContext({ viewport:{width:1440,height:900} }), page = await context.newPage(), events=observeLab(page)
    await events.ready; await marks(page); await page.goto("http://127.0.0.1:5173/#model-lab/overview")
    await expect(kpi(page)).toHaveAttribute("data-kpi-period","2019",{timeout:30000}); await graph(page,"pr",2019,"calibrated"); await events.settled()
    const timings=await page.evaluate(()=>({marks:(window as Window & Partial<Marks>).__labMarks!,origin:performance.timeOrigin,resources:performance.getEntriesByType("resource").filter(entry=>new URL(entry.name).pathname.endsWith("/evaluation/curves")).map(entry=>{const r=entry as PerformanceResourceTiming;return{url:r.name,startTimeMs:r.startTime,durationMs:r.duration,responseEndMs:r.responseEnd,transferSizeBytes:r.transferSize,encodedBodySizeBytes:r.encodedBodySize,decodedBodySizeBytes:r.decodedBodySize}})}))
    expect(timings.marks.kpi).not.toBeNull(); expect(timings.marks.chart).not.toBeNull()
    expect(events.requests.filter(request=>request.path.endsWith("/curves"))).toHaveLength(1)
    const request=events.requests.find(request=>request.path.endsWith("/curves"))!
    expect(new URLSearchParams(request.query).get("period")).toBe("2019");expect(new URLSearchParams(request.query).get("probability_kind")).toBe("calibrated")
    expect(events.bodyErrors).toEqual([]);expect(events.curves).toHaveLength(1);const response=events.curves[0]!
    const exact=await assertCurveInputs(page,"pr",response.value)
    expect(events.requests.every(request=>request.method==="GET" && !/predictions|training|jobs/.test(request.path))).toBe(true)
    expect(events.errors).toEqual([]);expect(events.consoleErrors).toEqual([])
    runs.push({condition,viewport:"1440x900",trace:false,...timings,httpBodyBytes:response.bodyBytes,contentLength:response.contentLength,exact,curveRequests:1,requests:events.requests})
    await page.screenshot({path:join(evidence,condition.startsWith("cold")?"lab-network-cold.png":"lab-network-warm.png"),fullPage:true});await context.close()
  }
  result.normal=runs
})

test("KPI is visible while the real curve response is held; a late 2019 body cannot overwrite the selected 2020 raw chart", async ({ browser }) => {
  test.setTimeout(180000)
  const context=await browser.newContext({viewport:{width:1440,height:900}}),page=await context.newPage(),events=observeLab(page)
  await events.ready; await marks(page)
  await page.addInitScript(()=>{const original=window.fetch;window.fetch=(input,init)=>original(input,{...init,signal:undefined})})
  let release!:()=>void; const held=new Promise<void>(resolve=>{release=resolve})
  let upstream:{bytes:number;at:number;url:string}|null=null, released=false
  await page.route("**/api/v1/evaluation/curves?**",async route=>{
    const url=new URL(route.request().url())
    if(url.searchParams.get("period")!=="2019"){await route.continue();return}
    const real=await route.fetch();const body=await real.body();upstream={bytes:body.length,at:Date.now(),url:url.href}
    await held;released=true;await route.fulfill({response:real,body})
  })
  try{
    await page.goto("http://127.0.0.1:5173/#model-lab/overview")
    await expect(kpi(page)).toHaveAttribute("data-kpi-period","2019",{timeout:30000})
    await expect.poll(()=>upstream!==null).toBe(true)
    expect(released).toBe(false);await expect(page.getByRole("img",{name:"pr chart · 2019 · calibrated",exact:true})).toHaveCount(0)
    const proof={period:2019,kpiVisible:true,curvesResponseReleased:released,upstream:upstream as {bytes:number;at:number;url:string}|null,observedAt:Date.now(),browser:await page.evaluate(()=>({origin:performance.timeOrigin,marks:(window as Window & Partial<Marks>).__labMarks!}))}
    writeFileSync(join(evidence,"kpi-before-curves.json"),JSON.stringify(proof,null,2));await page.screenshot({path:join(evidence,"kpi-visible-curves-still-pending.png"),fullPage:true})
    // Both request identity dimensions change while the original real body is
    // still held. Test-only transport ignores abort to exercise generation guards.
    await period(page,2018);await period(page,2020)
    await page.getByRole("navigation",{name:"Model Lab sections"}).getByRole("link",{name:"Calibration",exact:true}).click()
    await page.getByRole("radiogroup",{name:"Probability output"}).getByRole("radio",{name:"Raw",exact:true}).click()
    await graph(page,"calibration",2020,"raw");await events.settled()
    const value=events.curves.filter(record=>record.value.period===2020&&record.value.probability_kind==="raw").at(-1)!.value
    const before=await assertCurveInputs(page,"calibration",value)
    const oldResponse=page.waitForResponse(response=>new URL(response.url()).pathname.endsWith("/evaluation/curves")&&new URL(response.url()).searchParams.get("period")==="2019")
    release();await(await oldResponse).finished()
    await page.evaluate(()=>new Promise<void>(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))))
    const after=await assertCurveInputs(page,"calibration",value)
    expect(after.exactInputSha256).toBe(before.exactInputSha256);await expect(page.locator(".analytics-page")).toHaveAttribute("data-lab-period","2020")
    const recovery={selectedPeriod:2020,selectedKind:"raw",late2019Released:true,currentGraph:after,oldResponseOverwroteGraph:false,observedAt:Date.now(),requests:events.requests}
    writeFileSync(join(evidence,"chart-after-fast-period-switch.json"),JSON.stringify(recovery,null,2));await page.screenshot({path:join(evidence,"chart-after-late-previous-period.png"),fullPage:true})
    expect(events.errors).toEqual([]);expect(events.consoleErrors).toEqual([])
    result.controlledDelay={independentKpiProof:proof,lateResponseProof:recovery,transportIgnoredAbort:true,realBodyUnchanged:true}
  }finally{release();await context.close()}
})
