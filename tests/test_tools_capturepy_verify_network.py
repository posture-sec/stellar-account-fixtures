#!/usr/bin/env python3
"""Pin verify_network boundary behaviour in tools/capture.py (issue #262)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402

ENDPOINT = capture.ENDPOINTS["public"]
PASSPHRASE = capture.PASSPHRASES["public"]


class VerifyNetworkTest(unittest.TestCase):
    def run_verify(self, root: dict[str, object] | list[object] | bytes) -> str:
        body = json.dumps(root).encode() if isinstance(root, (dict, list)) else root
        with mock.patch.object(capture, "fetch", return_value=body):
            return capture.verify_network(ENDPOINT, PASSPHRASE)

    def test_returns_coreversion_before_horizon_version(self) -> None:
        self.assertEqual(
            self.run_verify(
                {"network_passphrase": PASSPHRASE, "coreversion": "30.0.0", "horizon_version": "x"}
            ),
            "30.0.0",
        )

    def test_falls_back_to_horizon_version_then_unknown(self) -> None:
        self.assertEqual(
            self.run_verify({"network_passphrase": PASSPHRASE, "horizon_version": "30.1.0"}),
            "30.1.0",
        )
        self.assertEqual(self.run_verify({"network_passphrase": PASSPHRASE}), "unknown")

    def test_wrong_passphrase_is_refused(self) -> None:
        with self.assertRaises(capture.Refused) as raised:
            self.run_verify({"network_passphrase": "Test SDF Network ; September 2015"})
        self.assertIn("reports network_passphrase", str(raised.exception))

    def test_non_json_and_non_object_roots_are_refused(self) -> None:
        with self.assertRaises(capture.Refused) as raised:
            self.run_verify(b"<html>")
        self.assertIn("did not return a JSON root document", str(raised.exception))
        with self.assertRaises(capture.Refused) as raised:
            self.run_verify([1, 2, 3])
        self.assertIn("expected an object", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
