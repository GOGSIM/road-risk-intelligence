import { describe, expect, it } from "vitest"
import { issuedDate, RequestGate, validateGeography, validateKView, validatePrediction } from "./contracts"
import { geography, prediction } from "./test-fixtures"

describe("Risk Explorer contract boundaries", () => {
  it("keeps ISO calendar dates across leap-day and year boundaries", () => {
    expect(issuedDate("2020-03-01")).toBe("2020-02-29"); expect(issuedDate("2019-01-01")).toBe("2018-12-31")
    expect(issuedDate("2020-02-30")).toBeNull()
  })
  it("invalidates ignored-abort responses with a generation token", () => {
    const gate = new RequestGate(); const first = gate.start(); const second = gate.start()
    expect(first.signal.aborted).toBe(true); expect(first.current()).toBe(false); expect(second.current()).toBe(true)
    gate.cancel(); expect(second.current()).toBe(false)
  })
  it("requires exact 666-row string identities and WGS84 geometry", () => {
    expect(validatePrediction(prediction(), validateGeography(geography())).ranking[0]?.intersection_id).toBe("0000001")
    const bad = geography(); bad.features[1]!.properties.intersection_id = bad.features[0]!.properties.intersection_id
    expect(() => validateGeography(bad)).toThrow()
    const missing = prediction(); missing.ranking.pop(); expect(() => validatePrediction(missing)).toThrow()
    const foreign = prediction(); foreign.ranking[0]!.intersection_id = "9999999"
    expect(() => validatePrediction(foreign, geography())).toThrow()
  })
  it("rejects non-finite coordinates and prediction scores", () => {
    const geo = geography(); geo.features[0]!.geometry.coordinates[0] = NaN; expect(() => validateGeography(geo)).toThrow()
    const result = prediction(); result.ranking[0]!.score = Infinity; expect(() => validatePrediction(result)).toThrow()
  })
  it("rejects a TOP-K response that changes identity, scores or ranks", () => {
    expect(validateKView(prediction(), prediction("2019-01-02", 5)).top_k).toBe(5)
    expect(() => validateKView(prediction(), prediction("2019-01-03", 5))).toThrow()
    const changed = prediction("2019-01-02", 5); changed.ranking[0]!.score += 0.1
    expect(() => validateKView(prediction(), changed)).toThrow()
  })
})
