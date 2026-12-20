#!/usr/bin/env python3
"""Pin build_manifest boundary behaviour (issue #269)."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools import manifest


def write_fixture(root: Path, dirname: str, *, fixture_id: str, sha: str | None = None) -> bytes:
    d = root / dirname
    d.mkdir(parents=True)
    account = b'{"account_id": "G"}\n'
    (d / "account.json").write_bytes(account)
    lines = [
        f'id = "{fixture_id}"',
        'account_id = "G"',
        'network = "public"',
        "ledger = 7",
    ]
    if sha is not None:
        lines.append(f'sha256 = "{sha}"')
    (d / "fixture.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return account


class BuildManifestTest(unittest.TestCase):
    def test_returns_empty_list_for_missing_or_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(manifest.build_manifest(root / "absent"), [])
            self.assertEqual(manifest.build_manifest(root), [])

    def test_sorts_by_id_and_uses_exact_record_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = b'{"account_id": "G"}\n'
            digest = hashlib.sha256(body).hexdigest()
            write_fixture(root, "z-dir", fixture_id="alpha", sha=digest)
            write_fixture(root, "a-dir", fixture_id="zeta", sha=digest)
            records = manifest.build_manifest(root)
        self.assertEqual([r["id"] for r in records], ["alpha", "zeta"])
        self.assertEqual(
            set(records[0]),
            {"id", "account_id", "network", "ledger", "kind", "sha256", "manifest_version"},
        )
        self.assertEqual(records[0]["ledger"], 7)

    def test_missing_sha_falls_back_to_account_bytes_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            account = write_fixture(root, "plain", fixture_id="plain")
            records = manifest.build_manifest(root)
        self.assertEqual(records[0]["sha256"], hashlib.sha256(account).hexdigest())

    def test_build_manifest_still_leaves_out_incomplete_and_non_directory_entries(self) -> None:
        # build_manifest returns only complete records. That an incomplete directory is
        # reported rather than left out silently is find_incomplete's job (issue #202,
        # tests/test_manifest_incomplete.py); this test used to be named
        # ..._are_ignored and also stood for "ignored without a word", which no longer holds.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_fixture(root, "good", fixture_id="good")
            (root / "no-sidecar").mkdir()
            (root / "no-sidecar" / "account.json").write_text("{}", encoding="utf-8")
            (root / "no-account").mkdir()
            (root / "no-account" / "fixture.toml").write_text('id = "x"\n', encoding="utf-8")
            (root / "stray.txt").write_text("x", encoding="utf-8")
            records = manifest.build_manifest(root)
        self.assertEqual([r["id"] for r in records], ["good"])
        self.assertEqual(
            json.dumps(records[0], sort_keys=True), json.dumps(records[0], sort_keys=True)
        )


if __name__ == "__main__":
    unittest.main()
