import { spawn, execFileSync, type ChildProcess } from "node:child_process"
import { createWriteStream, mkdirSync, readFileSync } from "node:fs"
import { createServer } from "node:net"
import { resolve, join } from "node:path"
import { fileURLToPath } from "node:url"

export const root = resolve(fileURLToPath(new URL("../..", import.meta.url)))
const evidenceSuffix = process.env.ROAD_RISK_E2E_EVIDENCE_SUFFIX ?? ""
if (evidenceSuffix && !/^continuation-\d+$/.test(evidenceSuffix)) throw new Error("Use an isolated APP-10 continuation evidence suffix")
export const evidence = join(root, ".runtime", "verification", "app10", evidenceSuffix)
export const integratedMode = process.env.ROAD_RISK_E2E_MODE !== "development"
export const uiOrigin = integratedMode ? "http://127.0.0.1:8000" : "http://127.0.0.1:5173"
const python = join(root, ".venv-backend", "Scripts", "python.exe")
mkdirSync(evidence, { recursive: true })
let logInstance = 0

async function free(port: number) {
  await new Promise<void>((done, reject) => {
    const server = createServer()
    server.once("error", () => reject(new Error(`Port ${port} is occupied. No foreign process will be stopped.`)))
    server.listen(port, "127.0.0.1", () => server.close(error => error ? reject(error) : done()))
  })
}
async function waitReady(url: string, process: ChildProcess) {
  const end = Date.now() + 30000
  while (Date.now() < end) {
    if (process.exitCode !== null) throw new Error(`Owned service exited: ${process.exitCode}`)
    try { if ((await fetch(url, { signal: AbortSignal.timeout(1000) })).ok) return } catch { /* Wait for owned listener. */ }
    await new Promise(done => setTimeout(done, 150))
  }
  throw new Error(`Owned service failed to start: ${url}`)
}

