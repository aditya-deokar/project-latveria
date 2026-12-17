import { Plugin } from "@opencode/plugin"
import { existsSync, readFileSync } from "node:fs"
import path from "node:path"
import { loadAgents, stripFrontmatter } from "./agents.ts"
import { runEngine, type BridgeOptions } from "./bridge.ts"
import { dataRoot, PLUGIN_DIR, stateRoot } from "./paths.ts"

type Models = Record<string, string | undefined>

/** Model per tier: plugin options win over .opencode/latveria-models.json. */
function modelOverrides(directory: string, options: Record<string, unknown>): Models {
  let fromFile: Models = {}
  const file = path.join(directory, ".opencode", "latveria-models.json")
  if (existsSync(file)) {
    try {
      fromFile = JSON.parse(readFileSync(file, "utf8")) as Models
    } catch {
      fromFile = {}
    }
  }
  return { ...fromFile, ...((options.models ?? {}) as Models) }
}

/**
 * The canonical orchestrator procedure plus the surface-specific tool mapping.
 * The procedure is read from skills/latveria/SKILL.md so both surfaces share it.
 */
function orchestratorPrompt(directory: string, request: string): string {
  const candidates = [
    path.join(directory, "skills", "latveria", "SKILL.md"),
    path.join(PLUGIN_DIR, "prompts", "SKILL.md"),
    path.join(PLUGIN_DIR, "..", "..", "..", "skills", "latveria", "SKILL.md"),
  ]
  const skill = candidates.find((candidate) => existsSync(candidate))
  const procedure = skill
    ? stripFrontmatter(readFileSync(skill, "utf8"))
    : "You are Central Command, the orchestrator for Project Latveria."
  const surface = [
    "# Surface: OpenCode",
    "",
    "Tool mapping in this environment:",
    "- Drive the engine with `latveria_job`, `latveria_gate`, `latveria_route` and `latveria_status`.",
    "- Spawn subagents with the host's subagent/task tool; read files with the host's read tool.",
    "- This session denies edits to job state, the board and campaigns, `latveria/config.json`, the checks, the engine modules, `hooks.json` and the benchmark tasks.",
    "- Never edit job state files: the engine is the only writer.",
  ].join("\n")
  return `${procedure}\n\n---\n\n${surface}\n\n---\n\nUser request:\n${request}`
}

/** "provider/model" -> the agent model ref, when configured. */
function parseModelRef(ref: string | undefined) {
  if (!ref || !ref.includes("/")) return undefined
  const [providerID, ...rest] = ref.split("/")
  return { providerID, id: rest.join("/") }
}

