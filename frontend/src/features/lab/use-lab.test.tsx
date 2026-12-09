/** Synthetic contracts exercise lifecycle only; browser verification uses research data. */
import { act, renderHook, waitFor } from "@testing-library/react"
import type { ReactNode } from "react"
import { describe, expect, it, vi } from "vitest"
import { ApiError } from "@/api/client"
import type { Schemas } from "@/api/types"
import { ReadinessProvider } from "@/hooks/readiness"
import { deferred, mockApi } from "@/test/fixtures"
import { useLab } from "./use-lab"
import type { LabApi } from "./resources"
import type { Kind, Period } from "./data"

const bundle: Schemas["ReportBundle"] = { tables: [], limitations: ["Synthetic unit fixture only"] }
const evaluation: Schemas["Evaluation"] = { ...bundle, periods: [2018, 2019, 2020].map(evaluation_year => ({ evaluation_year, average_precision: 0.05, brier_score: 0.01 })) }
function curve(period: Period, kind: Kind): Schemas["Curves"] { return { period, probability_kind: kind, binning_column: period === 2018 ? "raw_logit" : "calibrated_probability", fingerprint: "synthetic", provenance: "synthetic unit fixture only", curves: { precision_recall: null, roc: null, calibration: null }, reliability: [], limitations: [] } }
function client() {
  return {
    evaluation: vi.fn<LabApi["evaluation"]>().mockResolvedValue(evaluation), curves: vi.fn<LabApi["curves"]>().mockImplementation(async query => curve(query?.period ?? 2019, query?.probability_kind ?? "calibrated")),
    coefficients: vi.fn<LabApi["coefficients"]>().mockResolvedValue({ coefficients: [], fingerprint: "synthetic", source: "synthetic", interpretation: "fixture", model_version: "synthetic_fixture" }),
    comparison: vi.fn<LabApi["comparison"]>().mockResolvedValue(bundle), experiments: vi.fn<LabApi["experiments"]>().mockResolvedValue(bundle), features: vi.fn<LabApi["features"]>().mockResolvedValue({ features: [], source: "synthetic", fingerprint: "synthetic" }),
    groupContributions: vi.fn<LabApi["groupContributions"]>().mockResolvedValue(bundle), validation: vi.fn<LabApi["validation"]>().mockResolvedValue(bundle), probabilityMetrics: vi.fn<LabApi["probabilityMetrics"]>().mockResolvedValue(bundle),
    evaluationTopK: vi.fn<LabApi["evaluationTopK"]>().mockResolvedValue({ period: 2019, results: [], theoretical_random_expectation: [], provenance: "synthetic" }), errors: vi.fn<LabApi["errors"]>().mockResolvedValue({ slices: [], limitations: [] }),
  }
}
function wrapper() { const foundation = mockApi(); return function Provider({ children }: { children: ReactNode }) { return <ReadinessProvider api={foundation} pollMs={60000}>{children}</ReadinessProvider> } }

describe("independent Model Lab resources", () => {
  it("does not request analytics while Risk Explorer is active", async () => {
    const api = client(); const { result } = renderHook(() => useLab("overview", false, api), { wrapper: wrapper() })
    await waitFor(() => expect(result.current.readiness.phase).toBe("connected"))
    for (const method of Object.values(api)) expect(method).not.toHaveBeenCalled()
  })
  it("commits lightweight KPI before even starting the pending heavy curves", async () => {
    const api = client(), heavy = deferred<Schemas["Curves"]>(); api.curves.mockReturnValue(heavy.promise)
    const { result } = renderHook(() => useLab("overview", true, api), { wrapper: wrapper() })
    await waitFor(() => expect(api.curves).toHaveBeenCalledTimes(1))
    expect(result.current.evaluation.value?.periods).toEqual(evaluation.periods); expect(result.current.curves.loading).toBe(true)
    expect(api.evaluation.mock.invocationCallOrder[0]).toBeLessThan(api.curves.mock.invocationCallOrder[0]!)
    await act(async () => heavy.resolve(curve(2019, "calibrated")))
  })
  it("protects period and probability kind together against ignored-abort responses", async () => {
    const api = client(), old = deferred<Schemas["Curves"]>(); api.curves.mockImplementation(async query => query?.period === 2019 ? old.promise : curve(query?.period ?? 2019, query?.probability_kind ?? "calibrated"))
    const { result } = renderHook(() => useLab("calibration", true, api), { wrapper: wrapper() })
    await waitFor(() => expect(api.curves).toHaveBeenCalledTimes(1))
    act(() => { result.current.setPeriod(2020); result.current.setKind("raw") })
    expect(result.current.curves.value).toBeNull()
    await waitFor(() => expect(result.current.curves.value?.period).toBe(2020))
    await act(async () => old.resolve(curve(2019, "calibrated")))
    expect(result.current.curves.value?.period).toBe(2020); expect(result.current.curves.value?.probability_kind).toBe("raw")
  })
  it("retains KPI when curves are unavailable and restores only that resource on Retry", async () => {
    const api = client(); api.curves.mockRejectedValueOnce(new ApiError("RESOURCE_MISSING", "References missing", 503, "Restore local data"))
    const { result } = renderHook(() => useLab("overview", true, api), { wrapper: wrapper() })
    await waitFor(() => expect(result.current.curves.error?.code).toBe("RESOURCE_MISSING"))
    expect(result.current.evaluation.value).toEqual(evaluation)
    act(() => result.current.curves.retry()); await waitFor(() => expect(result.current.curves.value?.period).toBe(2019))
    expect(api.evaluation).toHaveBeenCalledTimes(1); expect(api.curves).toHaveBeenCalledTimes(2)
  })
  it("changes evaluation K without new API calls or relabeling fixed TOP-20 diagnostics", async () => {
    const api = client(); const { result } = renderHook(() => useLab("validation", true, api), { wrapper: wrapper() })
    await waitFor(() => expect(result.current.topK.value).not.toBeNull())
    for (const k of [5, 10, 20, 50, 100]) act(() => result.current.setK(k))
    expect(api.evaluationTopK).toHaveBeenCalledTimes(1); expect(api.errors).toHaveBeenCalledTimes(1); expect(api.curves).toHaveBeenCalledTimes(1)
    expect(api.errors.mock.calls[0]?.[0]).toEqual({ period: 2019, dimension: "month" })
  })
})
