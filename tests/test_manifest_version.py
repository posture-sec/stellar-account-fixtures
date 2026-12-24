#!/usr/bin/env python3
"""Every manifest record says which record shape it is (issue #196).

The version rides on each record, not on a header line, so a consumer that reads every line
as a fixture keeps working and the format stays one JSON object per line. These tests pin
the field, its value, that it sits on every record of both kinds, that the five keys older
consumers read are still there, and that the command line prints no extra line.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from tools import manifest  # noqa: E402

MANIFEST_SCRIPT = REPO_ROOT / "tools" / "manifest.py"
FIELD = "manifest_version"
OLDER_KEYS = {"id", "account_id", "network", "ledger", "sha256"}


def write_fixture(root: Path, name: str, sidecar: str) -> None:
    directory = root / name
    directory.mkdir()
    (directory / "account.json").write_bytes(b"{}\n")
    (directory / "fixture.toml").write_bytes(sidecar.encode("utf-8"))


class ManifestVersion(unittest.TestCase):
    def test_the_version_is_one(self) -> None:
        self.assertEqual(manifest.MANIFEST_VERSION, 1)

    def test_every_shipped_record_carries_the_version(self) -> None:
        records = manifest.build_manifest()
        self.assertTrue(records)
        for record in records:
            self.assertEqual(record[FIELD], manifest.MANIFEST_VERSION, record["id"])
            self.assertIs(type(record[FIELD]), int)

    def test_older_consumers_still_find_their_five_keys(self) -> None:
        for record in manifest.build_manifest():
            if record["kind"] == "captured":
                self.assertLessEqual(OLDER_KEYS, set(record), record["id"])

    def test_a_synthetic_record_carries_it_too(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_fixture(root, "made-up", 'id = "made-up"\nkind = "synthetic"\n')
            write_fixture(root, "read-one", 'id = "read-one"\nkind = "captured"\nledger = 7\n')
            records = manifest.build_manifest(root)
        self.assertEqual([r["id"] for r in records], ["made-up", "read-one"])
        self.assertEqual([r[FIELD] for r in records], [1, 1])

    def test_the_command_line_prints_one_record_per_fixture_and_no_header(self) -> None:
        result = subprocess.run(
            [sys.executable, str(MANIFEST_SCRIPT)],
            capture_output=True,
            text=True,
            check=True,
        )
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), len(manifest.build_manifest()))
        parsed = [json.loads(line) for line in lines]
        self.assertTrue(all(isinstance(record, dict) for record in parsed))
        self.assertTrue(all(record[FIELD] == 1 for record in parsed))
        self.assertTrue(all("id" in record for record in parsed))
        ids = [record["id"] for record in parsed]
        self.assertEqual(ids, sorted(ids))


if __name__ == "__main__":
    unittest.main()
