#!/usr/bin/env python3
"""Pin the missing-corpus count in scripts/sync_readme.py (issue #174).

``count_fixtures()`` used to return the integer 9 when ``fixtures/`` was not a directory,
so a checkout where the corpus failed to materialise published "9 verified" in the README
badge and the metrics table, and ``--check`` passed on a machine that held no corpus. The
count is a measurement of what is on disk, so a missing directory now measures as zero,
matching ``count_networks()`` which returns ``(0, 0)`` for the same absence. This suite
pins that choice and the unchanged count on the real checkout.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import scripts.sync_readme as sr

REPO_ROOT = Path(__file__).resolve().parents[1]


class ReadmeMissingCorpusTest(unittest.TestCase):
    def test_missing_directory_counts_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            sr.FIXTURES_DIR = Path(tmp_dir) / "absent"
            try:
                self.assertEqual(sr.count_fixtures(), 0)
            finally:
                sr.FIXTURES_DIR = REPO_ROOT / "fixtures"

    def test_the_real_corpus_still_counts_every_fixture(self) -> None:
        mainnet, testnet = sr.count_networks()
        self.assertEqual(sr.count_fixtures(), mainnet + testnet)

    def test_a_directory_without_both_files_is_not_counted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            fixtures = Path(tmp_dir) / "fixtures"
            fixtures.mkdir()
            (fixtures / "account-only").mkdir()
            (fixtures / "account-only" / "account.json").write_text("{}\n", encoding="utf-8")
            sr.FIXTURES_DIR = fixtures
            try:
                self.assertEqual(sr.count_fixtures(), 0)
            finally:
                sr.FIXTURES_DIR = REPO_ROOT / "fixtures"

    def test_zero_em_dashes(self) -> None:
        content = Path(__file__).read_text(encoding="utf-8")
        self.assertNotIn("\u2014", content)


if __name__ == "__main__":
    unittest.main()
