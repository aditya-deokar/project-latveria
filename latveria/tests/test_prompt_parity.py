"""Prompt parity between the Antigravity definitions and the OpenCode adapter.

Both surfaces must use the same canonical prompt text: agents/*.md and
skills/latveria/SKILL.md are the source of truth, and the OpenCode plugin loads
them at runtime instead of embedding copies.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AGENTS = ROOT / "agents"
OPENCODE = ROOT / ".opencode" / "plugins" / "latveria"
TIERS = {"pro", "flash", "inherit", "flash_lite"}
ROSTER_RE = r'"(latveria-[a-z-]+)":\s*"(pro|flash|inherit|flash_lite)"'


def frontmatter(text: str) -> str:
    text = text.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return ""
    end = text.find("\n---", 3)
    return text[4:end] if end != -1 else ""


def roster() -> dict:
    source = (OPENCODE / "agents.ts").read_text(encoding="utf-8")
    return dict(re.findall(ROSTER_RE, source))


class PromptParityTest(unittest.TestCase):
    def test_eight_agents_with_matching_names_and_tiers(self):
        files = sorted(AGENTS.glob("latveria-*.md"))
        self.assertEqual(len(files), 8)
        for f in files:
            text = f.read_text(encoding="utf-8")
            meta = frontmatter(text)
            self.assertEqual(re.findall(r"^name:\s*(\S+)$", meta, re.M), [f.stem], f.name)
            models = re.findall(r"^model:\s*(\S+)$", meta, re.M)
            self.assertEqual(len(models), 1, f.name)
            self.assertIn(models[0], TIERS, f.name)
            body = text.replace("\r\n", "\n").split("\n---", 1)[1]
            self.assertGreater(len(body.strip()), 200, f.name)

    def test_opencode_roster_matches_agent_files(self):
        files = {f.stem for f in AGENTS.glob("latveria-*.md")}
        self.assertEqual(set(roster()), files)

    def test_tiers_agree_between_surfaces(self):
        listed = roster()
        for f in AGENTS.glob("latveria-*.md"):
            meta = frontmatter(f.read_text(encoding="utf-8"))
            tier = re.findall(r"^model:\s*(\S+)$", meta, re.M)[0]
            self.assertEqual(listed[f.stem], tier, f.name)

    def test_opencode_reuses_canonical_prompts_instead_of_copying(self):
        source = (OPENCODE / "agents.ts").read_text(encoding="utf-8")
        self.assertIn('path.join(directory, "agents")', source)
        self.assertIn("readFileSync", source)
        self.assertIn("stripFrontmatter", source)
        # No prompt bodies embedded in the adapter.
        self.assertNotIn("You are the intake", source)
        self.assertNotIn("VERDICT:", source)

    def test_bundled_prompts_match_canonical(self):
        bundled = OPENCODE / "prompts" / "agents"
        for f in AGENTS.glob("latveria-*.md"):
            copy = bundled / f.name
            self.assertTrue(copy.exists(), f.name)
            self.assertEqual(
                copy.read_text(encoding="utf-8").replace("\r\n", "\n"),
                f.read_text(encoding="utf-8").replace("\r\n", "\n"),
                f.name,
            )
        bundled_skill = OPENCODE / "prompts" / "SKILL.md"
        canonical_skill = ROOT / "skills" / "latveria" / "SKILL.md"
        self.assertTrue(bundled_skill.exists())
        self.assertEqual(
            bundled_skill.read_text(encoding="utf-8").replace("\r\n", "\n"),
            canonical_skill.read_text(encoding="utf-8").replace("\r\n", "\n"),
        )
        for name in ("pipeline.md", "conversation.md"):
            self.assertEqual(
                (OPENCODE / "prompts" / "references" / name).read_text(encoding="utf-8").replace("\r\n", "\n"),
                (ROOT / "skills" / "latveria" / "references" / name).read_text(encoding="utf-8").replace("\r\n", "\n"),
                name,
            )

    def test_skill_name_matches_directory(self):
        skill = ROOT / "skills" / "latveria" / "SKILL.md"
        meta = frontmatter(skill.read_text(encoding="utf-8"))
        self.assertEqual(re.findall(r"^name:\s*(\S+)$", meta, re.M), ["latveria"])


if __name__ == "__main__":
    unittest.main()
