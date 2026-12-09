import { readFileSync, mkdirSync, writeFileSync } from "node:fs"
import { dirname, resolve } from "node:path"
import { fileURLToPath } from "node:url"
import { spawnSync } from "node:child_process"

const frontend = resolve(dirname(fileURLToPath(import.meta.url)), "..")
const root = resolve(frontend, "..")
const python = resolve(root, process.platform === "win32" ? ".venv-backend/Scripts/python.exe" : ".venv-backend/bin/python")
const result = spawnSync(python, ["-c", "import json;from backend.app import create_app;print(json.dumps(create_app().openapi()))"], { cwd: root, encoding: "utf8" })
if (result.status !== 0) throw new Error(`Backend schema generation failed. Install the documented backend environment first. ${result.stderr}`)
const schema = JSON.parse(result.stdout)
if (Object.keys(schema.paths).length !== 31) throw new Error("Backend route count changed; review frontend contracts before regeneration.")
const folder = resolve(root, ".runtime/verification/app08")
mkdirSync(folder, { recursive: true })
const input = resolve(folder, "openapi.json")
writeFileSync(input, JSON.stringify(schema, null, 2))
const packageRoot = resolve(frontend, "node_modules/openapi-typescript")
const metadata = JSON.parse(readFileSync(resolve(packageRoot, "package.json"), "utf8"))
const bin = typeof metadata.bin === "string" ? metadata.bin : metadata.bin["openapi-typescript"]
if (typeof bin !== "string") throw new Error("openapi-typescript CLI entry is missing")
const output = resolve(frontend, "src/api/schema.generated.ts")
mkdirSync(dirname(output), { recursive: true })
const generated = spawnSync(process.execPath, [resolve(packageRoot, bin), input, "--output", output], { cwd: frontend, stdio: "inherit" })
if (generated.status !== 0) process.exit(generated.status ?? 1)
