import type { Schemas } from "@/api/types"
export type Options = Schemas["TrainingOptions"]
export type Family = Schemas["FamilyOption"]["family"]
export type Group = Schemas["CustomRequest"]["groups"][number]
export type Job = Schemas["Experiment"]
export const isActive = (job: Job) => ["QUEUED", "RUNNING", "CANCELLING"].includes(job.status)
export function defaults(options: Options, family: Family) {
  return Object.fromEntries(Object.entries(options.families.find(item => item.family === family)?.defaults ?? {}).map(([key, value]) => [key, value === null ? "none" : String(value)]))
}
export function selectedFeatures(options: Options, groups: Group[]) {
  return options.ordered_features.filter(feature => groups.includes(options.feature_groups[feature] as Group) && (!feature.startsWith("log_") || groups.includes("Nonlinear Transformations")))
}
export function configuration(options: Options, family: Family, values: Record<string, string>, groups: Group[], cv: boolean): Schemas["CustomRequest"] {
  if (!groups.length || new Set(groups).size !== groups.length) throw new Error("Select at least one distinct feature group.")
  if (groups.includes("Nonlinear Transformations") && !groups.some(group => group === "Traffic" || group === "Collision History")) throw new Error("Nonlinear transformations require Traffic or Collision History.")
  const option = options.families.find(item => item.family === family)
  if (!option) throw new Error("Choose a supported model family.")
  for (const field of option.parameters) {
    const value = values[field.name]
    if (field.nullable && value === "none") continue
    if (field.kind === "choice") { if (!(field.choices ?? []).includes(value ?? "")) throw new Error(`Invalid ${field.name}.`); continue }
    const number = Number(value)
    if (!value || !Number.isFinite(number) || field.kind === "integer" && !Number.isInteger(number) || field.minimum !== null && field.minimum !== undefined && number < field.minimum || field.maximum !== null && field.maximum !== undefined && number > field.maximum || ["C", "learning_rate"].includes(field.name) && number <= 0) throw new Error(`Invalid bounded parameter: ${field.name}.`)
  }
  const depth = values.max_depth === "none" ? null : Number(values.max_depth)
  const weight = values.class_weight === "none" ? null : "balanced"
  const base = { mode: "custom" as const, groups, temporal_cv: cv }
  switch (family) {
    case "logistic_regression": return { ...base, configuration: { family, parameters: { C: Number(values.C), class_weight: weight, max_iter: Number(values.max_iter) } } }
    case "decision_tree": return { ...base, configuration: { family, parameters: { max_depth: depth, min_samples_leaf: Number(values.min_samples_leaf), class_weight: weight } } }
    case "random_forest": return { ...base, configuration: { family, parameters: { n_estimators: Number(values.n_estimators), max_depth: depth, min_samples_leaf: Number(values.min_samples_leaf), class_weight: values.class_weight === "balanced_subsample" ? "balanced_subsample" : weight } } }
    case "hist_gradient_boosting": return { ...base, configuration: { family, parameters: { learning_rate: Number(values.learning_rate), max_iter: Number(values.max_iter), max_leaf_nodes: Number(values.max_leaf_nodes), l2_regularization: Number(values.l2_regularization) } } }
  }
}
