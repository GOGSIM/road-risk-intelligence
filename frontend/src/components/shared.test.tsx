import { useState } from "react"
import { fireEvent, render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { describe, expect, it, vi } from "vitest"
import { Button } from "./ui/button"
import { TooltipProvider } from "./ui/tooltip"
import { DateControl, ErrorState, IconButton, LoadingState, SearchInput, SegmentedControl, StateLabel } from "./shared"

describe("shared accessible controls", () => {
  it("provides names and disabled behavior for icon buttons", async () => {
    const onClick = vi.fn(); const user = userEvent.setup()
    render(<TooltipProvider><IconButton label="Refresh" disabled onClick={onClick}><span aria-hidden>R</span></IconButton></TooltipProvider>)
    await user.click(screen.getByRole("button", { name: "Refresh" })); expect(onClick).not.toHaveBeenCalled()
  })
  it("preserves text search and date values without timezone conversion", async () => {
    const user = userEvent.setup(); const onValue = vi.fn()
    render(<><SearchInput label="Find ID" /><DateControl label="Target date" value="2020-02-29" onValueChange={onValue} /></>)
    await user.type(screen.getByRole("searchbox", { name: "Find ID" }), "0000123")
    expect(screen.getByRole("searchbox")).toHaveValue("0000123")
    expect(screen.getByLabelText("Target date")).toHaveValue("2020-02-29")
    fireEvent.change(screen.getByLabelText("Target date"), { target: { value: "2020-03-01" } })
    expect(onValue).toHaveBeenCalledWith("2020-03-01")
  })
  it("supports keyboard roving and selection in segmented controls", async () => {
    function Control() { const [value, setValue] = useState("a"); return <SegmentedControl label="View" value={value} onChange={setValue} options={[{ value: "a", label: "First" }, { value: "b", label: "Second" }]} /> }
    const user = userEvent.setup(); render(<Control />)
    screen.getByRole("radio", { name: "First" }).focus()
    await user.keyboard("{ArrowRight} ")
    expect(screen.getByRole("radio", { name: "Second" })).toHaveFocus()
    expect(screen.getByRole("radio", { name: "Second" })).toHaveAttribute("aria-checked", "true")
  })
  it("exposes loading and error states with a working retry", async () => {
    const onRetry = vi.fn(); const user = userEvent.setup()
    render(<><LoadingState /><ErrorState title="Unavailable" message="Start local service" action={<Button onClick={onRetry}>Retry</Button>} /></>)
    expect(screen.getByLabelText("Checking local readiness")).toHaveAttribute("aria-busy", "true")
    expect(screen.getByRole("alert")).toHaveTextContent("Start local service")
    await user.click(screen.getByRole("button", { name: "Retry" })); expect(onRetry).toHaveBeenCalledOnce()
  })
  it("uses visible labels independently of status colors", () => {
    render(<><StateLabel value="READY" /><StateLabel value="HASH_MISMATCH" /><StateLabel /></>)
    expect(screen.getByText("Inputs ready")).toBeVisible(); expect(screen.getByText("Hash mismatch")).toBeVisible(); expect(screen.getByText("Not checked")).toBeVisible()
  })
})
