#!/usr/bin/env python3
"""Pin the manifest hash check against tampered account bytes (issue #184)."""

from __future__ import annotations

import hashlib
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from tools import manifest


def write_captured(root: Path) -> Path:
    fixture = root / "captured-one"
    fixture.mkdir()
    body = b'{"account_id": "G"}\n'
    (fixture / "account.json").write_bytes(body)
    digest = hashlib.sha256(body).hexdigest()
    (fixture / "fixture.toml").write_text(
        'id = "captured-one"\n'
        'kind = "captured"\n'
        'account_id = "G"\n'
        'network = "public"\n'
        "ledger = 7\n"
        f'sha256 = "{digest}"\n',
        encoding="utf-8",
    )
    return fixture


class ManifestHashTest(unittest.TestCase):
    def test_record_hash_comes_from_account_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = write_captured(root)
            body = (fixture / "account.json").read_bytes()
            records = manifest.build_manifest(root)
        self.assertEqual(records[0]["sha256"], hashlib.sha256(body).hexdigest())

    def test_tampered_bytes_raise_manifest_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = write_captured(root)
            (fixture / "account.json").write_bytes(b'{"account_id": "tampered"}\n')
            with self.assertRaises(manifest.ManifestError):
                manifest.build_manifest(root)

    def test_main_prints_mismatch_on_stderr_and_exits_non_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = write_captured(root)
            (fixture / "account.json").write_bytes(b'{"account_id": "tampered"}\n')
            stderr = io.StringIO()
            with (
                mock.patch.object(manifest, "FIXTURES_DIR", root),
                mock.patch.object(sys, "argv", ["manifest.py"]),
                redirect_stderr(stderr),
            ):
                code = manifest.main()
        self.assertNotEqual(code, 0)
        self.assertIn("does not match account.json", stderr.getvalue())

    def test_zero_em_dashes(self) -> None:
        content = Path(__file__).read_text(encoding="utf-8")
        self.assertNotIn("\u2014", content)


if __name__ == "__main__":
    unittest.main()
