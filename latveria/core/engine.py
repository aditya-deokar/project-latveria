"""The environment-agnostic Latveria engine: derives job facts from artifacts."""

from __future__ import annotations

import re

from .artifacts import FileArtifactStore, read_first_line, read_header


class LatveriaEngine:
    """Reads artifacts and projects them onto the job record.

    It never writes state and never talks to a surface: job.json stays the
    state store's business (sole writer: job.py).
    """

    def __init__(self, artifacts: FileArtifactStore):
        self.artifacts = artifacts

    def sync(self, job: dict) -> dict:
        job_id = job["id"]

        intake_path = self.artifacts.job_dir(job_id) / "intake.md"
        if intake_path.exists():
            header = read_header(intake_path)
            job["intake"] = {
                "decision": header.get("DECISION"),
                "rescoped": header.get("RESCOPED") == "yes",
                "risk": header.get("RISK"),
                "surfaces": [
                    s.strip() for s in header.get("SURFACES", "").split(",")
                    if s.strip() and s.strip() != "none"
                ],
            }

        if job["round"]:
            round_path = self.artifacts.round_dir(job_id, job["round"])
            checks = round_path / "checks.md"
            job["gate"] = read_header(checks).get("GATE") if checks.exists() else None
            if job["agents"] and job["stage"] in {"review", "approve", "merging", "merged", "needs-human"}:
                reviews = {}
                for reviewer in job["agents"]["reviewers"]:
                    line = read_first_line(round_path / f"review-{reviewer}.md")
                    match = re.fullmatch(r"VERDICT:\s*(PASS|CHANGES)", line or "")
                    reviews[reviewer] = match.group(1) if match else ("pending" if line is None else "invalid")
                job["reviews"] = reviews
        return job
