import { existsSync, readFileSync, readdirSync } from "node:fs"
import path from "node:path"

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
 * `agents/*.md` in the repository root is the single source of truth for both
 * surfaces: Antigravity reads the frontmatter, OpenCode reuses the body as the
 * subagent system prompt.
 */
export function loadAgents(
  directory: string,
  models: Record<string, string | undefined>,
): AgentSpec[] {
  const agentsDir = path.join(directory, "agents")
  if (!existsSync(agentsDir)) return []
  return readdirSync(agentsDir)
    .filter((file) => file.startsWith("latveria-") && file.endsWith(".md"))
    .sort()
    .map((file) => {
      const name = file.replace(/\.md$/, "")
      const markdown = readFileSync(path.join(agentsDir, file), "utf8")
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
