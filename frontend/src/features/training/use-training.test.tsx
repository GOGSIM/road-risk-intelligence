import { act, renderHook, waitFor } from "@testing-library/react"
import { afterEach, describe, expect, it, vi } from "vitest"
import { ApiError } from "@/api/client"
import { useTraining, type TrainingApi } from "./use-training"
import type { Schemas } from "@/api/types"
const empty: Schemas["Experiments"] = { active_id: null, experiments: [] }
const options: Schemas["TrainingOptions"] = { families: [], groups: [], feature_groups: {}, ordered_features: [], frozen_configuration: {}, readiness: {}, protocol: {}, limits: {} }
function client(): TrainingApi { return { trainingOptions: vi.fn().mockResolvedValue(options), localExperiments: vi.fn().mockResolvedValue(empty), startExperiment: vi.fn(), cancelExperiment: vi.fn(), saveExperiment: vi.fn(), deleteExperiment: vi.fn(), exportExperiment: vi.fn() } }
afterEach(() => vi.restoreAllMocks())
describe("local job polling ownership", () => {
  it("does not request training resources outside the active Experiments view", () => {
    const api = client(); const hook = renderHook(() => useTraining(false, api)); expect(api.localExperiments).not.toHaveBeenCalled(); expect(api.trainingOptions).not.toHaveBeenCalled(); hook.unmount()
  })
  it("loads durable history and performs explicit asynchronous start", async () => {
    const api = client(); const hook = renderHook(() => useTraining(true, api)); await waitFor(() => expect(hook.result.current.history).toEqual(empty))
    expect(api.startExperiment).not.toHaveBeenCalled()
    await act(() => hook.result.current.start({ mode: "official" })); expect(api.startExperiment).toHaveBeenCalledWith({ mode: "official" }, expect.any(AbortSignal)); hook.unmount()
  })
  it("rejects a late history response even when transport ignores abort", async () => {
    const api = client(); let resolve!: (value: Schemas["Experiments"]) => void
    vi.mocked(api.localExperiments).mockImplementationOnce(() => new Promise(done => { resolve = done }))
    const hook = renderHook(({ active }) => useTraining(active, api), { initialProps: { active: true } })
    hook.rerender({ active: false }); hook.rerender({ active: true }); await waitFor(() => expect(hook.result.current.history).toEqual(empty))
    await act(async () => { resolve({ active_id: "e_" + "0".repeat(32), experiments: [] }); await Promise.resolve() })
    expect(hook.result.current.history).toEqual(empty); hook.unmount()
  })
  it("shows structured conflict and recovers history with Retry", async () => {
    const api = client(); vi.mocked(api.startExperiment).mockRejectedValue(new ApiError("TRAINING_ACTIVE", "A training job is already active.", 409, "Cancel the active job."))
    const hook = renderHook(() => useTraining(true, api)); await waitFor(() => expect(hook.result.current.history).toEqual(empty))
    await act(() => hook.result.current.start({ mode: "official" })); expect(hook.result.current.error).toContain("Cancel the active job.")
    act(() => hook.result.current.retry()); await waitFor(() => expect(hook.result.current.error).toBeNull()); hook.unmount()
  })
  it("keeps missing options visible while durable history independently succeeds", async () => {
    const api = client(); vi.mocked(api.trainingOptions).mockRejectedValueOnce(new ApiError("RESOURCE_UNAVAILABLE", "Training datasets unavailable.", 503, "Prepare verified inputs."))
    const hook = renderHook(() => useTraining(true, api)); await waitFor(() => expect(hook.result.current.history).toEqual(empty))
    await waitFor(() => expect(hook.result.current.error).toContain("Training datasets unavailable."))
    act(() => hook.result.current.retry()); await waitFor(() => expect(hook.result.current.options).toEqual(options)); await waitFor(() => expect(hook.result.current.error).toBeNull()); hook.unmount()
  })
})
