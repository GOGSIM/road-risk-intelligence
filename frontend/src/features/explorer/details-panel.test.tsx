import { act, render, screen, waitFor } from "@testing-library/react"
import { expect, it, vi } from "vitest"
import { ReadinessProvider } from "@/hooks/readiness"
import { TooltipProvider } from "@/components/ui/tooltip"
import type { Schemas } from "@/api/types"
import { deferred, mockApi } from "@/test/fixtures"
import { explorerApi, prediction } from "./test-fixtures"
import { useExplorer, type Explorer } from "./use-explorer"
import { DetailsPanel } from "./details-panel"
import type { K } from "./contracts"

vi.mock("./history-plot", () => ({ default: () => <div>Unit history plot</div> }))

function detail(id = "0000001", k: K = 20): Schemas["Details"] {
  return { prediction_id: prediction().prediction_id, target_date: "2019-01-02", intersection_id: id, display_name: "Synthetic unit fixture", primary_road: "", secondary_road: "", geographic_available: true, ranking: prediction("2019-01-02", k).ranking.find(row => row.intersection_id === id)!, collision_history: { historical_collision_count: null, collisions_7d: null, collisions_30d: null, collisions_90d: null, collisions_365d: null }, traffic: { aadt: null, truck_percentage: null, pedestrian_volume: null, bicycle_volume: null, traffic_measurement_age: null }, traffic_note: "Synthetic measurements", weather: { temperature_lag_2d: null, precipitation_lag_2d: null, snowfall_lag_2d: null, is_freezing: null, weather_missing: 1 }, weather_date: "2018-12-30", feature_values_are_imputed: false }
}
function mount(api = explorerApi()) {
  api.appliedHistory.mockResolvedValue({ prediction_id: prediction().prediction_id, intersection_id: "0000001", requested_days: 30, requested_start: "2018-12-04", actual_start: null, actual_end: null, partial_history: true, score_kind: "probability", provenance: "Synthetic unit fixture", points: [] })
  let latest: Explorer
  function Harness() { const e = useExplorer(true, api); latest = e; return <DetailsPanel explorer={e} onCenter={() => {}} onClose={() => e.setSelected(null)} /> }
  render(<TooltipProvider><ReadinessProvider api={mockApi()} pollMs={60000}><Harness /></ReadinessProvider></TooltipProvider>)
  return { api, current: () => latest! }
}

it("updates all K views from applied ranking without refetching unchanged raw details or history; new selection uses current K", async () => {
  const api = explorerApi(); api.details.mockImplementation(async (_id, selected, query) => detail(selected, query?.top_k ?? 20))
  const e = mount(api); await waitFor(() => expect(e.current().canRun).toBe(true)); await act(() => e.current().run())
  act(() => e.current().setSelected("0000001")); await waitFor(() => expect(screen.getByRole("complementary")).toHaveAttribute("aria-busy", "false"))
  await waitFor(() => expect(screen.getByText("Unit history plot")).toBeVisible())
  const rawCalls = api.details.mock.calls.length, historyCalls = api.appliedHistory.mock.calls.length, posts = api.predict.mock.calls.length
  for (const k of [5, 10, 20, 50, 100] as K[]) {
    await act(() => e.current().changeK(k))
    expect(screen.getByRole("complementary")).toHaveAttribute("data-top-k", String(k))
    expect(screen.getByText(`TOP-${k} priority`)).toBeVisible()
  }
  expect(api.details).toHaveBeenCalledTimes(rawCalls); expect(api.appliedHistory).toHaveBeenCalledTimes(historyCalls); expect(api.predict).toHaveBeenCalledTimes(posts)
  act(() => e.current().setSelected("0000500"))
  await waitFor(() => expect(api.details).toHaveBeenLastCalledWith(e.current().applied!.prediction_id, "0000500", { top_k: 100 }, expect.any(AbortSignal)))
  expect(screen.getByText("Outside TOP-100")).toBeVisible()
})

it("keeps an in-flight raw load valid across K changes and discards its returned obsolete K ranking", async () => {
  const pending = deferred<Schemas["Details"]>(), api = explorerApi(); api.details.mockImplementation(() => pending.promise)
  const e = mount(api); await waitFor(() => expect(e.current().canRun).toBe(true)); await act(() => e.current().run())
  act(() => e.current().setSelected("0000001")); await waitFor(() => expect(api.details).toHaveBeenCalled())
  const calls = api.details.mock.calls.length
  await act(() => e.current().changeK(50)); await act(async () => pending.resolve(detail("0000001", 20)))
  await waitFor(() => expect(screen.getByRole("complementary")).toHaveAttribute("aria-busy", "false"))
  expect(screen.getByRole("complementary")).toHaveAttribute("data-top-k", "50"); expect(screen.getByText("TOP-50 priority")).toBeVisible()
  expect(api.details).toHaveBeenCalledTimes(calls)
})
