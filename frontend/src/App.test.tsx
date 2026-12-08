import { fireEvent, render, screen, within, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { describe, expect, it } from "vitest"
import App from "./App"
import { ReadinessProvider } from "@/hooks/readiness"
import { mockApi, fixture } from "@/test/fixtures"
import { ApiError } from "@/api/client"

function mount(api = mockApi()) { render(<ReadinessProvider api={api} pollMs={60000}><App /></ReadinessProvider>); return api }
describe("foundation application", () => {
  it("navigates both workspaces and all five sections without requesting other API data", async () => {
    const user = userEvent.setup(); const api = mount()
    await screen.findByRole("button", { name: "View readiness: Ready to load" })
    expect(screen.getByRole("button", { name: "Run prediction" })).toBeDisabled()
    expect(screen.getByLabelText("Target date")).toBeDisabled()
    await user.click(screen.getByRole("link", { name: "Model Lab" }))
    expect(await screen.findByRole("heading", { name: "Model overview" })).toBeVisible()
    for (const section of ["Experiments", "Features", "Calibration", "Validation", "Overview"]) {
      await user.click(within(screen.getByRole("navigation", { name: "Model Lab sections" })).getByRole("link", { name: section }))
      await waitFor(() => expect(window.location.hash).toBe(`#model-lab/${section.toLowerCase()}`))
    }
    await user.click(screen.getByRole("link", { name: "Risk Explorer" }))
    expect(await screen.findByRole("heading", { name: "Historical risk workspace" })).toBeVisible()
    expect(api.health).toHaveBeenCalledTimes(1); expect(api.status).toHaveBeenCalledTimes(1); expect(api.models).toHaveBeenCalledTimes(1)
  })
  it("supports keyboard navigation and a skip link without changing the route", async () => {
    window.location.hash = "#model-lab/features"
    const user = userEvent.setup(); mount(); await screen.findByRole("heading", { name: "Features" })
    await user.tab(); expect(screen.getByRole("link", { name: "Skip to workspace" })).toHaveFocus()
    await user.keyboard("{Enter}"); expect(screen.getByRole("main")).toHaveFocus()
    expect(window.location.hash).toBe("#model-lab/features")
    const risk = screen.getByRole("link", { name: "Risk Explorer" }); risk.focus(); await user.keyboard("{Enter}")
    expect(await screen.findByRole("heading", { name: "Historical risk workspace" })).toBeVisible()
    await user.click(screen.getByRole("link", { name: "Model Lab" }))
    expect(await screen.findByRole("heading", { name: "Features" })).toBeVisible()
  })
  it("returns focus after About and setup dialogs close", async () => {
    const user = userEvent.setup(); mount(); await screen.findByRole("button", { name: "View readiness: Ready to load" })
    const about = screen.getByRole("button", { name: "About this workspace" }); await user.click(about)
    expect(screen.getByRole("dialog", { name: "Historical research, local workspace" })).toBeVisible()
    await user.keyboard("{Escape}"); await waitFor(() => expect(about).toHaveFocus())
    const setup = screen.getByRole("button", { name: "Setup instructions" }); await user.click(setup)
    expect(screen.getByRole("dialog")).toBeVisible(); await user.keyboard("{Escape}")
    await waitFor(() => expect(setup).toHaveFocus())
  })
  it("filters actual workflow and dataset readiness with accessible controls", async () => {
    const user = userEvent.setup(); mount(); const opener = await screen.findByRole("button", { name: "View readiness: Ready to load" })
    await user.click(opener); const drawer = screen.getByRole("dialog", { name: "Local readiness" })
    expect(within(drawer).getByText("Not loaded · expected")).toBeVisible()
    await user.click(within(drawer).getByRole("checkbox", { name: "Show only issues" }))
    expect(within(drawer).getByText("No matching workflows")).toBeVisible()
    await user.click(within(drawer).getByRole("checkbox", { name: "Show only issues" }))
    await user.type(within(drawer).getByRole("searchbox", { name: "Filter readiness" }), "2019")
    expect(within(drawer).getByRole("table")).toHaveTextContent("2019")
    expect(within(drawer).getByRole("table")).not.toHaveTextContent("2020")
    await user.clear(within(drawer).getByRole("searchbox"))
    await user.click(within(drawer).getByRole("radio", { name: "Files" }))
    expect(within(drawer).getByRole("table", { name: "Dataset readiness" })).toBeVisible()
    const checks = within(drawer).getByRole("switch", { name: "Automatic connection checks" })
    expect(checks).toBeChecked(); await user.click(checks); expect(checks).not.toBeChecked()
    await user.click(within(drawer).getByRole("button", { name: "What these checks mean" }))
    expect(within(drawer).getByText(/Canonical hash mismatches/)).toBeVisible()
    await user.keyboard("{Escape}"); await waitFor(() => expect(opener).toHaveFocus())
  })
  it("recovers an unavailable backend through the visible Retry control", async () => {
    const api = mockApi(); api.health.mockRejectedValueOnce(new ApiError("NETWORK_ERROR", "Unavailable", null, "Start and retry"))
    const user = userEvent.setup(); mount(api)
    expect(await screen.findByRole("alert")).toHaveTextContent("Backend unavailable")
    await user.click(screen.getByRole("button", { name: "Retry" }))
    expect(await screen.findByRole("button", { name: "View readiness: Ready to load" })).toBeVisible()
  })
  it("shows partial data readiness independently of analytics and model loading", async () => {
    const data = fixture(); if (!data.status.readiness) throw new Error("fixture")
    data.status.readiness.workflows.official_inference_2019 = { status: "PREPARATION_REQUIRED" }
    mount(mockApi(data))
    expect(await screen.findByRole("button", { name: "View readiness: Data missing" })).toBeVisible()
    expect(screen.getByText("Partial readiness")).toBeVisible()
    expect(screen.getByText(/Aggregate analytics inputs are available/)).toBeVisible()
  })
  it("falls back safely from unknown hashes", async () => {
    window.location.hash = "#unknown/path"; mount()
    expect(await screen.findByRole("heading", { name: "Historical risk workspace" })).toBeVisible()
    fireEvent(window, new HashChangeEvent("hashchange"))
    expect(screen.queryByRole("heading", { name: "Model overview" })).not.toBeInTheDocument()
  })
})
