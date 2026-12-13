import { defineConfig } from "@playwright/test"
import { fileURLToPath } from "node:url"

const evidenceSuffix = process.env.ROAD_RISK_E2E_EVIDENCE_SUFFIX ?? ""
if (evidenceSuffix && !/^continuation-\d+$/.test(evidenceSuffix)) throw new Error("Use an isolated APP-10 continuation evidence suffix")
const evidence = fileURLToPath(new URL(`../.runtime/verification/app10/${evidenceSuffix}/`, import.meta.url))
const batch = ["performance", "corrections"].includes(process.env.ROAD_RISK_E2E_BATCH ?? "") ? process.env.ROAD_RISK_E2E_BATCH : "full"
const basemapMode = process.env.ROAD_RISK_BASEMAP_TEST_MODE === "fixture" ? "fixture" : "live"
export default defineConfig({
  testDir: "./e2e", fullyParallel: false, workers: 1, retries: 0,
  timeout: 180000, expect: { timeout: 15000 },
  metadata:{basemapMode,applicationMode:process.env.ROAD_RISK_E2E_MODE === "development" ? "development" : "production"},
  outputDir: `${evidence}/test-results-${batch}-${basemapMode}`,
  reporter: [["list"], ["json", { outputFile: `${evidence}/playwright-${batch}-${basemapMode}.json` }]],
  use: { baseURL: process.env.ROAD_RISK_E2E_MODE === "development" ? "http://127.0.0.1:5173" : "http://127.0.0.1:8000", browserName: "chromium", trace: "on" },
})
