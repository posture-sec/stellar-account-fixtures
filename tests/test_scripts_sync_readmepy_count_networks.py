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

    def test_missing_directory_returns_zero_split(self) -> None:
        original = sync_readme.FIXTURES_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                sync_readme.FIXTURES_DIR = Path(tmp) / "absent"
                self.assertEqual(sync_readme.count_networks(), (0, 0))
        finally:
            sync_readme.FIXTURES_DIR = original

    def write_known_and_unknown_networks(self, root: Path) -> None:
        for name, net in [("pub", "public"), ("test", "testnet"), ("other", "future")]:
            d = root / name
            d.mkdir()
            (d / "account.json").write_text("{}", encoding="utf-8")
            (d / "fixture.toml").write_text(f'network = "{net}"\n', encoding="utf-8")

    def test_counts_only_known_networks_with_accounts(self) -> None:
        original = sync_readme.FIXTURES_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                sync_readme.FIXTURES_DIR = root
                self.write_known_and_unknown_networks(root)
                self.assertEqual(sync_readme.count_networks(), (1, 1))
        finally:
            sync_readme.FIXTURES_DIR = original

    def test_a_bad_sidecar_is_refused_not_ignored(self) -> None:
        # This case used to assert that a sidecar which is not TOML was skipped, which is the
        # silent drop from the network split that issue #198 removes. It now pins the refusal.
        original = sync_readme.FIXTURES_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                sync_readme.FIXTURES_DIR = root
                self.write_known_and_unknown_networks(root)
                bad = root / "bad"
                bad.mkdir()
                (bad / "account.json").write_text("{}", encoding="utf-8")
                (bad / "fixture.toml").write_text("not toml [[[", encoding="utf-8")
                with self.assertRaisesRegex(
                    sync_readme.UnreadableSidecar,
                    r"^fixtures/bad/fixture\.toml: sidecar is not valid TOML: ",
                ):
                    sync_readme.count_networks()
        finally:
            sync_readme.FIXTURES_DIR = original


if __name__ == "__main__":
    unittest.main()
