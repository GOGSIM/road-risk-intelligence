/** Clearly synthetic contract fixtures; never official predictions or evidence. */
import { vi } from "vitest"
import type { FoundationApi } from "@/api/client"
import { workflowNames, type FoundationSnapshot, type Snapshot, type Workflow } from "@/api/types"

export function fixture(): FoundationSnapshot {
  const artifact: Snapshot = { local_path: "artifacts/synthetic.joblib", status: "READY", expected_sha256: "0".repeat(64), actual_sha256: "0".repeat(64), next_action: null }
  const workflows: Record<string, Workflow> = Object.fromEntries(workflowNames.map(name => [name, { status: "READY", scope: `Synthetic ${name}`, next_action: null }]))
  return {
    health: { status: "alive", application_version: "test" },
    status: { application_version: "test", model_version: "synthetic_fixture", mode: "historical", model_load_state: "NOT_LOADED", reasons: [], storage: { runtime: ".runtime", experiments: "experiments/user" }, readiness: { raw_datasets: [{ ...artifact, local_path: "data/raw/synthetic.csv" }], processed_datasets: [{ ...artifact, local_path: "data/processed/synthetic.csv" }], workflows, geography: { status: "READY" }, model_artifact_available: true, model_artifact: artifact, publication_note: "Synthetic fixture; no publication clearance." } },
    models: { models: [{ model_version: "synthetic_fixture", estimator: "LogisticRegression", original_features: 20, transformed_features: 37, cohort_size: 666, horizon_days: 1, training_year: 2017, calibration_year: 2018, artifact, ranking_methods: ["model", "historical"], baseline_is_classifier: false, custom_families_are_inference_artifacts: false }] },
  }
}
export function mockApi(snapshot = fixture()) {
  return { health: vi.fn<FoundationApi["health"]>().mockResolvedValue(snapshot.health), status: vi.fn<FoundationApi["status"]>().mockResolvedValue(snapshot.status), models: vi.fn<FoundationApi["models"]>().mockResolvedValue(snapshot.models) }
}
export function deferred<T>() {
  let resolve!: (value: T) => void
  let reject!: (error: unknown) => void
  const promise = new Promise<T>((yes, no) => { resolve = yes; reject = no })
  return { promise, resolve, reject }
}
