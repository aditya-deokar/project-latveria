"""job.py dashboard: the local board server."""

import http.client
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
JOB = ROOT / "latveria" / "bin" / "job.py"


class DashboardServerTest(unittest.TestCase):
    def test_serves_the_board_state_and_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            state = data / "jobs"
            (state / "001-x").mkdir(parents=True)
            (state / "001-x" / "job.json").write_text("{}", encoding="utf-8")
            (data / "swarm").mkdir()
            env = {**os.environ, "LATVERIA_REPO": str(ROOT), "LATVERIA_STATE_ROOT": str(state)}
            proc = subprocess.Popen(
                [sys.executable, str(JOB), "dashboard", "--port", "0", "--no-open"],
                cwd=str(ROOT),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
            )
            try:
                holder = {}

                def read_url():
                    holder["url"] = proc.stdout.readline().strip()

                reader = threading.Thread(target=read_url, daemon=True)
                reader.start()
                reader.join(15)
                self.assertIn("url", holder, "the dashboard server did not print a URL")
                url = holder["url"]
                self.assertTrue(url.startswith("http://127.0.0.1:"), url)
                parts = urlsplit(url)
                conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=5)

                def get(path):
                    conn.request("GET", path)
                    res = conn.getresponse()
                    return res.status, res.read().decode("utf-8", "replace")

                status, body = get("/")
                self.assertEqual(status, 200)
                self.assertIn("Command Board", body)
                status, body = get("/jobs/")
                self.assertEqual(status, 200)
                self.assertIn("001-x", body)
                self.assertEqual(get("/jobs/001-x/job.json"), (200, "{}"))
                self.assertEqual(get("/data/swarm/")[0], 200)
                status, body = get("/data/nope/")  # a missing directory is an empty listing
                self.assertEqual(status, 200)
                self.assertIn("/data/nope/", body)
                self.assertEqual(get("/jobs/%2e%2e/%2e%2e/secret")[0], 404)
                conn.close()
            finally:
                proc.terminate()
                proc.wait(timeout=10)
                if proc.stdout:
                    proc.stdout.close()


if __name__ == "__main__":
    unittest.main()
