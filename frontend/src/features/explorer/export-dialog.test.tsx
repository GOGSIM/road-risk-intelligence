import { act, render, screen, waitFor, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { ReadinessProvider } from "@/hooks/readiness"
import { ApiError } from "@/api/client"
import { deferred, mockApi } from "@/test/fixtures"
import { explorerApi } from "./test-fixtures"
import { useExplorer, type Explorer } from "./use-explorer"
import { ExportDialog } from "./export-dialog"

const created = vi.fn(() => "blob:synthetic-unit-fixture")
const revoked = vi.fn()
const originalCreate = Object.getOwnPropertyDescriptor(URL,"createObjectURL")
const originalRevoke = Object.getOwnPropertyDescriptor(URL,"revokeObjectURL")
beforeEach(() => {
  Object.defineProperty(URL,"createObjectURL",{configurable:true,value:created})
  Object.defineProperty(URL,"revokeObjectURL",{configurable:true,value:revoked})
  vi.spyOn(HTMLAnchorElement.prototype,"click").mockImplementation(()=>{})
})
afterEach(() => {
  if(originalCreate) Object.defineProperty(URL,"createObjectURL",originalCreate); else Reflect.deleteProperty(URL,"createObjectURL")
  if(originalRevoke) Object.defineProperty(URL,"revokeObjectURL",originalRevoke); else Reflect.deleteProperty(URL,"revokeObjectURL")
})
function mount(api=explorerApi()) {
  let latest: Explorer
  const foundation=mockApi()
  function Harness() { const state=useExplorer(true,api); latest=state; return <><button disabled={!state.canRun} onClick={()=>void state.run()}>Apply synthetic fixture</button><ExportDialog explorer={state} /></> }
  render(<ReadinessProvider api={foundation} pollMs={60000}><Harness /></ReadinessProvider>)
  return {api,current:()=>latest}
}
async function apply() { const user=userEvent.setup(); await waitFor(()=>expect(screen.getByRole("button",{name:"Apply synthetic fixture"})).toBeEnabled()); await user.click(screen.getByRole("button",{name:"Apply synthetic fixture"})); await waitFor(()=>expect(screen.getByRole("button",{name:"Export CSV"})).toBeEnabled()); return user }

describe("applied CSV download lifecycle", () => {
  it("keeps outcomes explicit and revokes each created object URL", async () => {
    const {api,current}=mount(); api.exportCsv.mockResolvedValue({blob:new Blob(["synthetic CSV"]),filename:"safe.csv"})
    const user=await apply(); act(()=>current().setOutcomesOn(true))
    await user.click(screen.getByRole("button",{name:"Export CSV"}))
    const dialog=screen.getByRole("dialog",{name:"Export applied prediction"})
    expect(within(dialog).getByRole("checkbox",{name:"Include observed outcomes (target)"})).not.toBeChecked()
    await user.click(within(dialog).getByRole("button",{name:"Download CSV"}))
    expect(api.exportCsv.mock.calls[0]?.[0]).toMatchObject({prediction_id:current().applied?.prediction_id,top_k:20,scope:"top-k",include_outcomes:false})
    await waitFor(()=>expect(revoked).toHaveBeenCalledWith("blob:synthetic-unit-fixture")); expect(created).toHaveBeenCalledOnce()
  })
  it("shows download failures and permits a successful retry", async () => {
    const {api}=mount(); api.exportCsv.mockRejectedValueOnce(new ApiError("MISSING","Export temporarily unavailable",503,"Retry export")).mockResolvedValueOnce({blob:new Blob(["synthetic"]),filename:"safe.csv"})
    const user=await apply(); await user.click(screen.getByRole("button",{name:"Export CSV"})); await user.click(screen.getByRole("button",{name:"Download CSV"}))
    expect(await screen.findByRole("alert")).toHaveTextContent("Export temporarily unavailable"); expect(created).not.toHaveBeenCalled()
    await user.click(screen.getByRole("button",{name:"Download CSV"})); await waitFor(()=>expect(created).toHaveBeenCalledOnce())
  })
  it("ignores a late export body after the applied result changes", async () => {
    const {api,current}=mount(); const pending=deferred<{blob:Blob;filename:string}>(); api.exportCsv.mockImplementationOnce(()=>pending.promise)
    const user=await apply(); await user.click(screen.getByRole("button",{name:"Export CSV"})); await user.click(screen.getByRole("button",{name:"Download CSV"}))
    act(()=>current().changeSettings({target_date:"2019-01-03"})); await act(()=>current().run())
    await act(async()=>pending.resolve({blob:new Blob(["stale fixture"]),filename:"stale.csv"}))
    expect(created).not.toHaveBeenCalled(); expect(current().applied?.target_date).toBe("2019-01-03")
  })
})
