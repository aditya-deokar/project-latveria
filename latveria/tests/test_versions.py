"""Release hygiene: versions stay in sync across surfaces."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def manifest() -> dict:
    return json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))


def opencode_package() -> dict:
    return json.loads(
        (ROOT / ".opencode" / "plugins" / "latveria" / "package.json").read_text(encoding="utf-8")
    )


class VersionSyncTest(unittest.TestCase):
    def test_semver(self):
        self.assertRegex(manifest()["version"], r"^\d+\.\d+\.\d+$")

    def test_manifest_and_opencode_package_agree(self):
        self.assertEqual(manifest()["version"], opencode_package()["version"])

    def test_changelog_documents_current_version(self):
        version = manifest()["version"]
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn(f"[{version}]", changelog)


if __name__ == "__main__":
    unittest.main()
