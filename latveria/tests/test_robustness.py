"""Property-style robustness checks for parsers of untrusted input.

No third-party fuzzing library: a fixed-seed generator plus the assertion that
parsers either return a value or raise the documented `Refused`, never an
arbitrary exception.
"""

import random
import string
import tempfile
import unittest
from pathlib import Path

from latveria.core.artifacts import read_first_line, read_header, read_section
from latveria.core.board import BoardStore
from latveria.core.campaign import validate_campaign
from latveria.core.errors import Refused
from latveria.core.state import validate_job


class RobustnessTest(unittest.TestCase):
    def test_board_tolerates_garbage(self):
        rng = random.Random(7)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "board"
            root.mkdir()
            lines = ["".join(rng.choice(string.printable) for _ in range(rng.randrange(0, 80))) for _ in range(200)]
            (root / "general.jsonl").write_text("\n".join(lines), encoding="utf-8")
            board = BoardStore(root, min_gap_s=0)
            self.assertIsInstance(board.entries(), list)
            self.assertEqual(board.append("general", "still works")["channel"], "general")

    def test_validators_only_raise_refused(self):
        rng = random.Random(11)
        junk = [None, 1, "x", [], {}, {"id": "c-001"}]
        junk += [
            {
                "id": "c-001", "mission": "m", "status": rng.choice(["running", "bad", None]),
                "round": rng.randrange(0, 5), "max_rounds": rng.randrange(0, 5),
                "budget_usd": 1.0, "spent_usd": 0.0, "lanes": [],
                "candidates": [rng.choice([{}, {"id": "x"}])], "started": "now",
            }
            for _ in range(20)
        ]
        for value in junk:
            for validator in (validate_campaign, validate_job):
                try:
                    validator(value)
                except Refused:
                    pass

    def test_artifact_readers_tolerate_garbage(self):
        rng = random.Random(3)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "checks.md"
            path.write_text("".join(rng.choice(string.printable) for _ in range(500)), encoding="utf-8")
            self.assertIsInstance(read_header(path), dict)
            self.assertIn(type(read_section(path, "Summary")), (str, type(None)))

    def test_artifact_readers_tolerate_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "checks.md"
            path.write_bytes(b"GATE: PASS\n\xff\xfe not utf8\n")
            self.assertEqual(read_header(path).get("GATE"), "PASS")
            self.assertIsNone(read_section(path, "Summary"))
            path.write_bytes(b"\xff\xfe")
            self.assertIsNotNone(read_first_line(path))
            self.assertEqual(read_header(path), {"\ufffd\ufffd": ""})


if __name__ == "__main__":
    unittest.main()
