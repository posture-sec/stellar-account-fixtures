#!/usr/bin/env python3
"""Pin count_fixtures boundary behaviour (issue #240)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import scripts.sync_readme as sync_readme


class CountFixturesTest(unittest.TestCase):
    def test_real_corpus_matches_directories_with_account_json(self) -> None:
        expected = len(
            [
                p
                for p in sync_readme.FIXTURES_DIR.iterdir()
                if p.is_dir() and (p / "account.json").is_file()
            ]
        )
        self.assertEqual(sync_readme.count_fixtures(), expected)

    def test_missing_fixtures_directory_returns_zero(self) -> None:
        original = sync_readme.FIXTURES_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                sync_readme.FIXTURES_DIR = Path(tmp) / "absent"
                self.assertEqual(sync_readme.count_fixtures(), 0)
        finally:
            sync_readme.FIXTURES_DIR = original

    def test_empty_directory_is_zero_and_incomplete_directories_ignored(self) -> None:
        original = sync_readme.FIXTURES_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                sync_readme.FIXTURES_DIR = root
                self.assertEqual(sync_readme.count_fixtures(), 0)
                good = root / "good"
                good.mkdir()
                (good / "account.json").write_text("{}", encoding="utf-8")
                (good / "fixture.toml").write_text('kind = "captured"\n', encoding="utf-8")
                (root / "no-account").mkdir()
                (root / "stray-file").write_text("x", encoding="utf-8")
                self.assertEqual(sync_readme.count_fixtures(), 1)
        finally:
            sync_readme.FIXTURES_DIR = original


if __name__ == "__main__":
    unittest.main()
