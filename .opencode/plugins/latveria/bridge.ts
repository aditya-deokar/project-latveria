import { spawn } from "node:child_process"
import { existsSync } from "node:fs"
import path from "node:path"
import { PLUGIN_DIR } from "./paths.ts"

/** Options the Latveria OpenCode plugin accepts from opencode.json(c) or env. */
export interface BridgeOptions {
  /** Workspace directory (ctx.location.directory). */
  directory: string
  /** Directory containing job.py/gate.py/route.py; defaults to <workspace>/latveria/bin. */
  engine?: string
  /** Python executable; defaults to LATVERIA_PYTHON, then python (Windows) / python3. */
  python?: string
}

export interface RunResult {
  code: number
  stdout: string
  stderr: string
}

/** Candidate engine directories, most specific first. */
export function engineCandidates(options: BridgeOptions): string[] {
  return [
    options.engine ? path.resolve(options.engine) : undefined,
    process.env.LATVERIA_ENGINE,
    path.join(options.directory, "latveria", "bin"),
    path.join(PLUGIN_DIR, "engine", "bin"),
  ].filter((candidate): candidate is string => Boolean(candidate))
}

/** The dead end, made actionable: every searched path and the fix. */
export function engineError(candidates: string[]): Error {
  return new Error(
    `Latveria engine not found. Looked in:\n${candidates.map((c) => `  - ${c}`).join("\n")}\n` +
      `Fix: set LATVERIA_ENGINE (or the plugin "engine" option) to a folder containing job.py, ` +
      `or run "python latveria/bin/job.py init" in the project.`,
  )
}

/** Resolve the Latveria engine directory or explain how to point at it. */
export function engineDir(options: BridgeOptions): string {
  const candidates = engineCandidates(options)
  for (const dir of candidates) {
    if (existsSync(path.join(dir, "job.py"))) return dir
  }
  throw engineError(candidates)
}

export function pythonBin(options: BridgeOptions): string {
  if (options.python) return options.python
  if (process.env.LATVERIA_PYTHON) return process.env.LATVERIA_PYTHON
  return process.platform === "win32" ? "python" : "python3"
}

/**
 * Run one engine script in the workspace.
 *
 * The engine owns all job state; this bridge only spawns it with
 * LATVERIA_REPO/LATVERIA_SURFACE set so the same code runs on every surface.
 */
export function runEngine(
  options: BridgeOptions,
  script: "job.py" | "gate.py" | "route.py",
  args: string[],
  stdin?: string,
): Promise<RunResult> {
  const bin = engineDir(options)
  const env = {
    ...process.env,
    LATVERIA_REPO: options.directory,
    LATVERIA_SURFACE: "opencode",
  }
  return new Promise((resolve, reject) => {
    const child = spawn(pythonBin(options), [path.join(bin, script), ...args], {
      cwd: options.directory,
      env,
      windowsHide: true,
    })
    let stdout = ""
    let stderr = ""
    child.stdout.setEncoding("utf8")
    child.stderr.setEncoding("utf8")
    child.stdout.on("data", (chunk: string) => (stdout += chunk))
    child.stderr.on("data", (chunk: string) => (stderr += chunk))
    child.on("error", reject)
    child.on("close", (code) => resolve({ code: code ?? 1, stdout, stderr }))
    if (stdin !== undefined) child.stdin.write(stdin)
    child.stdin.end()
  })
}
