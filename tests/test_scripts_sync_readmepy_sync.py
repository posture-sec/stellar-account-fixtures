#!/usr/bin/env python3
"""Pin sync boundary behaviour (issue #246)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import scripts.sync_readme as sync_readme

README_TEMPLATE = """# Title
<!-- METRICS:START -->old<!-- METRICS:END -->
<!-- ACCOUNTS:START -->old<!-- ACCOUNTS:END -->
<!-- SHAPE-GAPS:START -->old<!-- SHAPE-GAPS:END -->
"""


class SyncTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        (self.root / "README.md").write_text(README_TEMPLATE, encoding="utf-8")
        (self.root / "SCHEMA.md").write_text(
            "# Schema\n## 5. The shape vocabulary\n| `plain` | plain account |\n## 6. Other\n",
            encoding="utf-8",
        )
        fixture = self.root / "fixtures" / "plain-one"
        fixture.mkdir(parents=True)
        (fixture / "account.json").write_text("{}\n", encoding="utf-8")
        (fixture / "fixture.toml").write_text(
            'id = "plain-one"\nnetwork = "public"\nscenario = "plain"\nshape = ["plain"]\n'
            'sha256 = "abc"\naccount_id = "G"\nledger = 1\ncaptured_at = "t"\ncore = "c"\n',
            encoding="utf-8",
        )
        self.patches: list[Any] = [
            mock.patch.object(sync_readme, "README_PATH", self.root / "README.md"),
            mock.patch.object(sync_readme, "SCHEMA_PATH", self.root / "SCHEMA.md"),
            mock.patch.object(sync_readme, "FIXTURES_DIR", self.root / "fixtures"),
            mock.patch.object(sync_readme, "DATA_DIR", self.root / "site" / "data"),
            mock.patch.object(sync_readme, "count_tests", return_value=7),
        ]
        for patch in self.patches:
            patch.start()
            self.addCleanup(patch.stop)

    def test_check_mode_reports_stale_without_writing(self) -> None:
        readme = self.root / "README.md"
        before = readme.read_text(encoding="utf-8")
        self.assertFalse(sync_readme.sync(check=True))
        self.assertEqual(readme.read_text(encoding="utf-8"), before)
        self.assertFalse((self.root / "site" / "data" / "badge-tests.json").exists())

    def test_write_then_check_is_clean_and_badges_match_counts(self) -> None:
        self.assertTrue(sync_readme.sync())
        self.assertTrue(sync_readme.sync(check=True))
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn("**1 accounts** (1 Mainnet, 0 Test)", readme)
        self.assertIn("**7 passing**", readme)
        self.assertIn("All 1 shape labels have a fixture.", readme)
        badge = json.loads(
            (self.root / "site" / "data" / "badge-tests.json").read_text(encoding="utf-8")
        )
        self.assertEqual(badge["message"], "7 passed")

    def test_duplicate_shape_gap_markers_fail_closed(self) -> None:
        readme = self.root / "README.md"
        readme.write_text(README_TEMPLATE + "<!-- SHAPE-GAPS:START -->\n", encoding="utf-8")
        before = readme.read_text(encoding="utf-8")
        self.assertFalse(sync_readme.sync())
        self.assertEqual(readme.read_text(encoding="utf-8"), before)


if __name__ == "__main__":
    unittest.main()
