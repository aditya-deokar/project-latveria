import { existsSync, readFileSync } from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"

/** Directory containing this module (the plugin package root when installed). */
export const PLUGIN_DIR = path.dirname(fileURLToPath(import.meta.url))

/** One string setting from the target repo's latveria/config.json, if readable. */
function configValue(directory: string, key: string): string | undefined {
  const file = path.join(directory, "latveria", "config.json")
  if (!existsSync(file)) return undefined
  try {
    const config = JSON.parse(readFileSync(file, "utf8")) as Record<string, unknown>
    const value = config[key]
    return typeof value === "string" && value ? value : undefined
  } catch {
    return undefined // a broken config is the engine's problem to report
  }
}

/** Job state root, mirroring the engine's ADR-0002 resolution. */
export function stateRoot(directory: string): string {
  return (
    process.env.LATVERIA_STATE_ROOT ??
    configValue(directory, "state_root") ??
    path.join(directory, ".latveria", "jobs")
  )
}

/** Shared data root (board, campaigns), mirroring `_lib.data_root`. */
export function dataRoot(directory: string, state: string = stateRoot(directory)): string {
  const configured = process.env.LATVERIA_DATA_ROOT ?? configValue(directory, "data_root")
  if (configured) return configured
  return path.basename(state) === "jobs" ? path.dirname(state) : state
}
