"""Agent liveness records in job state (UX-01 / UX-02).

These run the real job.py against a throwaway state root; the transition test
drives a real intake -> needs-info move, no mocks.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JOB = ROOT / "latveria" / "bin" / "job.py"


def make_job(job_id="001-idle", stage="intake"):
    return {
        "schema": 1,
        "id": job_id,
        "issue": 1,
        "title": "Idle job",
        "issue_url": "",
        "pr": None,
        "pr_url": None,
        "branch": f"latveria/{job_id}",
        "worktree": "",
        "stage": stage,
        "round": 0,
        "round_limit": 3,
        "intake": None,
        "agents": None,
        "gate": None,
        "reviews": {},
        "cost_usd": 0.0,
        "started": "2026-12-17T10:00:00Z",
        "ended": None,
        "stage_since": "2026-12-17T10:00:00Z",
    }


class AgentStateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name)
        self.env = {
            **os.environ,
            "LATVERIA_REPO": str(ROOT),
            "LATVERIA_STATE_ROOT": str(self.state),
            "LATVERIA_DRY_RUN": "1",
        }
        self.write_job(make_job())

    def tearDown(self):
        self.tmp.cleanup()

    def write_job(self, job):
        path = self.state / job["id"] / "job.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")

    def job(self, job_id="001-idle"):
        return json.loads((self.state / job_id / "job.json").read_text(encoding="utf-8"))

    def events(self, job_id="001-idle"):
        path = self.state / job_id / "events.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def run_job(self, *args):
        return subprocess.run(
            [sys.executable, str(JOB), *args],
            cwd=str(ROOT),
            env=self.env,
            capture_output=True,
            text=True,
        )

    def test_start_and_done_are_recorded(self):
        res = self.run_job("agent-start", "001-idle", "intake", "ses_a", "--name", "latveria-intake")
        self.assertEqual(res.returncode, 0, res.stderr)
        current = self.job()["agents"]["current"]
        self.assertEqual((current["stage"], current["name"], current["session"]), ("intake", "latveria-intake", "ses_a"))
        self.assertTrue(current["started"])

        res = self.run_job("agent-done", "001-idle", "intake", "--session", "ses_a")
        self.assertEqual(res.returncode, 0, res.stderr)
        agents = self.job()["agents"]
        self.assertNotIn("current", agents)
        self.assertEqual(agents["last"]["reason"], "done")
        kinds = [(e["kind"], e.get("action"), e.get("reason")) for e in self.events()]
        self.assertEqual(kinds, [("agent", "start", None), ("agent", "done", "done")])

    def test_a_wrong_stage_is_refused(self):
        res = self.run_job("agent-start", "001-idle", "build", "ses_a")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("is in intake, not build", res.stderr)
        self.assertNotIn("current", self.job()["agents"] or {})

    def test_starting_again_replaces_and_ends_the_old_agent(self):
        self.assertEqual(self.run_job("agent-start", "001-idle", "intake", "ses_a").returncode, 0)
        self.assertEqual(self.run_job("agent-start", "001-idle", "intake", "ses_b").returncode, 0)
        agents = self.job()["agents"]
        self.assertEqual(agents["current"]["session"], "ses_b")
        self.assertEqual((agents["last"]["session"], agents["last"]["reason"]), ("ses_a", "replaced"))

    def test_done_refuses_a_mismatched_session(self):
        self.assertEqual(self.run_job("agent-start", "001-idle", "intake", "ses_a").returncode, 0)
        res = self.run_job("agent-done", "001-idle", "intake", "--session", "ses_b")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("ses_a, not ses_b", res.stderr)
        self.assertEqual(self.job()["agents"]["current"]["session"], "ses_a")

    def test_done_without_an_agent_is_refused(self):
        res = self.run_job("agent-done", "001-idle", "intake")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no running agent", res.stderr)

    def test_status_json_exposes_the_agent_and_stage_since(self):
        self.assertEqual(self.run_job("agent-start", "001-idle", "intake", "ses_a").returncode, 0)
        res = self.run_job("status", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        job = json.loads(res.stdout)["jobs"][0]
        self.assertEqual(job["stage_since"], "2026-12-17T10:00:00Z")
        self.assertEqual(job["agents"]["current"]["session"], "ses_a")

    def test_stage_since_defaults_to_started_for_old_jobs(self):
        job = make_job()
        del job["stage_since"]
        self.write_job(job)
        res = self.run_job("status", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout)["jobs"][0]["stage_since"], job["started"])

    def test_a_transition_ends_the_running_agent(self):
        intake = "DECISION: NEEDS-INFO\nRISK: low\nSURFACES: none\nRESCOPED: no\n\n## Summary\n- need more\n"
        (self.state / "001-idle" / "intake.md").write_text(intake, encoding="utf-8")
        self.assertEqual(self.run_job("agent-start", "001-idle", "intake", "ses_a").returncode, 0)
        res = self.run_job("advance", "001-idle", "needs-info")
        self.assertEqual(res.returncode, 0, res.stderr)
        job = self.job()
        self.assertEqual(job["stage"], "needs-info")
        self.assertNotEqual(job["stage_since"], "2026-12-17T10:00:00Z")
        self.assertNotIn("current", job["agents"])
        self.assertEqual(job["agents"]["last"]["reason"], "stage changed")
        self.assertIn(("agent", "done"), [(e["kind"], e.get("action")) for e in self.events()])


    def test_summary_and_status_separate_repos(self):
        other = make_job("002-other")
        other.update(issue=2, repo="C:\\elsewhere\\project-two")
        self.write_job(other)
        first = self.job()
        first["repo"] = str(ROOT)
        self.write_job(first)

        res = self.run_job("summary")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn(f"# {ROOT}", res.stdout)
        self.assertIn("# C:\\elsewhere\\project-two", res.stdout)

        res = self.run_job("status", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        repos = {j["id"]: j["repo"] for j in json.loads(res.stdout)["jobs"]}
        self.assertEqual(repos["002-other"], "C:\\elsewhere\\project-two")
        res = self.run_job("status")
        self.assertIn("[project-two]", res.stdout)


if __name__ == "__main__":
    unittest.main()
