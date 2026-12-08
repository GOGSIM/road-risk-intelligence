import type { components, paths } from "./schema.generated"

export type Schemas = components["schemas"]
export type Health = Schemas["Health"]
export type Status = Schemas["Status"]
export type Models = Schemas["Models"]
export type Readiness = Schemas["Readiness"]
export type Workflow = Schemas["WorkflowStatus"]
export type Snapshot = Schemas["SnapshotStatus"]
export type Model = Schemas["ModelInfo"]
export type BackendError = Schemas["ErrorResponse"]
export type FoundationSnapshot = { health: Health; status: Status; models: Models }
export type QueryFor<P extends keyof paths> = paths[P] extends { get: { parameters: { query?: infer Q } } } ? Q : never

export const workflowNames = ["official_inference_2019", "official_inference_2020", "model_lab_analytics", "official_retraining", "custom_experiments", "full_research_reproduction_inputs", "geographic_visualization"] as const
export type WorkflowName = (typeof workflowNames)[number]

export const workflowLabels: Record<WorkflowName, string> = {
  official_inference_2019: "2019 · Independent test replay",
  official_inference_2020: "2020 · Stress test replay",
  model_lab_analytics: "Aggregate research analytics",
  official_retraining: "Official reproduction inputs",
  custom_experiments: "Custom experiment inputs",
  full_research_reproduction_inputs: "Raw research inputs",
  geographic_visualization: "Geographic metadata",
}