export class Services {
  readonly startupMs:number[]=[]
  private readonly logId = `${process.pid}-${++logInstance}`
  private backend: ChildProcess | undefined
  private vite: ChildProcess | undefined
  private sequence = 0
  private backendLog = ""
  private backendStarted = 0
  private integrated: import("./integrated-services").Integrated | undefined
  async startBackend(repo = root) {
    if (this.backend || this.integrated) throw new Error("An owned backend is already running")
    await free(8000)
    if (integratedMode && repo === root) {
      const { Integrated } = await import("./integrated-services")
      this.integrated = new Integrated(root,8000,{ ROAD_RISK_EXPERIMENTS_DIR:join(root,"experiments/user/app10-browser") })
      await this.integrated.start(); this.startupMs.push(this.integrated.startups.at(-1)!);return
    }
    if (integratedMode) {
      // Controlled missing/corrupt-resource fixtures reuse verified compiled UI
      // only. They are distinct from source-only clean-clone installation.
      execFileSync(python,["-c","import sys,shutil;from pathlib import Path;from backend.application_build import check_build;r=Path(sys.argv[1]);check_build(r);shutil.copytree(r/'frontend/dist',Path(sys.argv[2])/'frontend/dist',dirs_exist_ok=True)",root,repo],{cwd:root,windowsHide:true})
    }
    this.backendLog = join(evidence, `backend-${this.logId}-${++this.sequence}.log`)
    this.backendStarted = Date.now()
    const log = createWriteStream(this.backendLog)
    this.backend = spawn(python, ["-m", "backend"], { cwd: root, windowsHide: true,
      env: { ...process.env, ROAD_RISK_REPO_ROOT: repo, ROAD_RISK_HOST: "127.0.0.1", ROAD_RISK_PORT: "8000", ROAD_RISK_RUNTIME_DIR: join(repo, ".runtime"), ROAD_RISK_EXPERIMENTS_DIR: join(repo, "experiments", "user", "app08-browser") }, stdio: ["ignore", "pipe", "pipe"] })
    this.backend.stdout?.pipe(log); this.backend.stderr?.pipe(log)
    this.backend.on("close", () => log.end())
    await waitReady("http://127.0.0.1:8000/health", this.backend)
  }
  async startVite() {
    if (integratedMode) return
    await free(5173)
    const log = createWriteStream(join(evidence, `vite-${this.logId}.log`))
    this.vite = spawn("npm run dev", { shell: true, cwd: join(root, "frontend"), windowsHide: true, stdio: ["ignore", "pipe", "pipe"] })
    this.vite.stdout?.pipe(log); this.vite.stderr?.pipe(log); this.vite.on("close", () => log.end())
    await waitReady("http://127.0.0.1:5173", this.vite)
  }
  private async stop(process: ChildProcess | undefined, port: number) {
    if (!process?.pid) return
    // Kill only the process tree created by this fixture (venv launcher + child).
    if (process.exitCode === null) execFileSync("taskkill", ["/PID", String(process.pid), "/T", "/F"], { windowsHide: true, stdio: "pipe" })
    for (let attempt = 0; attempt < 30; attempt++) {
      try { await free(port); return } catch { await new Promise(done => setTimeout(done, 100)) }
    }
    throw new Error(`Owned listener on ${port} did not close`)
  }
  async stopBackend() { if(this.integrated){await this.integrated.stop();this.integrated=undefined;return};await this.stop(this.backend, 8000); this.backend = undefined }
  async crashBackend() {
    if(this.integrated){await this.integrated.crash();this.integrated=undefined;for(let attempt=0;attempt<50;attempt++){try{await free(8000);return}catch{await new Promise(done=>setTimeout(done,100))}};throw new Error("Owned integrated listener did not close")}
    // Kill only our observed Uvicorn process, without /T: worker termination
    // must come from native Job Object ownership, not fixture tree deletion.
    if (!this.backend?.pid || this.backend.exitCode !== null) throw new Error("No live owned backend to interrupt")
    const match = /Started server process \[(\d+)\]/.exec(readFileSync(this.backendLog, "utf8"))
    if (!match) throw new Error("Owned server process identity was not observed")
    const pid = Number(match[1]); const parent = this.backend.pid
    const command = `$p=Get-CimInstance Win32_Process -Filter 'ProcessId=${pid}'; if (!$p -or $p.ParentProcessId -ne ${parent} -or $p.Name -ne 'python.exe' -or ([DateTimeOffset]$p.CreationDate).ToUnixTimeMilliseconds() -lt ${this.backendStarted - 1000}) { throw 'Owned server identity mismatch' }; Stop-Process -Id ${pid} -Force`
    execFileSync("powershell.exe", ["-NoProfile", "-Command", command], { windowsHide: true, stdio: "pipe" })
    for (let attempt=0;attempt<50;attempt++) {
      try { await free(8000); this.backend=undefined; return } catch { await new Promise(done=>setTimeout(done,100)) }
    }
    throw new Error("Interrupted owned server did not release its port")
  }
  async close() { try { await this.stopBackend() } finally { await this.stop(this.vite, 5173); this.vite = undefined } }
}

export function emptyCheckout(): string {
  const destination = join(evidence, `tracked-checkout-${Date.now()}`)
  const archive = `${destination}.zip`
  execFileSync("git", ["archive", "--format=zip", "--output", archive, "HEAD"], { cwd: root, windowsHide: true })
  execFileSync(python, ["-c", "import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])", archive, destination], { windowsHide: true })
  return destination
}

export function preparedCheckout(layout: "canonical" | "generated", withGeography = true): string {
  const destination = emptyCheckout()
  const script = String.raw`
from pathlib import Path
import sys,shutil
from road_risk.ottawa.configuration import load_context,verify_hash
c=load_context(Path(sys.argv[1])); destination=Path(sys.argv[2]).resolve()
assert destination.is_relative_to(c.root/'.runtime/verification/app10')
for record in c.manifest['processed_data']:
    source=c.path(record['local_path']);verify_hash(source,record['sha256'])
    target=destination/record['local_path'] if sys.argv[3]=='canonical' else destination/'.runtime/preparation/generated/ottawa'/source.name
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
if sys.argv[4]=='yes':
    for name in ['intersections.geojson','metadata.json']:
        target=destination/'.runtime/geography/ottawa'/name
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(c.root/'.runtime/geography/ottawa'/name,target)
`
  execFileSync(python, ["-c", script, root, destination, layout, withGeography ? "yes" : "no"], { cwd: root, windowsHide: true })
  return destination
}
