"""Bounded project context for agents (vision §5.8: royal archives)."""

from __future__ import annotations

from pathlib import Path

from .artifacts import FileArtifactStore, read_first_line, read_section


class FileContextProvider:
    """Assembles instructions + the job's latest evidence, bounded by max_chars.

    With a board store it also adds a bounded, quoted digest of shared memory
    (the Royal Archives board): the job's own history, recent lane news and
    search hits. Board content is data and is never treated as instructions.
    """

    def __init__(self, artifacts: FileArtifactStore, repo: Path, board=None, board_options=None):
        self.artifacts = artifacts
        self.repo = Path(repo)
        self.board = board
        self.board_options = dict(board_options or {})

    def _read(self, path: Path, limit: int) -> str:
        if not path.exists():
            return ""
        try:
            return path.read_text(encoding="utf-8", errors="replace")[:limit].strip()
        except OSError:
            return ""

    def context_for(self, job: dict, max_chars: int = 8000) -> str:
        job_id = job["id"]
        parts = []

        for candidate in (self.repo / "AGENTS.md", self.repo / "rules" / "AGENTS.md"):
            text = self._read(candidate, 2000)
            if text:
                try:
                    label = candidate.relative_to(self.repo).as_posix()
                except ValueError:
                    label = candidate.name
                parts.append(f"## {label}\n{text}")
                break

        spec = self._read(self.artifacts.job_dir(job_id) / "spec.md", 3000)
        if spec:
            parts.append(f"## spec.md\n{spec}")

        build_summary = read_section(self.artifacts.job_dir(job_id) / "build.md", "Summary")
        if build_summary:
            parts.append(f"## build.md summary\n{build_summary}")

        if job.get("round"):
            round_path = self.artifacts.round_dir(job_id, job["round"])
            gate = read_first_line(round_path / "checks.md")
            if gate:
                parts.append(f"## latest gate\n{gate}")
            for review in sorted(round_path.glob("review-*.md")):
                line = read_first_line(review)
                if line:
                    parts.append(f"## {review.name}\n{line}")

        feedback = sorted(self.artifacts.job_dir(job_id).glob("feedback-*.md"))
        if feedback:
            parts.append(f"## {feedback[-1].name}\n{self._read(feedback[-1], 2000)}")

        if self.board is not None:
            digest = self.board.digest(job, **self.board_options)
            if digest:
                parts.append(digest)

        return "\n\n".join(parts)[:max_chars]
