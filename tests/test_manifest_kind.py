#!/usr/bin/env python3
"""Pin the fixture kind in manifest records (issue #183)."""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.manifest import build_manifest


class ManifestKindTest(unittest.TestCase):
    def test_captured_and_synthetic_records_carry_kind(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = b'{"account_id": "G"}\n'
            digest = hashlib.sha256(body).hexdigest()

            captured = root / "captured-one"
            captured.mkdir()
            (captured / "account.json").write_bytes(body)
            (captured / "fixture.toml").write_text(
                'id = "captured-one"\n'
                'kind = "captured"\n'
                'account_id = "G"\n'
                'network = "public"\n'
                "ledger = 7\n"
                f'sha256 = "{digest}"\n',
                encoding="utf-8",
            )

            synthetic = root / "synthetic-one"
            synthetic.mkdir()
            (synthetic / "account.json").write_bytes(b"{}\n")
            (synthetic / "fixture.toml").write_text(
                'id = "synthetic-one"\n'
                'kind = "synthetic"\n'
                'account_id = "G"\n'
                'network = "public"\n',
                encoding="utf-8",
            )

            records = build_manifest(root)

        self.assertEqual(
            records,
            [
                {
                    "id": "captured-one",
                    "account_id": "G",
                    "network": "public",
                    "ledger": 7,
                    "kind": "captured",
                    "sha256": digest,
                },
                {
                    "id": "synthetic-one",
                    "account_id": "G",
                    "network": "public",
                    "ledger": None,
                    "kind": "synthetic",
                    "sha256": hashlib.sha256(b"{}\n").hexdigest(),
                },
            ],
        )

    def test_missing_kind_is_empty_string(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = root / "no-kind"
            fixture.mkdir()
            (fixture / "account.json").write_bytes(b"{}\n")
            (fixture / "fixture.toml").write_text(
                'id = "no-kind"\naccount_id = "G"\nnetwork = "public"\n', encoding="utf-8"
            )
            records = build_manifest(root)
        self.assertEqual(records[0]["kind"], "")

    def test_zero_em_dashes(self) -> None:
        content = Path(__file__).read_text(encoding="utf-8")
        self.assertNotIn("\u2014", content)


if __name__ == "__main__":
    unittest.main()
