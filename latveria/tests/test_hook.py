"""The Antigravity PreToolUse guard denies state/protected edits and stays fail-open."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / "latveria" / "bin" / "hook.py"


def run_hook(event, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        env={**os.environ, **(env or {})},
    )


class HookTest(unittest.TestCase):
    def test_denies_state_edits(self):
        event = {
            "tool_name": "edit_file",
            "tool_input": {"file_path": str(ROOT / ".latveria" / "jobs" / "001-x" / "job.json")},
        }
        res = run_hook(event)
        self.assertEqual(res.returncode, 0)
        self.assertEqual(json.loads(res.stdout)["decision"], "deny")

    def test_allows_agent_artifacts_under_state(self):
        # Doombots legitimately write intake/spec/build/review markdown there.
        for name in ("intake.md", "spec.md", "build.md", "decision.md"):
            event = {
                "tool_name": "write_file",
                "tool_input": {"file_path": str(ROOT / ".latveria" / "jobs" / "001-x" / name)},
            }
            self.assertEqual(json.loads(run_hook(event).stdout), {"decision": "allow"}, name)

    def test_denies_protected_engine_edits(self):
        event = {"tool_name": "write_file", "tool_input": {"file_path": str(ROOT / "latveria" / "config.json")}}
        self.assertEqual(json.loads(run_hook(event).stdout)["decision"], "deny")

    def test_denies_benchmark_task_edits(self):
        event = {"tool_name": "write_file",
                 "tool_input": {"file_path": str(ROOT / "bench" / "tasks" / "01-median" / "hidden" / "test_hidden.py")}}
        self.assertEqual(json.loads(run_hook(event).stdout)["decision"], "deny")
        results = {"tool_name": "write_file", "tool_input": {"file_path": str(ROOT / "bench" / "results.jsonl")}}
        self.assertEqual(json.loads(run_hook(results).stdout), {"decision": "allow"})

    def test_allows_normal_edits(self):
        event = {"tool_name": "edit_file", "tool_input": {"file_path": str(ROOT / "latveria" / "dashboard.html")}}
        self.assertEqual(json.loads(run_hook(event).stdout), {"decision": "allow"})

    def test_ignores_non_path_content(self):
        event = {
            "tool_name": "edit_file",
            "tool_input": {
                "file_path": str(ROOT / "src" / "app.py"),
                "content": str(ROOT / ".latveria" / "jobs" / "x" / "job.json"),
            },
        }
        self.assertEqual(json.loads(run_hook(event).stdout), {"decision": "allow"})

    def test_fails_open_on_bad_input(self):
        res = subprocess.run([sys.executable, str(HOOK)], input="not json", capture_output=True, text=True)
        self.assertEqual(res.returncode, 0)
        self.assertEqual(json.loads(res.stdout), {"decision": "allow"})

    def test_denies_the_plugin_data_fallback_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            event = {
                "tool_name": "edit_file",
                "tool_input": {"file_path": str(Path(tmp) / "jobs" / "001-x" / "job.json")},
            }
            res = run_hook(event, env={"PLUGIN_DATA": tmp})
            self.assertEqual(json.loads(res.stdout)["decision"], "deny")

    @unittest.skipUnless(os.name == "nt", "case-insensitive paths are a Windows property")
    def test_denies_state_edits_with_a_different_case(self):
        event = {
            "tool_name": "edit_file",
            "tool_input": {"file_path": str(ROOT / ".latveria" / "jobs" / "001-x" / "job.json").lower()},
        }
        self.assertEqual(json.loads(run_hook(event).stdout)["decision"], "deny")


if __name__ == "__main__":
    unittest.main()