export default Plugin.define({
  id: "latveria",
  async setup(ctx) {
    const directory = ctx.location.directory
    const options = (ctx.options ?? {}) as Record<string, unknown>
    const bridge: BridgeOptions = {
      directory,
      engine: typeof options.engine === "string" ? options.engine : process.env.LATVERIA_ENGINE,
      python: typeof options.python === "string" ? options.python : undefined,
    }
    const models = modelOverrides(directory, options)

    // 1. /latveria command: harden the session, then hand the canonical procedure to the model.
    await ctx.command.transform((editor) => {
      editor.add({
        name: "latveria",
        description: "Run or talk to Project Latveria (queue, one issue, feedback, status)",
        execute: async ({ sessionID, prompt, delivery }) => {
          const state = stateRoot(directory)
          const data = dataRoot(directory, state)
          const posix = (value: string) => value.split(path.sep).join("/")
          const relOf = (target: string) => {
            const relative = posix(path.relative(directory, target))
            return relative && !relative.startsWith("..") ? relative : null
          }
          const denyFor = (absolute: string, relative: string | null) =>
            [...new Set([absolute, posix(absolute), ...(relative ? [relative, `**/${relative}`] : [])])]
          const tree = (root: string) => denyFor(path.join(root, "**"), relOf(root) ? `${relOf(root)}/**` : null)
          const resources = [
            ...tree(state),
            ...tree(path.join(data, "board")),
            ...tree(path.join(data, "swarm")),
            ...denyFor(path.join(directory, "latveria", "config.json"), "latveria/config.json"),
            ...denyFor(path.join(directory, "latveria", "checks.sh"), "latveria/checks.sh"),
            ...denyFor(path.join(directory, "latveria", "checks.ps1"), "latveria/checks.ps1"),
            ...denyFor(path.join(directory, "latveria", "bin", "**"), "latveria/bin/**"),
            ...denyFor(path.join(directory, "latveria", "core", "**"), "latveria/core/**"),
            ...denyFor(path.join(directory, "latveria", "adapters", "**"), "latveria/adapters/**"),
            ...denyFor(path.join(directory, "hooks.json"), "hooks.json"),
            ...denyFor(path.join(directory, "bench", "tasks", "**"), "bench/tasks/**"),
            "**/job.json",
            "**/campaign.json",
          ]
          await ctx.session.update({
            sessionID,
            permissions: ["edit", "write"].flatMap((action) =>
              resources.map((resource) => ({ action, resource, effect: "deny" as const })),
            ),
          })
          await ctx.session.prompt({
            ...prompt,
            sessionID,
            text: orchestratorPrompt(directory, prompt.text),
            delivery,
          })
        },
      })
    })

    // 2. The eight Doombots, from the canonical agent definitions.
    const agents = loadAgents(directory, models)
    if (agents.length > 0) {
      await ctx.agent.transform((editor) => {
        for (const spec of agents) {
          editor.update(spec.name, (agent) => {
            agent.description = spec.description
            agent.mode = "subagent"
            agent.system = spec.system
            const ref = parseModelRef(spec.model)
            if (ref) agent.model = ref as NonNullable<typeof agent.model>
          })
        }
      })
    }

    // 3. Engine tools: the only sanctioned way to touch job state from OpenCode.
    await ctx.tool.transform((editor) => {
      editor.namespace({
        name: "latveria",
        description: "Project Latveria engine: job state machine, quality gate and status.",
      })

      const jobCommands = new Set([
        "queue", "create", "start", "advance", "resume", "merge", "feedback",
        "reject", "sync", "summary", "status", "recover", "cleanup", "cost",
        "agent-start", "agent-done", "board", "variants", "swarm",
      ])

      editor.add({
        name: "job",
        description:
          "Run a Latveria engine command. `args` are passed to job.py (queue, create, start, advance, resume, merge, feedback, reject, sync, summary, status, recover, cleanup, cost, agent-start, agent-done, board, variants, swarm); `stdin` feeds commands that read input (feedback, reject, board post).",
        input: {
          type: "object",
          properties: {
            args: { type: "array", items: { type: "string" }, description: "job.py arguments" },
            stdin: { type: "string", description: "Text for commands that read stdin" },
          },
          required: ["args"],
          additionalProperties: false,
        },
        options: { namespace: "latveria", codemode: true },
        execute: async (input) => {
          const { args, stdin } = input as { args: unknown; stdin?: string }
          if (!Array.isArray(args) || args.length === 0 || args.some((a) => typeof a !== "string")) {
            return { content: "Invalid args: pass a non-empty array of strings." }
          }
          const command = String(args[0])
          if (!jobCommands.has(command)) {
            return { content: `Refused: ${command}. Allowed: ${[...jobCommands].join(", ")}.` }
          }
          const res = await runEngine(bridge, "job.py", args as string[], stdin)
          return {
            content: res.code === 0
              ? res.stdout || "(ok)"
              : `latveria ${command} exited ${res.code}:\n${res.stderr || res.stdout}`,
          }
        },
      })

      editor.add({
        name: "gate",
        description:
          "Run the deterministic Latveria gate for a job (checks + protected paths + clean worktree). Set merge=true after syncing with the base branch, or variant=<id> for a swarm variant's side worktree.",
        input: {
          type: "object",
          properties: {
            job: { type: "string", description: "Job id or issue number" },
            merge: { type: "boolean", description: "Run the post-sync merge gate" },
            variant: { type: "string", description: "Variant id (v1, v2, ...) to gate" },
          },
          required: ["job"],
          additionalProperties: false,
        },
        options: { namespace: "latveria", codemode: true },
        execute: async (input) => {
          const { job, merge, variant } = input as { job: string; merge?: boolean; variant?: string }
          const args = [job, ...(merge ? ["--merge"] : []), ...(variant ? ["--variant", variant] : [])]
          const res = await runEngine(bridge, "gate.py", args)
          return {
            content: res.code === 0
              ? res.stdout
              : `gate exited ${res.code}:\n${res.stdout || res.stderr}`,
          }
        },
      })

      editor.add({
        name: "route",
        description: "Route a job's risk and surfaces to its inspector set and record it in job state.",
        input: {
          type: "object",
          properties: {
            job: { type: "string", description: "Job id or issue number" },
            json: { type: "boolean", description: "Print machine-readable JSON" },
          },
          required: ["job"],
          additionalProperties: false,
        },
        options: { namespace: "latveria", codemode: true },
        execute: async (input) => {
          const { job, json } = input as { job: string; json?: boolean }
          const res = await runEngine(bridge, "route.py", [job, ...(json ? ["--json"] : [])])
          return {
            content: res.code === 0
              ? res.stdout
              : `route exited ${res.code}:\n${res.stderr || res.stdout}`,
          }
        },
      })

      editor.add({
        name: "status",
        description: "Show Latveria job status as JSON (stage, rounds, gate, reviews, risk, agents).",
        input: { type: "object", properties: {}, additionalProperties: false },
        options: { namespace: "latveria", codemode: true },
        execute: async () => {
          const res = await runEngine(bridge, "job.py", ["status", "--json"])
          return {
            content: res.code === 0
              ? res.stdout
              : `status exited ${res.code}:\n${res.stderr || res.stdout}`,
          }
        },
      })
    })
  },
})
