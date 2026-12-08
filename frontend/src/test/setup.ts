import "@testing-library/jest-dom/vitest"
import { cleanup } from "@testing-library/react"
import { afterEach, vi } from "vitest"

Object.defineProperty(window, "matchMedia", { writable: true, value: (query: string) => ({ matches: false, media: query, onchange: null, addListener: vi.fn(), removeListener: vi.fn(), addEventListener: vi.fn(), removeEventListener: vi.fn(), dispatchEvent: () => false }) })
Object.defineProperty(window, "PointerEvent", { value: MouseEvent })
for (const name of ["scrollIntoView", "setPointerCapture", "releasePointerCapture"]) Object.defineProperty(Element.prototype, name, { configurable: true, value: vi.fn() })
Object.defineProperty(Element.prototype, "hasPointerCapture", { configurable: true, value: () => false })
class TestResizeObserver { observe() {} unobserve() {} disconnect() {} }
vi.stubGlobal("ResizeObserver", TestResizeObserver)
afterEach(() => { cleanup(); vi.useRealTimers(); window.location.hash = "" })
