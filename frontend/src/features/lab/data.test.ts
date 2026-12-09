import { describe, expect, it } from "vitest"
import type { Schemas } from "@/api/types"
import { checkedCurves, groupName, integer, metric, number, percent, probabilityRow, table, text } from "./data"

describe("research display semantics", () => {
  it("retains undefined values as N/A and keeps probability/count/AP formats distinct", () => {
    expect(metric(null)).toBe("N/A"); expect(metric(0)).toBe("0.0000"); expect(percent(0.01)).toBe("1.00%"); expect(integer(666)).toBe("666"); expect(number({ x: null }, "x")).toBeNull(); expect(number({ x: Infinity }, "x")).toBeNull(); expect(text({}, "absent")).toBe("N/A")
  })
  it("selects raw/calibrated report rows without inventing holdout comparisons", () => {
    const bundle: Schemas["ReportBundle"] = { tables: [{ source: "reports/ottawa/final_test_metrics_2019.csv", fingerprint: "synthetic", rows: [{ model: "LogisticRegression_Raw", brier_score: 0.2 }, { model: "LogisticRegression_Calibrated", brier_score: 0.01 }, { model: "HistoricalRisk_365d", brier_score: null }] }], limitations: [] }
    expect(probabilityRow(bundle, 2019, "raw")?.brier_score).toBe(0.2); expect(probabilityRow(bundle, 2019, "calibrated")?.brier_score).toBe(0.01); expect(probabilityRow(bundle, 2020, "raw")).toBeNull(); expect(table(bundle, "nonexistent.csv")).toBeNull()
  })
  it("rejects wrong period/kind/binning identities", () => {
    const value: Schemas["Curves"] = { period: 2019, probability_kind: "raw", provenance: "synthetic fixture only", fingerprint: "fixture", binning_column: "calibrated_probability", curves: { precision_recall: null, roc: null, calibration: null }, reliability: [], limitations: [] }
    expect(checkedCurves(value, 2019, "raw")).toBe(value)
    expect(() => checkedCurves(value, 2020, "raw")).toThrow("identity")
    expect(() => checkedCurves(value, 2019, "calibrated")).toThrow("identity")
    expect(() => checkedCurves({ ...value, period: 2018 }, 2018, "raw")).toThrow("identity")
    expect(checkedCurves({ ...value, period: 2018, binning_column: "raw_logit" }, 2018, "raw").binning_column).toBe("raw_logit")
  })
  it("maps saved diagnostic group identifiers without changing registry membership", () => { expect(groupName("collision_history")).toBe("Collision History"); expect(groupName("Weather")).toBe("Weather") })
})
