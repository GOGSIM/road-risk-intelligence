import { describe, expect, it } from "vitest"
import { configuration, defaults, selectedFeatures, type Options } from "./form"

export const options: Options = { families: [{ family: "logistic_regression", defaults: { C: .1, max_iter: 1000, class_weight: "balanced" }, parameters: [{ name: "C", kind: "number", minimum: 0, maximum: 1e6, nullable: false }, { name: "max_iter", kind: "integer", minimum: 1, maximum: 5000, nullable: false }, { name: "class_weight", kind: "choice", choices: [null, "balanced"], nullable: true }] }], groups: ["Traffic", "Calendar", "Nonlinear Transformations"], feature_groups: { aadt: "Traffic", month: "Calendar", log_aadt: "Traffic" }, ordered_features: ["month", "aadt", "log_aadt"], frozen_configuration: {}, readiness: {}, protocol: {}, limits: {} }
describe("fixed-protocol training form", () => {
  it("uses backend defaults and preserves frozen feature order", () => {
    expect(defaults(options, "logistic_regression")).toEqual({ C: "0.1", max_iter: "1000", class_weight: "balanced" })
    expect(selectedFeatures(options, ["Traffic", "Nonlinear Transformations", "Calendar"])).toEqual(options.ordered_features)
    expect(selectedFeatures(options, ["Traffic"])).toEqual(["aadt"])
  })
  it("builds a typed raw custom request with fixed protocol and optional CV", () => {
    expect(configuration(options, "logistic_regression", defaults(options, "logistic_regression"), ["Traffic"], true)).toEqual({ mode: "custom", configuration: { family: "logistic_regression", parameters: { C: .1, class_weight: "balanced", max_iter: 1000 } }, groups: ["Traffic"], temporal_cv: true })
  })
  it.each(["0", "NaN", "Infinity", "-1", "1000001"])("rejects invalid C %s", value => {
    expect(() => configuration(options, "logistic_regression", { ...defaults(options, "logistic_regression"), C: value }, ["Traffic"], false)).toThrow()
  })
  it("rejects empty/duplicate/nonlinear groups and unsupported weight", () => {
    for (const groups of [[], ["Traffic", "Traffic"], ["Nonlinear Transformations"]] as const) expect(() => configuration(options, "logistic_regression", defaults(options, "logistic_regression"), [...groups], false)).toThrow()
    expect(() => configuration(options, "logistic_regression", { ...defaults(options, "logistic_regression"), class_weight: "auto" }, ["Traffic"], false)).toThrow()
  })
})
