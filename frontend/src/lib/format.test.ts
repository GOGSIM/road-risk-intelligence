import { describe, expect, it } from "vitest"
import { formatAP, formatCount, formatIsoDate, formatPercentile, formatProbability, validIsoDate } from "./format"

describe("research display semantics", () => {
  it("keeps probabilities, counts, percentile and AP distinct", () => {
    expect(formatProbability(.0564)).toBe("5.64%")
    expect(formatCount(666)).toBe("666")
    expect(formatPercentile(.87)).toBe("87th percentile")
    expect(formatAP(.0564)).toBe("0.0564")
    expect(formatCount(0)).toBe("0")
  })
  it.each([null, undefined, Number.NaN, Number.POSITIVE_INFINITY])("shows undefined values as N/A (%s)", value => {
    expect(formatProbability(value)).toBe("N/A"); expect(formatCount(value)).toBe("N/A"); expect(formatAP(value)).toBe("N/A"); expect(formatPercentile(value)).toBe("N/A")
  })
  it.each(["2020-02-29", "2019-01-02", "2020-12-31"])("keeps ISO calendar dates independent of timezone (%s)", value => {
    expect(validIsoDate(value)).toBe(true)
    expect(formatIsoDate(value)).toMatch(new RegExp(value.slice(0, 4)))
  })
  it.each(["2019-02-29", "2020-2-29", "2020-13-01", "2020-02-29T00:00:00Z", ""])("rejects invalid/non-ISO date (%s)", value => { expect(validIsoDate(value)).toBe(false); expect(formatIsoDate(value)).toBe("N/A") })
  it("does not reinterpret invalid count/probability values", () => { expect(formatCount(.4)).toBe("N/A"); expect(formatProbability(20)).toBe("N/A"); expect(formatAP(-1)).toBe("N/A") })
})
