#!/usr/bin/env python3
"""Pin count_networks boundary behaviour (issue #241)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import scripts.sync_readme as sync_readme


class CountNetworksTest(unittest.TestCase):
    def test_real_corpus_split_is_twelve_mainnet_three_testnet(self) -> None:
        self.assertEqual(sync_readme.count_networks(), (12, 3))

    def test_missing_directory_returns_default_split(self) -> None:
        original = sync_readme.FIXTURES_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                sync_readme.FIXTURES_DIR = Path(tmp) / "absent"
                self.assertEqual(sync_readme.count_networks(), (8, 1))
        finally:
            sync_readme.FIXTURES_DIR = original

    def test_counts_only_known_networks_with_accounts_and_ignores_bad_sidecars(self) -> None:
        original = sync_readme.FIXTURES_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                sync_readme.FIXTURES_DIR = root
                for name, net in [("pub", "public"), ("test", "testnet"), ("other", "future")]:
                    d = root / name
                    d.mkdir()
                    (d / "account.json").write_text("{}", encoding="utf-8")
                    (d / "fixture.toml").write_text(f'network = "{net}"\n', encoding="utf-8")
                bad = root / "bad"
                bad.mkdir()
                (bad / "account.json").write_text("{}", encoding="utf-8")
                (bad / "fixture.toml").write_text("not toml [[[", encoding="utf-8")
                self.assertEqual(sync_readme.count_networks(), (1, 1))
        finally:
            sync_readme.FIXTURES_DIR = original


if __name__ == "__main__":
    unittest.main()
