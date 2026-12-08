import { act, render, screen, waitFor } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { ApiError } from "@/api/client"
import type { Status } from "@/api/types"
import { deferred, fixture, mockApi } from "@/test/fixtures"
import { ReadinessProvider, summarize, useReadiness } from "./readiness"

function Consumer() {
  const state = useReadiness(); const summary = summarize(state)
  return <><span data-testid="phase">{state.phase}</span><span>{summary.label}</span><span data-testid="model">{summary.current?.status.model_version}</span><button onClick={() => void state.refresh()}>Refresh</button></>
}
describe("readiness lifecycle", () => {
  it("treats NOT_LOADED as ready to load, not failure", async () => {
    const api = mockApi(); render(<ReadinessProvider api={api}><Consumer /></ReadinessProvider>)
    expect(screen.getByText("Checking readiness")).toBeInTheDocument()
    expect(await screen.findByText("Ready to load")).toBeInTheDocument()
    expect(api.health).toHaveBeenCalledTimes(1); expect(api.status).toHaveBeenCalledTimes(1); expect(api.models).toHaveBeenCalledTimes(1)
  })
  it("distinguishes missing replay data from available aggregate analytics", async () => {
    const data = fixture(); if (!data.status.readiness) throw new Error("fixture")
    data.status.readiness.workflows.official_inference_2019 = { status: "PREPARATION_REQUIRED" }
    const api = mockApi(data); render(<ReadinessProvider api={api}><Consumer /></ReadinessProvider>)
    expect(await screen.findByText("Data missing")).toBeInTheDocument()
  })
  it("recovers after a network failure through Retry/Refresh", async () => {
    const api = mockApi(); api.health.mockRejectedValueOnce(new ApiError("NETWORK_ERROR", "Unavailable", null, "Retry"))
    render(<ReadinessProvider api={api}><Consumer /></ReadinessProvider>)
    expect(await screen.findByText("Backend unavailable")).toBeInTheDocument()
    await act(async () => screen.getByRole("button", { name: "Refresh" }).click())
    expect(await screen.findByText("Ready to load")).toBeInTheDocument()
  })
  it("discards stale responses even when an old transport ignores abort", async () => {
    const api = mockApi(); const old = deferred<Status>()
    api.status.mockImplementationOnce(() => old.promise)
    render(<ReadinessProvider api={api}><Consumer /></ReadinessProvider>)
    await waitFor(() => expect(api.status).toHaveBeenCalledTimes(1))
    await act(async () => screen.getByRole("button", { name: "Refresh" }).click())
    expect(await screen.findByText("Ready to load")).toBeInTheDocument()
    const stale = fixture().status; stale.model_version = "stale_response"
    await act(async () => old.resolve(stale))
    expect(screen.getByTestId("model")).toHaveTextContent("synthetic_fixture")
  })
  it("detects a lost backend using only lightweight health polling", async () => {
    const api = mockApi()
    render(<ReadinessProvider api={api} pollMs={25}><Consumer /></ReadinessProvider>)
    await screen.findByText("Ready to load")
    api.health.mockRejectedValue(new ApiError("NETWORK_ERROR", "Offline", null, "Retry"))
    expect(await screen.findByText("Backend unavailable")).toBeInTheDocument()
    expect(api.status).toHaveBeenCalledTimes(1); expect(api.models).toHaveBeenCalledTimes(1)
  })
  it("cancels outstanding foundation requests on unmount", async () => {
    const api = mockApi(); const pending = deferred<Status>(); let signal: AbortSignal | undefined
    api.status.mockImplementation(value => { signal = value; return pending.promise })
    const view = render(<ReadinessProvider api={api}><Consumer /></ReadinessProvider>)
    await waitFor(() => expect(signal).toBeDefined())
    view.unmount(); expect(signal?.aborted).toBe(true)
  })
  it("separates artifact failure from connectivity", async () => {
    const data = fixture(); if (!data.status.readiness) throw new Error("fixture")
    data.status.readiness.model_artifact_available = false; data.status.model_load_state = "UNAVAILABLE"
    render(<ReadinessProvider api={mockApi(data)}><Consumer /></ReadinessProvider>)
    expect(await screen.findByText("Model unavailable")).toBeInTheDocument()
    expect(screen.getByTestId("phase")).toHaveTextContent("connected")
  })
  it("handles ready artifact but failed model loading", async () => {
    const data = fixture(); data.status.model_load_state = "UNAVAILABLE"
    render(<ReadinessProvider api={mockApi(data)}><Consumer /></ReadinessProvider>)
    expect(await screen.findByText("Model unavailable")).toBeInTheDocument()
  })
  it("keeps structured contract failures separate from lost connectivity", async () => {
    const api = mockApi(); api.status.mockRejectedValueOnce(new ApiError("CONTRACT_UNAVAILABLE", "Contract unavailable", 503, "Restore contracts"))
    render(<ReadinessProvider api={api}><Consumer /></ReadinessProvider>)
    expect(await screen.findByText("Readiness unavailable")).toBeInTheDocument()
    expect(screen.getByTestId("phase")).toHaveTextContent("error")
  })
  it("has no stale model-ready indicator after disconnection", async () => {
    const api = mockApi(); const data = fixture(); data.status.model_load_state = "LOADED"; api.status.mockResolvedValue(data.status)
    render(<ReadinessProvider api={api} pollMs={25}><Consumer /></ReadinessProvider>)
    await screen.findByText("Model loaded")
    api.health.mockRejectedValue(new ApiError("NETWORK_ERROR", "Offline", null, "Retry"))
    await screen.findByText("Backend unavailable")
    expect(screen.queryByText("Model loaded")).not.toBeInTheDocument()
  })
})
