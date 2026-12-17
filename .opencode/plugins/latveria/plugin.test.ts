import test from "node:test"
import assert from "node:assert/strict"
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import path from "node:path"
import { loadAgents } from "./agents.ts"
import { engineDir, engineError } from "./bridge.ts"
import { dataRoot, stateRoot } from "./paths.ts"

function tempDir(): string {
  return mkdtempSync(path.join(tmpdir(), "latveria-plugin-"))
}

test("state root follows env, then config, then the repo default", () => {
  const directory = tempDir()
  assert.equal(stateRoot(directory), path.join(directory, ".latveria", "jobs"))
  mkdirSync(path.join(directory, "latveria"))
  writeFileSync(
    path.join(directory, "latveria", "config.json"),
    JSON.stringify({ state_root: path.join(directory, "custom") }),
  )
  assert.equal(stateRoot(directory), path.join(directory, "custom"))
  process.env.LATVERIA_STATE_ROOT = path.join(directory, "from-env")
  try {
    assert.equal(stateRoot(directory), path.join(directory, "from-env"))
  } finally {
    delete process.env.LATVERIA_STATE_ROOT
  }
})

test("data root is the parent of a jobs state root, else the state root", () => {
  const directory = tempDir()
  const state = path.join(directory, ".latveria", "jobs")
  assert.equal(dataRoot(directory, state), path.join(directory, ".latveria"))
  assert.equal(dataRoot(directory, path.join(directory, "custom")), path.join(directory, "custom"))
})

test("a workspace agents folder does not hide the bundled roster", () => {
  const directory = tempDir()
  mkdirSync(path.join(directory, "agents"))
  writeFileSync(path.join(directory, "agents", "other.md"), "not a Doombot")
  const agents = loadAgents(directory, {})
  assert.equal(agents.length, 8)
  assert.deepEqual(agents.map((a) => a.name), [
    "latveria-approver",
    "latveria-builder",
    "latveria-intake",
    "latveria-review-code",
    "latveria-review-security",
    "latveria-review-ui",
    "latveria-review-ux",
    "latveria-spec",
  ])
})

test("workspace agent files override the bundled ones by name", () => {
  const directory = tempDir()
  mkdirSync(path.join(directory, "agents"))
  writeFileSync(
    path.join(directory, "agents", "latveria-builder.md"),
    "---\ndescription: local builder\n---\n\nLocal body.",
  )
  const agents = loadAgents(directory, {})
  const builder = agents.find((a) => a.name === "latveria-builder")
  assert.equal(builder?.description, "local builder")
  assert.equal(builder?.system, "Local body.")
  assert.equal(agents.length, 8)
})

test("the engine error names every searched path and the fix", () => {
  const candidates = ["C:/project/latveria/bin", "C:/plugin/engine/bin"]
  const message = engineError(candidates).message
  for (const candidate of candidates) assert.ok(message.includes(candidate), candidate)
  for (const hint of ["Fix:", "LATVERIA_ENGINE", "init"]) assert.ok(message.includes(hint), hint)
})

test("the engine dir prefers the workspace copy", () => {
  const directory = tempDir()
  mkdirSync(path.join(directory, "latveria", "bin"), { recursive: true })
  writeFileSync(path.join(directory, "latveria", "bin", "job.py"), "")
  assert.equal(engineDir({ directory }), path.join(directory, "latveria", "bin"))
})
