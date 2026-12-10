"""Contract tests: every surface adapter satisfies the core contract."""

import os
import unittest
from pathlib import Path
from unittest import mock

from latveria.adapters import SURFACES, detect_surface
from latveria.adapters.cli import FakeEnvironment
from latveria.core.contracts import AgentInvocation, ExecutionEnvironment, Surface
from latveria.core.policy import MODEL_TIERS

ROOT = Path(__file__).resolve().parents[2]


class CorePurityTest(unittest.TestCase):
    def test_core_knows_no_surface_tool_names(self):
        core = ROOT / "latveria" / "core"
        text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(core.glob("*.py")))
        for token in ("invoke_subagent", "send_message", "read_file", "subagent", "antigravity", "opencode"):
            self.assertNotIn(token, text, token)


class SurfaceContractTest(unittest.TestCase):
    def test_every_surface_satisfies_the_contract(self):
        for name, surface in SURFACES.items():
            self.assertIsInstance(surface, Surface, name)

    def test_names_are_unique_and_match_keys(self):
        self.assertEqual(len(SURFACES), 3)
        for key, surface in SURFACES.items():
            self.assertEqual(surface.name, key)

    def test_model_tiers_are_canonical(self):
        for surface in SURFACES.values():
            self.assertEqual(tuple(surface.model_tiers), MODEL_TIERS)

    def test_tool_names_are_explicit_per_surface(self):
        self.assertEqual(SURFACES["antigravity"].spawn_tool, "invoke_subagent")
        self.assertEqual(SURFACES["opencode"].spawn_tool, "subagent")
        self.assertEqual(SURFACES["cli"].spawn_tool, "subprocess")
        self.assertIsNone(SURFACES["cli"].browser_tool)

    def test_detect_surface(self):
        self.assertEqual(detect_surface("antigravity").name, "antigravity")
        self.assertEqual(detect_surface("opencode").name, "opencode")
        self.assertEqual(detect_surface("nope").name, "cli")
        with mock.patch.dict(os.environ, {"LATVERIA_SURFACE": "opencode"}):
            self.assertEqual(detect_surface().name, "opencode")


class ExecutionEnvironmentTest(unittest.TestCase):
    def test_fake_environment_satisfies_the_contract(self):
        env = FakeEnvironment()
        self.assertIsInstance(env, ExecutionEnvironment)
        handle = env.spawn_agent(AgentInvocation(agent="latveria-builder", prompt="go"))
        env.deliver_message(handle, "next round")
        self.assertEqual(handle["messages"], ["next round"])
        self.assertEqual(env.calls[0][0], "spawn")
        self.assertEqual(env.calls[1][0], "message")


if __name__ == "__main__":
    unittest.main()
