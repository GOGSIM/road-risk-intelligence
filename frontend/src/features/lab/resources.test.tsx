import { act, renderHook, waitFor } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"
import { ApiError } from "@/api/client"
import { deferred } from "@/test/fixtures"
import { LabCache, useLabResource } from "./resources"

describe("bounded research request ownership", () => {
  it("deduplicates concurrent and immediate StrictMode-style subscribers", async () => {
    const cache = new LabCache(), pending = deferred<number>(), load = vi.fn(() => pending.promise)
    const first = cache.acquire("curves:2019", load); first.release()
    const second = cache.acquire("curves:2019", load)
    await Promise.resolve(); expect(load).toHaveBeenCalledTimes(1)
    pending.resolve(19); expect(await second.promise).toBe(19); second.release()
    expect(cache.acquire("curves:2019", load).value).toBe(19)
  })
  it("bounds curve memory to two responses and aggregate memory to twelve", async () => {
    const cache = new LabCache()
    for (let i = 0; i < 8; i++) { const item = cache.acquire(`curves:${i}`, async () => i); await item.promise; item.release() }
    expect(cache.size).toBe(2)
    for (let i = 0; i < 20; i++) { const item = cache.acquire(`report:${i}`, async () => i); await item.promise; item.release() }
    expect(cache.size).toBe(14)
  })
  it("aborts an orphaned request and does not retain an ignored-abort response", async () => {
    const cache = new LabCache(), pending = deferred<number>(); let signal: AbortSignal | undefined
    const request = cache.acquire("curves:old", async value => { signal = value; return pending.promise })
    await Promise.resolve(); request.release(); await Promise.resolve()
    expect(signal?.aborted).toBe(true); pending.resolve(1); await request.promise
    expect(cache.size).toBe(0)
  })
  it("does not cache missing resources forever; retries restore availability", async () => {
    const cache = new LabCache()
    await expect(cache.acquire("report", async () => { throw new Error("missing") }).promise).rejects.toThrow("missing")
    expect(await cache.acquire("report", async () => 1).promise).toBe(1)
  })
  it("expires cached identities and explicitly invalidates on refresh", async () => {
    const cache = new LabCache(10), now = vi.spyOn(Date, "now").mockReturnValue(100)
    await cache.acquire("report", async () => 1).promise; now.mockReturnValue(111)
    expect(await cache.acquire("report", async () => 2).promise).toBe(2)
    cache.clear(); expect(cache.size).toBe(0); now.mockRestore()
  })
  it("hides old periods synchronously and rejects late responses even if cancellation is ignored", async () => {
    const cache = new LabCache(), old = deferred<number>(), next = deferred<number>()
    const { result, rerender } = renderHook(({ period }) => useLabResource(cache, `curves:${period}`, () => period === 2019 ? old.promise : next.promise), { initialProps: { period: 2019 } })
    rerender({ period: 2020 }); expect(result.current.value).toBeNull()
    await act(async () => { next.resolve(2020) }); await waitFor(() => expect(result.current.value).toBe(2020))
    await act(async () => { old.resolve(2019) }); expect(result.current.value).toBe(2020)
  })
  it("keeps independent resource errors and supports retry without page reload", async () => {
    const cache = new LabCache(), load = vi.fn().mockRejectedValueOnce(new ApiError("RESOURCE_MISSING", "Missing", 503, "Restore report")).mockResolvedValue(7)
    const { result } = renderHook(() => useLabResource<number>(cache, "report", load))
    await waitFor(() => expect(result.current.error?.code).toBe("RESOURCE_MISSING"))
    act(() => result.current.retry()); await waitFor(() => expect(result.current.value).toBe(7))
    expect(result.current.error).toBeNull()
  })
})
