import { defineConfig } from "@playwright/test"
import { fileURLToPath } from "node:url"

const evidence = fileURLToPath(new URL("../.runtime/verification/app05/", import.meta.url))
export default defineConfig({
  testDir: "./e2e", fullyParallel: false, workers: 1, retries: 0,
  timeout: 120000, expect: { timeout: 15000 },
  outputDir: `${evidence}/test-results`,
  reporter: [["list"], ["json", { outputFile: `${evidence}/playwright-results.json` }]],
  use: { baseURL: "http://127.0.0.1:5173", browserName: "chromium", trace: "retain-on-failure" },
})
