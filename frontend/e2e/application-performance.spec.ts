import { test, expect, type Page } from "@playwright/test"
import { writeFileSync } from "node:fs"
import { join } from "node:path"
import { Services, evidence, uiOrigin } from "./services"
import { timings, open, run, selectRow, setK, clickRealMapPoint } from "./explorer-helpers"
import type { Schemas } from "../src/api/types"

const services=new Services()
test.use({trace:"off"})
test.beforeAll(async()=>{await services.startBackend();await services.startVite()})
test.afterAll(async()=>{await services.close()})
type Job=Schemas["Experiment"]
async function job(page:Page,id:string):Promise<Job>{return await(await page.request.get(`/api/v1/experiments/${id}`)).json() as Job}
const summary=(values:number[])=>{const sorted=[...values].sort((a,b)=>a-b);return{samples:values,median:(sorted[(sorted.length-1)>>1]!+sorted[sorted.length>>1]!)/2,maximum:Math.max(...values),over200ms:values.filter(value=>value>200).length}}

test("APP-10 repeated production TOP-K samples with and without a real active fit",async({page})=>{
  const stages:{stage:string;at:number;detail?:unknown}[]=[]
  const progress=(stage:string,detail?:unknown)=>{stages.push({stage,at:Date.now(),detail});writeFileSync(join(evidence,"performance-progress.json"),JSON.stringify(stages,null,2))}
  progress("OPEN")
  test.setTimeout(300000);await page.setViewportSize({width:1440,height:900});await open(page)
  await run(page,"2019-01-02");await page.getByRole("button",{name:"All intersections",exact:true}).click()
  await expect(page.locator(".ranking-row")).toHaveCount(666)
  const began=Date.now();const prediction=await run(page,"2019-01-03");const inferenceUiMs=Date.now()-began
  const inferenceApiMs=timings.inference.at(-1)!
  progress("WARM_PREDICTION",{inferenceApiMs,inferenceUiMs})
  await selectRow(page,prediction.ranking[0]!.intersection_id);await expect(page.locator(".history-plot")).toHaveAttribute("aria-busy","false")
  await selectRow(page,prediction.ranking[1]!.intersection_id);await expect(page.locator(".history-plot")).toHaveAttribute("aria-busy","false")
  let posts=0;page.on("request",request=>{if(request.method()==="POST" && new URL(request.url()).pathname==="/api/v1/predictions")posts++})
  const samples=async()=>{
    await page.evaluate(()=>performance.clearResourceTimings())
    const ui=timings.k_ui.length,http=timings.k_http.length
    for(let repeat=0;repeat<3;repeat++)for(const k of [5,10,20,50,100,20]){
      const ranked=await setK(page,k);expect(ranked.prediction_id).toBe(prediction.prediction_id)
      expect(ranked.ranking.map(row=>[row.intersection_id,row.score,row.daily_rank])).toEqual(prediction.ranking.map(row=>[row.intersection_id,row.score,row.daily_rank]))
      expect(ranked.ranking.filter(row=>row.selected_top_k)).toHaveLength(k)
      progress("K_SAMPLE",{repeat,k,uiMs:timings.k_ui.at(-1),httpMs:timings.k_http.at(-1)})
    }
    return{ui:summary(timings.k_ui.slice(ui)),http:summary(timings.k_http.slice(http))}
  }
  const idle=await samples();expect(posts).toBe(0)
  progress("IDLE_COMPLETE",idle)
  const response=await page.request.post("/api/v1/experiments",{data:{mode:"custom",configuration:{family:"random_forest",parameters:{n_estimators:1000,max_depth:30,min_samples_leaf:1}},groups:["Calendar","Collision History","Traffic","Weather","Nonlinear Transformations"]}})
  expect(response.status()).toBe(202);const active=await response.json() as Job
  progress("JOB_STARTED",{id:active.id})
  let busy:Awaited<ReturnType<typeof samples>>|undefined
  try{
    await expect.poll(async()=>(await job(page,active.id)).stage,{timeout:45000}).toBe("FIT_CUSTOM_CLASSIFIER")
    progress("REAL_FIT_RUNNING")
    busy=await samples();expect((await job(page,active.id)).status).toBe("RUNNING");expect(posts).toBe(0)
    progress("BUSY_COMPLETE",busy)
    const concurrentAt=Date.now();const concurrent=await run(page,"2020-02-29");expect(concurrent.ranking).toHaveLength(666)
    const concurrentInferenceUiMs=Date.now()-concurrentAt
    progress("CONCURRENT_INFERENCE",{concurrentInferenceUiMs})
    expect((await job(page,active.id)).status).toBe("RUNNING")
    await selectRow(page,concurrent.ranking[0]!.intersection_id);await expect(page.locator(".history-plot")).toHaveAttribute("aria-busy","false")
    await selectRow(page,concurrent.ranking[1]!.intersection_id);await expect(page.locator(".history-plot")).toHaveAttribute("aria-busy","false")
    await selectRow(page,concurrent.ranking[0]!.intersection_id);const detailsMs=timings.details_ui.at(-1)!
    await clickRealMapPoint(page,concurrent)
    progress("MAP_SELECTION_COMPLETE")
    const region=page.getByRole("region",{name:"Ottawa map",exact:true}),center=await region.getAttribute("data-map-center")
    const frames=page.evaluate(()=>new Promise<{intervals:number[];complete:boolean}>(resolve=>{const values:number[]=[];let last=performance.now(),done=false;const finish=(complete:boolean)=>{if(!done){done=true;resolve({intervals:values,complete})}};const deadline=setTimeout(()=>finish(false),4000);const tick=(now:number)=>{if(done)return;values.push(now-last);last=now;if(values.length<90)requestAnimationFrame(tick);else{clearTimeout(deadline);finish(true)}};requestAnimationFrame(tick)}))
    await page.locator(".maplibregl-canvas").focus();await page.keyboard.press("ArrowLeft");await page.keyboard.press("ArrowUp")
    await expect(region).not.toHaveAttribute("data-map-center",center!)
    const frameIntervals=await frames
    progress("MAP_PAN_COMPLETE",frameIntervals)
    await page.getByRole("button",{name:"Reset map view",exact:true}).click()
    writeFileSync(join(evidence,"application-performance.json"),JSON.stringify({origin:uiOrigin,conditions:"1440x900, production build, all 666 rows, warm resources, trace off; three complete K cycles; no separate regression workload",basemapMode:process.env.ROAD_RISK_BASEMAP_TEST_MODE??"live",kCycle:[5,10,20,50,100,20],cycles:3,inferenceApiMs,inferenceUiMs,idle,busy,concurrentInferenceUiMs,cachedDetailsUiMs:detailsMs,mapResponseMs:timings.map_selection.at(-1),mapPanFrameProbe:frameIntervals,samePredictionAndScoresAcrossK:true,noInferenceForK:true,realFitStillRunning:true},null,2))
  }finally{
    // Independent bounded cleanup retains the original failure when Playwright
    // has already timed out its request context; it cannot mask it with cancel.
    const cancelAt=Date.now();const cancelled=await fetch(`${uiOrigin}/api/v1/experiments/${active.id}/cancel`,{method:"POST",signal:AbortSignal.timeout(30000)});expect(cancelled.status).toBe(200);expect((await cancelled.json()).status).toBe("CANCELLED");const cancelMs=Date.now()-cancelAt
    progress("CANCELLED",{cancelMs})
    writeFileSync(join(evidence,"application-performance-cancellation.json"),JSON.stringify({cancelMs,busyMeasured:!!busy},null,2))
  }
  for(let repeat=0;repeat<3;repeat++){await services.stopBackend();await services.startBackend()}
  writeFileSync(join(evidence,"application-startup.json"),JSON.stringify({definition:"Owned private readiness announcement plus health response; prepared environment/build, new server process; excludes bootstrap and lazy dataset audit",milliseconds:services.startupMs,maximum:Math.max(...services.startupMs),over10000ms:services.startupMs.filter(value=>value>10000).length},null,2))
})
