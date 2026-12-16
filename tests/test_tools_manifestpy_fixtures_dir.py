#!/usr/bin/env python3
"""Pin FIXTURES_DIR boundary behaviour for tools/manifest.py (issue #268)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import manifest


class ManifestFixturesDirTest(unittest.TestCase):
    def test_fixtures_dir_is_repo_root_fixtures_and_exists(self) -> None:
        self.assertEqual(manifest.FIXTURES_DIR, manifest.REPO_ROOT / "fixtures")
        self.assertTrue(manifest.FIXTURES_DIR.is_dir())

    def test_default_build_manifest_reads_fixtures_dir(self) -> None:
        records = manifest.build_manifest()
        self.assertGreater(len(records), 0)
        self.assertEqual(records, manifest.build_manifest(manifest.FIXTURES_DIR))

    def test_missing_or_empty_fixtures_dir_returns_empty_manifest(self) -> None:
        original = manifest.FIXTURES_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                manifest.FIXTURES_DIR = root / "absent"
                self.assertEqual(manifest.build_manifest(), [])
                manifest.FIXTURES_DIR = root
                self.assertEqual(manifest.build_manifest(), [])
        finally:
            manifest.FIXTURES_DIR = original

    def test_patching_fixtures_dir_changes_default_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = root / "plain-one"
            fixture.mkdir()
            (fixture / "account.json").write_text("{}\n", encoding="utf-8")
            (fixture / "fixture.toml").write_text(
                'id = "plain-one"\naccount_id = "G"\nnetwork = "public"\nledger = 1\n',
                encoding="utf-8",
            )
            with mock.patch.object(manifest, "FIXTURES_DIR", root):
                records = manifest.build_manifest()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], "plain-one")


if __name__ == "__main__":
    unittest.main()
