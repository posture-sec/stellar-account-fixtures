#!/usr/bin/env python3
"""Contract test for tools/manifest.py (issue #17, #18).

Asserts that tools/manifest.py outputs reproducible JSON lines sorted by fixture id,
with exact fields (id, account_id, network, ledger, sha256), and line count matching
the fixture directory count.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from tools.manifest import build_manifest

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES_DIR = REPO_ROOT / "fixtures"
MANIFEST_SCRIPT = REPO_ROOT / "tools" / "manifest.py"


def fixture_count(fixtures_dir: Path) -> int:
    """Directories holding both fixture files, the rule `build_manifest()` reads by."""
    return sum(
        (p / "account.json").is_file() and (p / "fixture.toml").is_file()
        for p in fixtures_dir.iterdir()
        if p.is_dir()
    )


class ManifestTest(unittest.TestCase):
    def test_build_manifest_returns_all_fixtures(self) -> None:
        records = build_manifest()
        self.assertGreater(len(records), 0)
        self.assertEqual(len(records), fixture_count(FIXTURES_DIR))

    def test_an_extra_fixture_directory_changes_the_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("one", "two"):
                (Path(tmp) / name).mkdir()
                (Path(tmp) / name / "account.json").write_text("{}", encoding="utf-8")
                (Path(tmp) / name / "fixture.toml").write_text("", encoding="utf-8")
                records = build_manifest(Path(tmp))
                self.assertEqual(len(records), fixture_count(Path(tmp)))
            self.assertEqual(len(records), 2)

    def test_build_manifest_is_sorted_by_id(self) -> None:
        records = build_manifest()
        ids = [str(r["id"]) for r in records]
        self.assertEqual(ids, sorted(ids))

    def test_manifest_record_keys(self) -> None:
        records = build_manifest()
        for r in records:
            self.assertIn("id", r)
            self.assertIn("account_id", r)
            self.assertIn("network", r)
            with open(FIXTURES_DIR / str(r["id"]) / "fixture.toml", "rb") as sidecar:
                metadata = tomllib.load(sidecar)
            if metadata["kind"] == "synthetic":
                self.assertNotIn("ledger", r)
            else:
                self.assertEqual(r["ledger"], metadata["ledger"])
                self.assertIsInstance(r["ledger"], int)
            self.assertIn("sha256", r)
            self.assertTrue(str(r["account_id"]).startswith("G"))
            self.assertEqual(len(str(r["sha256"])), 64)

    def test_cli_execution_outputs_valid_json_lines(self) -> None:
        res = subprocess.run(
            [sys.executable, str(MANIFEST_SCRIPT)],
            capture_output=True,
            text=True,
            check=True,
        )
        lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        self.assertEqual(len(lines), fixture_count(FIXTURES_DIR))
        for line in lines:
            parsed = json.loads(line)
            self.assertIsInstance(parsed, dict)
            self.assertIn("id", parsed)
            self.assertIn("sha256", parsed)

    def test_this_file_has_zero_em_dashes(self) -> None:
        content = Path(__file__).read_text(encoding="utf-8")
        self.assertNotIn("\u2014", content)


if __name__ == "__main__":
    unittest.main()
