import { spawn, execFile, execFileSync, type ChildProcess } from "node:child_process"
import { createWriteStream, readFileSync } from "node:fs"
import { join } from "node:path"
import { root, evidence } from "./services"

export const basePython = execFileSync(join(root, ".venv-backend/Scripts/python.exe"), ["-c", "import sys;print(sys._base_executable)"], { encoding: "utf8", windowsHide: true }).trim()
let instance=0
export async function command(args: string[], name: string, accepted = [0]) {
  const began = Date.now(), log = createWriteStream(join(evidence, `${name}.log`))
  return new Promise<{ code: number; elapsedMs: number }>((done, reject) => {
    const child = execFile(basePython, args, { cwd: root, windowsHide: true, timeout: 900000, maxBuffer: 8 * 1024 * 1024 }, error => {
      const code = error && "code" in error ? Number(error.code) : 0
      if (!accepted.includes(code)) reject(new Error(`${name}: ${String(error)}; inspect private log`))
      else done({ code, elapsedMs: Date.now() - began })
    })
    child.stdout?.pipe(log); child.stderr?.pipe(log); child.on("close", () => log.end())
  })
}
export class Integrated {
  private readonly identity=`${process.pid}-${++instance}`
  child: ChildProcess | undefined
  sequence = 0
  readonly startups: number[] = []
  constructor(readonly candidate: string, readonly port = 8018,readonly environment: Record<string,string> = {}) {}
  get url() { return `http://127.0.0.1:${this.port}` }
  async start() {
    const began=Date.now()
    if (this.child) throw new Error("Owned launcher is already active")
    const child = this.child = spawn(basePython, [join(this.candidate, "scripts/run_app.py"), "--no-browser", "--port", String(this.port)], { cwd: root, env:{...process.env,...this.environment},windowsHide: true, stdio: ["ignore", "pipe", "pipe"] })
    const log = createWriteStream(join(evidence, `integrated-${this.identity}-launch-${++this.sequence}.log`))
    child.stdout?.pipe(log); child.stderr?.pipe(log); child.once("close", () => log.end())
    await new Promise<void>((done, reject) => {
      let output = ""
      const timer = setTimeout(() => reject(new Error("Owned launcher did not announce readiness")), 45000)
      child.stdout?.on("data", value => { output += String(value); if (output.includes(`Application ready: ${this.url}`)) { clearTimeout(timer); done() } })
      child.once("exit", code => { clearTimeout(timer); reject(new Error(`Owned launcher exited before readiness: ${code}`)) })
    })
    if (!(await fetch(`${this.url}/health`)).ok) throw new Error("Owned listener health failed")
    this.startups.push(Date.now()-began)
  }
  async stop() {
    const child = this.child; if (!child) return
    if(child.exitCode!==null){this.child=undefined;return}
    await command([join(this.candidate, "scripts/run_app.py"), "--stop", "--port", String(this.port)], `integrated-${this.identity}-stop-${this.sequence}`)
    if (child.exitCode === null) await new Promise<void>((done, reject) => { const timer = setTimeout(() => reject(new Error("Owned supervisor survived graceful stop")), 10000); child.once("exit", () => { clearTimeout(timer); done() }) })
    if (child.exitCode !== 0) throw new Error(`Owned launcher shutdown exit ${child.exitCode}`)
    this.child = undefined
  }
  async crash() {
    const child = this.child; if (!child || child.exitCode !== null) throw new Error("No owned supervisor to interrupt")
    // A held ChildProcess handle identifies our supervisor. Windows kill-on-close
    // ownership, rather than a fixture tree kill, must terminate its descendants.
    child.kill("SIGKILL")
    await new Promise<void>(done => child.once("exit", () => done()))
    this.child = undefined
  }
  report() { return JSON.parse(readFileSync(join(this.candidate, ".runtime/bootstrap/result.json"), "utf8")) as Record<string, unknown> }
}
