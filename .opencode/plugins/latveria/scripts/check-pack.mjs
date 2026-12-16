// Verify what the published package would contain (runs prepack first).
import { execSync } from "node:child_process"

const raw = execSync("npm pack --dry-run --json", { encoding: "utf8", shell: true })
const [{ files }] = JSON.parse(raw)
const present = new Set(files.map((f) => f.path))
const required = [
  "index.ts",
  "agents.ts",
  "bridge.ts",
  "paths.ts",
  "prompts/SKILL.md",
  "prompts/agents/latveria-builder.md",
  "prompts/references/pipeline.md",
  "prompts/references/conversation.md",
  "engine/bin/job.py",
  "engine/bin/gate.py",
  "engine/core/state.py",
  "engine/adapters/cli.py",
  "engine/config.json",
]
const missing = required.filter((name) => !present.has(name))
if (missing.length) {
  console.error("missing from the package:", missing.join(", "))
  process.exit(1)
}
console.log(`package ok: ${files.length} files`)
