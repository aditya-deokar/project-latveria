// Copy the shared Python engine into the OpenCode package before packing.
// The copy is generated (gitignored), so the repo keeps one source of truth.
import { cpSync, mkdirSync, rmSync } from "node:fs"
import path from "node:path"
import { fileURLToPath } from "node:url"

const here = path.dirname(fileURLToPath(import.meta.url))
const pluginDir = path.resolve(here, "..")
const repo = path.resolve(pluginDir, "..", "..", "..")
const source = path.join(repo, "latveria")

const outIndex = process.argv.indexOf("--out")
const out = outIndex !== -1 ? path.resolve(process.argv[outIndex + 1]) : path.join(pluginDir, "engine")

rmSync(out, { recursive: true, force: true })
mkdirSync(out, { recursive: true })
const skip = (p) => p.includes("__pycache__") || p.endsWith(".pyc")
for (const part of ["bin", "core", "adapters", "config.json", "checks.sh", "checks.ps1", "__init__.py"]) {
  cpSync(path.join(source, part), path.join(out, part), { recursive: true, filter: (p) => !skip(p) })
}
console.error(`bundled engine -> ${out}`)
