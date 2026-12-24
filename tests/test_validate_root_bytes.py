#!/usr/bin/env python3
"""Root documents are held to the byte rules the fixture files already follow (issue #191).

`corpus/root-<network>.json` is the proof of network identity for every fixture captured
from that network. Each case here rebuilds one shipped root document with CRLF endings,
no trailing newline or a leading UTF-8 byte order mark, refreshes the digest its sidecar
records, and asserts the one problem line on that path. The shipped files are read
unchanged and pass.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import validate  # noqa: E402

BOM = b"\xef\xbb\xbf"
CRLF_MESSAGE = "root document has CRLF line endings"
NO_NEWLINE_MESSAGE = "root document does not end with a newline"
BOM_MESSAGE = (
    "root document starts with a UTF-8 byte order mark (EF BB BF); save it as UTF-8 without a BOM"
)


class RootDocumentBytes(unittest.TestCase):
    networks = ("public", "testnet")

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(REPO_ROOT / "fixtures", self.root / "fixtures")
        shutil.copytree(REPO_ROOT / "corpus", self.root / "corpus")

    def root_path(self, network: str) -> Path:
        return self.root / "corpus" / f"root-{network}.json"

    def write_root_bytes(self, network: str, data: bytes) -> None:
        """Replace a root document and refresh the digest its sidecar records."""
        path = self.root_path(network)
        path.write_bytes(data)
        sidecar = path.with_suffix(".toml")
        text = sidecar.read_text(encoding="utf-8")
        digest = hashlib.sha256(data).hexdigest()
        sidecar.write_text(
            re.sub(r'^sha256 = ".*"$', f'sha256 = "{digest}"', text, count=1, flags=re.MULTILINE),
            encoding="utf-8",
        )

    def assert_only_problem(self, network: str, message: str) -> None:
        problems, _ = validate.validate(self.root)
        self.assertEqual(problems, [f"corpus/root-{network}.json: {message}"])

    def test_the_shipped_root_documents_pass_unchanged(self) -> None:
        problems, _ = validate.validate(self.root)
        self.assertEqual(problems, [])
        for network in self.networks:
            raw = (REPO_ROOT / "corpus" / f"root-{network}.json").read_bytes()
            self.assertNotIn(b"\r", raw, network)
            self.assertTrue(raw.endswith(b"\n"), network)
            self.assertFalse(raw.startswith(BOM), network)

    def test_crlf_line_endings_are_refused(self) -> None:
        for network in self.networks:
            with self.subTest(network=network):
                original = self.root_path(network).read_bytes()
                self.write_root_bytes(network, original.replace(b"\n", b"\r\n"))
                self.assert_only_problem(network, CRLF_MESSAGE)
                self.write_root_bytes(network, original)

    def test_a_missing_final_newline_is_refused(self) -> None:
        for network in self.networks:
            with self.subTest(network=network):
                original = self.root_path(network).read_bytes()
                self.write_root_bytes(network, original.rstrip(b"\n"))
                self.assert_only_problem(network, NO_NEWLINE_MESSAGE)
                self.write_root_bytes(network, original)

    def test_a_byte_order_mark_is_refused(self) -> None:
        for network in self.networks:
            with self.subTest(network=network):
                original = self.root_path(network).read_bytes()
                self.write_root_bytes(network, BOM + original)
                self.assert_only_problem(network, BOM_MESSAGE)
                self.write_root_bytes(network, original)

    def test_the_bom_message_constant_is_the_pinned_text(self) -> None:
        self.assertEqual(validate.ROOT_BOM_PROBLEM, BOM_MESSAGE)


if __name__ == "__main__":
    unittest.main()
