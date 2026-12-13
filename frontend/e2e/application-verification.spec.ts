import { test, expect } from "@playwright/test"
import { writeFileSync } from "node:fs"
import { join } from "node:path"
import { Services, evidence, uiOrigin, integratedMode } from "./services"
import { open, run, selectRow, desktopLayout } from "./explorer-helpers"
import { section, graph, layout } from "./lab-helpers"

const services=new Services()
test.beforeAll(async()=>{await services.startBackend();await services.startVite()})
test.afterAll(async()=>{await services.close()})

test("APP-10 production visual matrix: actual replay and all five Model Lab sections at three desktop sizes",async({page})=>{
  test.setTimeout(300000)
  const requests:string[]=[];const errors:string[]=[]
  page.on("request",request=>requests.push(request.url()));page.on("pageerror",error=>errors.push(error.message))
  await open(page);const prediction=await run(page,"2019-01-02");await selectRow(page,prediction.ranking[0]!.intersection_id)
  await expect(page.locator(".history-plot")).toHaveAttribute("aria-busy","false")
  const contrast=await page.evaluate(()=>{
    const styles=getComputedStyle(document.documentElement)
    const luminance=(value:string)=>{const c=value.trim().replace("#","");const values=[0,2,4].map(i=>parseInt(c.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return values[0]!*.2126+values[1]!*.7152+values[2]!*.0722}
    const background=styles.getPropertyValue("--background").trim();const b=luminance(background)
    return ["--foreground","--secondary-text","--accent-text"].map(token=>{const color=styles.getPropertyValue(token).trim(),l=luminance(color);return{token,color,background,ratio:(Math.max(b,l)+.05)/(Math.min(b,l)+.05)}})
  })
  expect(contrast.every(value=>value.ratio>=4.5)).toBe(true)
  const checks=[]
  for(const [width,height] of [[1280,720],[1440,900],[1920,1080]] as const){
    checks.push({view:"Risk Explorer",...await desktopLayout(page,width,height)})
    await page.getByRole("button",{name:/View readiness:/}).click()
    const drawer=page.getByRole("dialog",{name:"Local readiness",exact:true}),bounds=await drawer.boundingBox()
    expect(bounds).not.toBeNull();expect(bounds!.x).toBeGreaterThanOrEqual(0);expect(bounds!.y).toBeGreaterThanOrEqual(0);expect(bounds!.x+bounds!.width).toBeLessThanOrEqual(width);expect(bounds!.y+bounds!.height).toBeLessThanOrEqual(height)
    await drawer.getByRole("checkbox",{name:"Show only issues",exact:true}).check();await drawer.getByRole("checkbox",{name:"Show only issues",exact:true}).uncheck()
    await page.screenshot({path:join(evidence,`visual-readiness-${width}x${height}.png`),fullPage:true})
    await page.keyboard.press("Escape")
    await page.screenshot({path:join(evidence,`visual-risk-${width}x${height}.png`),fullPage:true})
    await page.getByRole("link",{name:"Model Lab",exact:true}).click()
    for(const name of ["Overview","Features","Calibration","Validation","Experiments"]){
      await section(page,name)
      if(name==="Overview" || name==="Validation") await graph(page,"pr",2019,"calibrated")
      if(name==="Overview"){
        const ratio=await page.getByRole("link",{name:"New Experiment",exact:true}).evaluate(element=>{const style=getComputedStyle(element);const lum=(color:string)=>{const values=color.match(/[\d.]+/g)!.slice(0,3).map(Number).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return values[0]!*.2126+values[1]!*.7152+values[2]!*.0722};const a=lum(style.color),b=lum(style.backgroundColor);return(Math.max(a,b)+.05)/(Math.min(a,b)+.05)})
        expect(ratio).toBeGreaterThanOrEqual(4.5)
      }
      if(name==="Calibration") await graph(page,"calibration",2019,"calibrated")
      if(name==="Features") await expect(page.getByRole("table",{name:"Original feature registry",exact:true})).toBeVisible()
      if(name==="Features") await expect(page.getByRole("img",{name:"Signed transformed model coefficients",exact:true})).toHaveAttribute("aria-busy","false")
      if(name==="Experiments") await expect(page.getByRole("button",{name:"Reproduce Training",exact:true})).toBeEnabled()
      checks.push({view:name,...await layout(page)})
      await page.getByRole("navigation",{name:"Model Lab sections"}).getByRole("link",{name,exact:true}).focus()
      await expect(page.getByRole("navigation",{name:"Model Lab sections"}).getByRole("link",{name,exact:true})).toBeFocused()
      await page.screenshot({path:join(evidence,`visual-${name.toLowerCase()}-${width}x${height}.png`),fullPage:true})
    }
    await page.getByRole("link",{name:"Risk Explorer",exact:true}).click()
    await expect(page.locator(".explorer-page")).toHaveAttribute("data-prediction-id",prediction.prediction_id)
  }
  expect(errors).toEqual([])
  if(integratedMode)expect(requests.some(url=>new URL(url).port==="5173")).toBe(false)
  writeFileSync(join(evidence,"visual-matrix.json"),JSON.stringify({origin:uiOrigin,integratedMode,checks,contrast,errors,requests},null,2))
})
