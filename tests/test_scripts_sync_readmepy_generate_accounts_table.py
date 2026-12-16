#!/usr/bin/env python3
"""Pin generate_accounts_table boundary behaviour (issue #244)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import scripts.sync_readme as sync_readme


class GenerateAccountsTableTest(unittest.TestCase):
    def test_real_table_has_sorted_rows_for_every_capture(self) -> None:
        table = sync_readme.generate_accounts_table()
        self.assertTrue(table.startswith(sync_readme.ACCOUNTS_START))
        self.assertTrue(table.endswith(sync_readme.ACCOUNTS_END))
        rows = [line for line in table.splitlines() if line.startswith("| `")]
        expected = sorted(
            p.name
            for p in sync_readme.FIXTURES_DIR.iterdir()
            if p.is_dir() and (p / "account.json").is_file()
        )
        self.assertEqual(len(rows), len(expected))
        ids = [line.split("`")[1] for line in rows]
        self.assertEqual(ids, sorted(ids))

    def test_missing_fixtures_directory_returns_empty_marked_table(self) -> None:
        original = sync_readme.FIXTURES_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                sync_readme.FIXTURES_DIR = Path(tmp) / "absent"
                table = sync_readme.generate_accounts_table()
                expected = (
                    f"{sync_readme.ACCOUNTS_START}\n| Fixture | Why it is here |\n|---|---|\n"
                    f"{sync_readme.ACCOUNTS_END}"
                )
                self.assertEqual(table, expected)
        finally:
            sync_readme.FIXTURES_DIR = original

    def test_empty_directory_and_sidecar_fallback_sorting(self) -> None:
        original = sync_readme.FIXTURES_DIR
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                sync_readme.FIXTURES_DIR = root
                expected = (
                    f"{sync_readme.ACCOUNTS_START}\n| Fixture | Why it is here |\n|---|---|\n"
                    f"{sync_readme.ACCOUNTS_END}"
                )
                self.assertEqual(sync_readme.generate_accounts_table(), expected)
                for dirname, fid, scenario in [
                    ("b-dir", "z-id", "last"),
                    ("a-dir", "a-id", "first"),
                ]:
                    d = root / dirname
                    d.mkdir()
                    (d / "account.json").write_text("{}", encoding="utf-8")
                    (d / "fixture.toml").write_text(
                        f'id = "{fid}"\nscenario = "{scenario}"\n', encoding="utf-8"
                    )
                no_sidecar = root / "c-dir"
                no_sidecar.mkdir()
                (no_sidecar / "account.json").write_text("{}", encoding="utf-8")
                table = sync_readme.generate_accounts_table()
                self.assertLess(table.index("`a-id`"), table.index("`c-dir`"))
                self.assertLess(table.index("`c-dir`"), table.index("`z-id`"))
                self.assertIn("| `z-id` | last |", table)
        finally:
            sync_readme.FIXTURES_DIR = original


if __name__ == "__main__":
    unittest.main()
