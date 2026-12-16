import { existsSync, readFileSync, readdirSync } from "node:fs"
import path from "node:path"
import { PLUGIN_DIR } from "./paths.ts"

/**
 * Surface-neutral tier per agent. Canonical roster: plan/rebrand-map.md §3.
 * Concrete model IDs are mapped per surface (see ModelOverrides).
 */
export const AGENT_TIERS: Record<string, string> = {
  "latveria-intake": "pro",
  "latveria-spec": "pro",
  "latveria-builder": "pro",
  "latveria-review-code": "flash",
  "latveria-review-security": "pro",
  "latveria-review-ux": "inherit",
  "latveria-review-ui": "flash",
  "latveria-approver": "pro",
}

export interface AgentSpec {
  name: string
  description: string
  system: string
  tier: string
  model?: string
}

/** Drop YAML frontmatter, keeping the prompt body. */
export function stripFrontmatter(markdown: string): string {
  const text = markdown.replace(/\r\n/g, "\n")
  if (!text.startsWith("---\n")) return text
  const end = text.indexOf("\n---", 3)
  if (end === -1) return text
  const after = text.indexOf("\n", end + 4)
  return after === -1 ? "" : text.slice(after + 1).trimStart()
}

function frontmatterField(markdown: string, field: string): string | undefined {
  const text = markdown.replace(/\r\n/g, "\n")
  if (!text.startsWith("---\n")) return undefined
  const end = text.indexOf("\n---", 3)
  if (end === -1) return undefined
  const block = text.slice(4, end)
  const match = block.match(new RegExp(`^${field}:\\s*(.+)$`, "m"))
  return match?.[1].trim()
}

/**
 * Load the Doombot roster from the canonical agent definitions.
 *
 * Search order (first hit wins):
 * 1. `<workspace>/agents/` — repo-local canonical definitions (this repo).
 * 2. `<plugin>/prompts/agents/` — prompts bundled in the published package.
 * 3. `<plugin>/../../../agents/` — repo checkout layout (dev).
 *
 * Antigravity reads the same files' frontmatter; OpenCode reuses the body.
 */
export function loadAgents(
  directory: string,
  models: Record<string, string | undefined>,
): AgentSpec[] {
  const candidates = [
    path.join(directory, "agents"),
    path.join(PLUGIN_DIR, "prompts", "agents"),
    path.join(PLUGIN_DIR, "..", "..", "..", "agents"),
  ]
  const found = new Map<string, string>() // file name -> path; earlier candidates win
  for (const dir of candidates) {
    if (!existsSync(dir)) continue
    for (const file of readdirSync(dir)) {
      if (file.startsWith("latveria-") && file.endsWith(".md") && !found.has(file)) {
        found.set(file, path.join(dir, file))
      }
    }
  }
  return [...found.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([file, full]) => {
      const name = file.replace(/\.md$/, "")
      const markdown = readFileSync(full, "utf8")
      const tier = AGENT_TIERS[name] ?? "inherit"
      return {
        name,
        description: frontmatterField(markdown, "description") ?? `Latveria agent ${name}`,
        system: stripFrontmatter(markdown),
        tier,
        model: models[tier],
      }
    })
}
