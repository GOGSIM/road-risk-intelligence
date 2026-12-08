import { act, renderHook } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"
import { ApiError } from "@/api/client"
import { deferred } from "@/test/fixtures"
import { MemoryCache } from "./memory-cache"
import { useResource } from "./use-resource"

describe("bounded session detail cache", () => {
  it("evicts the least recently used entry and freezes nested values", () => {
    const cache = new MemoryCache<{ nested: { score: number } }>(2)
    cache.set("a",{nested:{score:1}}); cache.set("b",{nested:{score:2}}); cache.get("a"); cache.set("c",{nested:{score:3}})
    expect(cache.size).toBe(2); expect(cache.get("b")).toBeUndefined(); expect(Object.isFrozen(cache.get("a")?.nested)).toBe(true)
  })
  it("expires cached identities instead of retaining values forever", () => {
    const now = vi.spyOn(Date,"now").mockReturnValue(100)
    const cache = new MemoryCache<number>(2,1000); cache.set("a",1); now.mockReturnValue(1100)
    expect(cache.get("a")).toBeUndefined(); expect(cache.size).toBe(0)
  })
  it("shows already loaded data immediately and still revalidates it", async () => {
    const cache = new MemoryCache<string>(); cache.set("applied:id:k","verified cached")
    const pending = deferred<string>(); const load = vi.fn(()=>pending.promise)
    const { result } = renderHook(()=>useResource("applied:id:k",load,cache))
    expect(result.current.value).toBe("verified cached"); expect(result.current.loading).toBe(false); expect(result.current.refreshing).toBe(true)
    expect(load).toHaveBeenCalledOnce(); await act(async()=>pending.resolve("revalidated"))
    expect(result.current.value).toBe("revalidated"); expect(result.current.refreshing).toBe(false)
  })
  it("drops cached data when the backend rejects an expired prediction", async () => {
    const cache = new MemoryCache<string>(); cache.set("old","cached")
    const pending = deferred<string>(); const load=()=>pending.promise
    const { result }=renderHook(()=>useResource("old",load,cache))
    await act(async()=>pending.reject(new ApiError("PREDICTION_UNKNOWN","Reapply",404,"Reapply")))
    expect(result.current.value).toBeNull(); expect(result.current.error?.status).toBe(404); expect(cache.get("old")).toBeUndefined()
  })
})
