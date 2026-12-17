"""File-based artifacts: job folders, verdict files and the append-only event log."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path


def read_first_line(path: Path):
    try:
        return path.read_text(encoding="utf-8", errors="replace").split("\n", 1)[0].strip()
    except OSError:
        return None


def read_header(path: Path) -> dict:
    """KEY: value lines at the top of an artifact, up to the first blank line."""
    fields: dict = {}
    if not path.exists():
        return fields
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return fields
    for line in text.splitlines():
        if not line.strip():
            break
        key, _, value = line.partition(":")
        fields[key.strip().upper()] = value.strip()
    return fields


def read_section(path: Path, heading: str):
    """Body of a `## heading` section, or None."""
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    match = re.search(
        rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)",
        text,
        re.M | re.S,
    )
    return match.group(1).strip() if match else None


def quote(text: str) -> str:
    """Quote untrusted text (issue bodies) as markdown data."""
    return "\n".join("> " + line for line in (text.strip() or "(empty)").splitlines())


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class FileArtifactStore:
    """Evidence lives beside the job state; the event log is append-only."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def job_dir(self, job_id: str) -> Path:
        return self.root / job_id

    def round_dir(self, job_id: str, round_no: int) -> Path:
        return self.job_dir(job_id) / f"round-{round_no}"

    def append_event(self, job_id: str, event: dict) -> None:
        directory = self.job_dir(job_id)
        directory.mkdir(parents=True, exist_ok=True)
        line = json.dumps({"at": _now(), **event}, ensure_ascii=False)
        with open(directory / "events.jsonl", "a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    def events(self, job_id: str) -> list:
        """Transition records; a corrupt line is skipped, never fatal."""
        path = self.job_dir(job_id) / "events.jsonl"
        if not path.exists():
            return []
        out = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
        return out
