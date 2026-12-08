import { describe, expect, it, vi } from "vitest"
import { ApiClient, ApiError, localBaseUrl } from "./client"
import { fixture } from "@/test/fixtures"

const json = (value: unknown, status = 200) => new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } })

describe("typed local API boundary", () => {
  it("validates all three foundation responses", async () => {
    const data = fixture(); const fetcher = vi.fn<typeof fetch>().mockResolvedValueOnce(json(data.health)).mockResolvedValueOnce(json(data.status)).mockResolvedValueOnce(json(data.models))
    const api = new ApiClient("", fetcher)
    expect(await api.health()).toEqual(data.health); expect(await api.status()).toEqual(data.status); expect(await api.models()).toEqual(data.models)
    expect(fetcher.mock.calls.map(call => call[0])).toEqual(["/health", "/api/v1/status", "/api/v1/models"])
  })
  it("rejects malformed success payloads", async () => {
    const api = new ApiClient("", vi.fn<typeof fetch>().mockResolvedValue(json({ status: "looks-ready" })))
    await expect(api.health()).rejects.toMatchObject({ code: "CONTRACT_MISMATCH" })
  })
  it("preserves structured backend errors", async () => {
    const body = { code: "RESOURCE_MISSING", message: "Inputs missing", details: { workflow: "synthetic" }, next_action: "Prepare local data" }
    const api = new ApiClient("", vi.fn<typeof fetch>().mockResolvedValue(json(body, 503)))
    await expect(api.status()).rejects.toMatchObject({ code: body.code, status: 503, nextAction: body.next_action })
  })
  it("handles non-JSON HTTP errors and network failures", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValueOnce(new Response("proxy unavailable", { status: 502 })).mockRejectedValueOnce(new TypeError("network"))
    const api = new ApiClient("", fetcher)
    await expect(api.health()).rejects.toMatchObject({ code: "HTTP_ERROR", status: 502 })
    await expect(api.health()).rejects.toMatchObject({ code: "NETWORK_ERROR", status: null })
  })
  it("honors cancellation", async () => {
    const controller = new AbortController()
    const fetcher = vi.fn<typeof fetch>().mockImplementation((_input, init) => new Promise((_resolve, reject) => init?.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")))))
    const pending = new ApiClient("", fetcher).health(controller.signal)
    controller.abort()
    await expect(pending).rejects.toHaveProperty("name", "AbortError")
  })
  it("uses bounded timeout instead of waiting indefinitely", async () => {
    vi.useFakeTimers()
    const fetcher = vi.fn<typeof fetch>().mockImplementation((_input, init) => new Promise((_resolve, reject) => init?.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")))))
    const pending = new ApiClient("", fetcher, 100).health()
    const check = expect(pending).rejects.toMatchObject({ code: "TIMEOUT" })
    await vi.advanceTimersByTimeAsync(101); await check
  })
  it("keeps IDs as strings and outcomes opt-in in CSV requests", async () => {
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response("intersection_id\r\n0012421\r\n", { headers: { "Content-Type": "text/csv", "Content-Disposition": 'attachment; filename="ottawa.csv"' } }))
    const result = await new ApiClient("", fetcher).exportCsv({ prediction_id: "p_" + "0".repeat(32), scope: "selected", intersection_id: "0012421", include_outcomes: false })
    expect(result.filename).toBe("ottawa.csv")
    expect(String(fetcher.mock.calls[0]?.[0])).toContain("intersection_id=0012421")
    expect(String(fetcher.mock.calls[0]?.[0])).toContain("include_outcomes=false")
  })
  it.each(["https://example.com", "http://user:pass@localhost:8000", "http://127.0.0.1:8000/other", "http://localhost.evil.example:8000"])("rejects nonlocal/misconfigured base URL (%s)", value => { expect(() => localBaseUrl(value)).toThrow() })
  it("accepts only explicit local origins or the same-origin proxy", () => { expect(localBaseUrl("")).toBe(""); expect(localBaseUrl("http://127.0.0.1:8000")).toBe("http://127.0.0.1:8000") })
  it("does not expose raw failure objects as UI errors", () => { const error = new ApiError("NETWORK_ERROR", "Unavailable", null, "Retry"); expect(error.message).toBe("Unavailable"); expect(error.nextAction).toBe("Retry") })
})
