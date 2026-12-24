"""Synthetic manifest records omit uncaptured ledger provenance (#180)."""

import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.manifest import build_manifest


class SyntheticLedgerTest(unittest.TestCase):
    def test_synthetic_record_has_no_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Path(tmp) / "synthetic"
            fixture.mkdir()
            body = b'{"account_id":"G"}\n'
            (fixture / "account.json").write_bytes(body)
            (fixture / "fixture.toml").write_text(
                'kind = "synthetic"\nid = "synthetic"\n'
                'account_id = "G"\nnetwork = "public"\n'
                'scenario = "synthetic: test"\n',
                encoding="utf-8",
            )
            self.assertEqual(
                build_manifest(Path(tmp)),
                [
                    {
                        "id": "synthetic",
                        "account_id": "G",
                        "network": "public",
                        "kind": "synthetic",
                        "sha256": hashlib.sha256(body).hexdigest(),
                        "manifest_version": 1,
                    }
                ],
            )
