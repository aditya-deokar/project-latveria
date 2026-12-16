#!/usr/bin/env python3
"""Self-check for collect.py: build a synthetic pilot state and assert the metrics.

Run: python plan/pilot/selftest.py
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="latveria-pilot-") as tmp:
        root = Path(tmp)
        jobs = root / "jobs"
        write(jobs / "001-demo-ok" / "job.json", json.dumps({
            "id": "001-demo-ok", "issue": 1, "title": "demo ok",
            "stage": "merged", "round": 1, "round_limit": 3, "pr": 10,
        }))
        write(jobs / "001-demo-ok" / "round-1" / "checks.md", "GATE: PASS\nCOMMIT: abc1234\n")
        write(jobs / "001-demo-ok" / "round-1" / "review-code.md", "VERDICT: PASS\n")

        write(jobs / "002-demo-esc" / "job.json", json.dumps({
            "id": "002-demo-esc", "issue": 2, "title": "demo escalated",
            "stage": "needs-human", "round": 2, "round_limit": 3, "pr": 11,
        }))
        write(jobs / "002-demo-esc" / "round-1" / "checks.md", "GATE: FAIL\nCOMMIT: def5678\n")
        write(jobs / "002-demo-esc" / "round-1" / "review-code.md", "VERDICT: CHANGES\n")
        write(jobs / "002-demo-esc" / "round-2" / "checks.md", "GATE: FAIL\nCOMMIT: def5678\n")
        write(jobs / "002-demo-esc" / "decision.md", "ESCALATE\n\n## Why\nThe gate failed twice on a flaky test.\n")
        write(jobs / "002-demo-esc" / "feedback-1.md", "# Feedback 1\n")

        # A corrupt manifest is skipped, not fatal.
        write(jobs / "003-corrupt" / "job.json", "{not json")
        # Escalated earlier, resumed, merged later: decision.md now says APPROVE,
        # so only the event log still proves the escalation.
        write(jobs / "004-demo-resumed" / "job.json", json.dumps({
            "id": "004-demo-resumed", "issue": 3, "title": "resumed",
            "stage": "merged", "round": 2, "round_limit": 3, "pr": 12,
        }))
        write(jobs / "004-demo-resumed" / "round-1" / "checks.md", "GATE: PASS\nCOMMIT: 1112222\n")
        write(jobs / "004-demo-resumed" / "decision.md",
              "APPROVE\n\n## Summary\n- a later approver overwrote the escalation\n")
        write(
            jobs / "004-demo-resumed" / "events.jsonl",
            json.dumps({"kind": "transition", "from": "review", "to": "needs-human"}) + "\n"
            + json.dumps({"kind": "transition", "from": "needs-human", "to": "build"}) + "\n"
            + json.dumps({"kind": "transition", "from": "merging", "to": "merged"}) + "\n",
        )

        log = root / "human-log.csv"
        write(
            log,
            "job_id,issue,surface,pre_estimate_min,human_minutes,interventions,verified,interrupted,recovered,root_cause,notes\n"
            "001-demo-ok,1,opencode,20,12,0,yes,no,no,,clean run\n"
            "002-demo-esc,2,antigravity,45,25,2,no,yes,no,gate flake,flaky test\n"
            "004-demo-resumed,3,opencode,,5,1,yes,no,no,recovery,resumed after escalation\n",
        )

        out = subprocess.run(
            [sys.executable, str(HERE / "collect.py"), "--state-root", str(jobs),
             "--human-log", str(log), "--json"],
            capture_output=True, text=True, check=True,
        )
        summary = json.loads(out.stdout)["summary"]
        expected = {
            "jobs_started": 3,
            "human_intervention_rate": 1.0,
            "human_minutes_per_delivery": 8.5,
            "autonomous_completion_rate": 0.333,
            "first_pass_gate_success_rate": 0.667,
            "rework_rate_after_review": 0.5,
            "escalation_rate": 0.667,
            "recovery_rate": 0.0,
            "verified_delivery_rate": 1.0,
            "manual_baseline_minutes": 65,
        }
        failures = {k: {"got": summary.get(k), "want": v} for k, v in expected.items() if summary.get(k) != v}
        if failures:
            print("FAIL")
            print(json.dumps(failures, indent=2))
            return 1
        print("OK: collector metrics match the fixture")
        print(json.dumps(summary, indent=2))
        return 0


if __name__ == "__main__":
    sys.exit(main())
