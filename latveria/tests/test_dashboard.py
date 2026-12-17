"""Run the Command Board's JavaScript tests with node (skipped without node)."""

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class DashboardTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_dashboard_script(self):
        res = subprocess.run(
            ["node", "--test", str(ROOT / "latveria" / "tests" / "dashboard.test.mjs")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)


if __name__ == "__main__":
    unittest.main()
