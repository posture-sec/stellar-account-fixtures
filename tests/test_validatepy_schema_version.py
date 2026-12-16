#!/usr/bin/env python3
"""Pin SCHEMA_VERSION boundary behaviour in validate.py (issue #271)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import validate  # noqa: E402

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
WHERE = "fixtures/plain"


def account_id() -> str:
    body = bytes([48]) + bytes(range(32))
    raw = body + validate.crc16_xmodm(body).to_bytes(2, "little")
    bits = int.from_bytes(raw, "big")
    return "".join(ALPHABET[(bits >> (5 * (55 - index))) & 0x1F] for index in range(56))


ACCOUNT = account_id()
SIDECAR = f"""# Test sidecar.
schema_version = {{version}}
id = "plain"
kind = "captured"
scenario = "a plain account used to test the schema version gate"
account_id = "{ACCOUNT}"
network = "public"
source_url = "https://horizon.stellar.org/accounts/{ACCOUNT}"
captured_at = "2026-11-02T00:00:00Z"
ledger = 1
horizon_version = "30.0.0"
sha256 = "{"0" * 64}"
shape = ["no_data"]
"""


class SchemaVersionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="schema-version-pin-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / "fixture.toml"

    def load(self, declared: str) -> validate.Corpus:
        self.path.write_text(SIDECAR.format(version=declared), encoding="utf-8")
        corpus = validate.Corpus(self.root)
        validate.load_manifest(corpus, self.path, WHERE)
        return corpus

    def test_version_is_exact_integer_one(self) -> None:
        self.assertEqual(validate.SCHEMA_VERSION, 1)
        self.assertIs(type(validate.SCHEMA_VERSION), int)
        self.assertNotEqual(validate.SCHEMA_VERSION, 2)

    def test_current_version_boundary_is_accepted_cleanly(self) -> None:
        self.assertEqual(self.load(str(validate.SCHEMA_VERSION)).problems, [])

    def test_next_version_and_string_are_rejected_with_exact_message(self) -> None:
        self.assertEqual(
            self.load(str(validate.SCHEMA_VERSION + 1)).problems,
            [f"{WHERE}: schema_version 2, this tool reads 1"],
        )
        self.assertEqual(
            self.load(f'"{validate.SCHEMA_VERSION}"').problems,
            [f"{WHERE}: schema_version '1' must be an integer"],
        )


if __name__ == "__main__":
    unittest.main()
