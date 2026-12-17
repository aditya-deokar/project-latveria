"""The UX evidence fixture must stay valid, loadable engine state."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "latveria" / "tests" / "fixtures" / "ux_demo.py"


class UxDemoTest(unittest.TestCase):
    def test_demo_state_is_valid_and_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "demo"
            res = subprocess.run(
                [sys.executable, str(DEMO), "--root", str(root), "--quiet"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            state = root / "jobs"
            self.assertEqual(
                sorted(p.name for p in state.iterdir()),
                ["001-merged-brief", "002-editor-focus-safe-panels", "003-live-build"],
            )
            self.assertTrue((root / "dashboard.html").exists())

            env = os.environ | {"LATVERIA_STATE_ROOT": str(state), "LATVERIA_REPO": str(ROOT)}
            out = subprocess.run(
                [sys.executable, str(ROOT / "latveria" / "bin" / "job.py"), "status", "--json"],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(out.returncode, 0, out.stderr)
            jobs = json.loads(out.stdout)["jobs"]
            self.assertEqual(len(jobs), 3)
            idle = next(j for j in jobs if j["id"].startswith("002"))
            self.assertEqual(idle["stage"], "intake")
            self.assertIsNone((idle["agents"] or {}).get("current"))
            live = next(j for j in jobs if j["id"].startswith("003"))
            self.assertEqual(live["agents"]["current"]["session"], "ses_demo003")


if __name__ == "__main__":
    unittest.main()
