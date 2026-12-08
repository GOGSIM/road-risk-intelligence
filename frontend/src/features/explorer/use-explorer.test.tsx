import type { ReactNode } from "react"
import { act, renderHook, waitFor } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { ReadinessProvider } from "@/hooks/readiness"
import { ApiError } from "@/api/client"
import { deferred, fixture, mockApi } from "@/test/fixtures"
import type { Schemas } from "@/api/types"
import { useExplorer } from "./use-explorer"
import { useResource } from "./use-resource"
import { explorerApi, prediction } from "./test-fixtures"
import type { K } from "./contracts"

function setup(api = explorerApi(), foundation = mockApi()) {
  const wrapper = ({ children }: { children: ReactNode }) => <ReadinessProvider api={foundation} pollMs={60000}>{children}</ReadinessProvider>
  return { ...renderHook(() => useExplorer(true, api), { wrapper }), api }
}
describe("requested and applied historical state", () => {
  it("loads dates and geography without inference or outcomes", async () => {
    const { result, api } = setup()
    await waitFor(() => expect(result.current.canRun).toBe(true))
    expect(result.current.requested.target_date).toBe("2019-01-02")
    expect(api.predict).not.toHaveBeenCalled(); expect(api.outcomes).not.toHaveBeenCalled()
  })
  it("keeps the previous result while requested date changes", async () => {
    const { result, api } = setup(); await waitFor(() => expect(result.current.canRun).toBe(true))
    await act(() => result.current.run()); const previous = result.current.applied
    act(() => result.current.changeSettings({ target_date: "2019-01-03" }))
    expect(result.current.pending).toBe(true); expect(result.current.applied).toBe(previous); expect(api.predict).toHaveBeenCalledTimes(1)
  })
  it("supports all K values without POST inference or score/rank changes", async () => {
    const { result, api } = setup(); await waitFor(() => expect(result.current.canRun).toBe(true)); await act(() => result.current.run())
    const previous = result.current.applied!; act(() => result.current.setSelected("0000600"))
    for (const k of [20, 5, 50, 10, 100] as K[]) {
      await act(() => result.current.changeK(k))
      expect(result.current.applied?.prediction_id).toBe(previous.prediction_id)
      expect(result.current.applied?.ranking.filter(row => row.selected_top_k)).toHaveLength(k)
      expect(result.current.applied?.ranking.map(row => [row.score, row.daily_rank])).toEqual(previous.ranking.map(row => [row.score, row.daily_rank]))
      expect(result.current.selected).toBe("0000600")
    }
    expect(api.predict).toHaveBeenCalledTimes(1); expect(api.topK).toHaveBeenCalledTimes(5)
  })
  it("rejects an older prediction response even if its transport ignores abort", async () => {
    const api = explorerApi(); const old = deferred<Schemas["Prediction"]>(); api.predict.mockImplementationOnce(() => old.promise)
    const { result } = setup(api); await waitFor(() => expect(result.current.canRun).toBe(true))
    act(() => { void result.current.run() }); act(() => result.current.changeSettings({ target_date: "2019-01-03" }))
    await act(() => result.current.run()); const newer = result.current.applied
    await act(async () => old.resolve(prediction()))
    expect(result.current.applied).toBe(newer); expect(result.current.applied?.target_date).toBe("2019-01-03")
  })
  it("discards a slow TOP-K response after a newer K has applied", async () => {
    const { result, api } = setup(); await waitFor(() => expect(result.current.canRun).toBe(true)); await act(() => result.current.run())
    const old = deferred<Schemas["Prediction"]>(); api.topK.mockImplementationOnce(() => old.promise)
    act(() => { void result.current.changeK(5) }); await act(() => result.current.changeK(50))
    await act(async () => old.resolve(prediction("2019-01-02", 5)))
    expect(result.current.applied?.top_k).toBe(50); expect(result.current.k).toBe(50)
  })
  it("retains the applied result after a new prediction fails", async () => {
    const { result, api } = setup(); await waitFor(() => expect(result.current.canRun).toBe(true)); await act(() => result.current.run())
    const previous = result.current.applied
    api.predict.mockRejectedValueOnce(new ApiError("MISSING", "Data unavailable", 503, "Prepare data"))
    act(() => result.current.changeSettings({ target_date: "2019-01-03" })); await act(() => result.current.run())
    expect(result.current.applied).toBe(previous); expect(result.current.error?.status).toBe(503); expect(result.current.stale).toBe(false)
  })
  it("allows the historical count baseline without a classifier artifact", async () => {
    const data = fixture(); if (!data.status.readiness) throw new Error("fixture")
    data.status.readiness.model_artifact_available = false; data.status.model_load_state = "UNAVAILABLE"
    const { result } = setup(explorerApi(), mockApi(data)); await waitFor(() => expect(result.current.requested.target_date).toBe("2019-01-02"))
    expect(result.current.canRun).toBe(false); act(() => result.current.changeSettings({ ranking_method: "historical" }))
    expect(result.current.canRun).toBe(true); await act(() => result.current.run())
    expect(result.current.applied?.score_kind).toBe("count"); expect(result.current.applied?.ranking[0]?.calibrated_probability).toBeNull()
  })
  it("requires outcomes opt-in and discards an outcome response after OFF", async () => {
    const { result, api } = setup(); await waitFor(() => expect(result.current.canRun).toBe(true)); await act(() => result.current.run())
    expect(api.outcomes).not.toHaveBeenCalled()
    const pending = deferred<Schemas["Outcomes"]>(); api.outcomes.mockImplementationOnce(() => pending.promise)
    act(() => result.current.setOutcomesOn(true)); await waitFor(() => expect(api.outcomes).toHaveBeenCalledOnce())
    act(() => result.current.setOutcomesOn(false)); await act(async () => pending.resolve({ prediction_id: prediction().prediction_id, target_date: "2019-01-02", top_k: 20, positive_ids: [], total_positives: 0, captured_positives: 0, missed_positives: 0, daily_precision: 0, daily_recall: null, unit: "intersection-days" }))
    expect(result.current.outcomes.value).toBeNull(); expect(api.predict).toHaveBeenCalledTimes(1)
  })
  it("marks an expired applied identity explicitly", async () => {
    const { result, api } = setup(); await waitFor(() => expect(result.current.canRun).toBe(true)); await act(() => result.current.run())
    api.topK.mockRejectedValueOnce(new ApiError("PREDICTION_UNKNOWN", "Reapply", 404, "Reapply prediction"))
    await act(() => result.current.changeK(5))
    expect(result.current.stale).toBe(true); expect(result.current.applied?.top_k).toBe(20)
  })
})

describe("keyed subresource races", () => {
  it.each(["details", "history", "explanation", "outcomes"])("hides stale %s immediately and ignores late completion", async () => {
    const first = deferred<string>(); const second = deferred<string>()
    const loadFirst = () => first.promise; const loadSecond = () => second.promise
    const { result, rerender } = renderHook(({ selected, load }) => useResource(selected, load), { initialProps: { selected: "old", load: loadFirst } })
    rerender({ selected: "new", load: loadSecond }); await act(async () => second.resolve("current"))
    expect(result.current.value).toBe("current"); await act(async () => first.resolve("stale")); expect(result.current.value).toBe("current")
    rerender({ selected: "disabled", load: () => new Promise<string>(() => {}) }); expect(result.current.value).toBeNull()
  })
})
