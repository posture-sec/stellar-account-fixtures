#!/usr/bin/env python3
"""Pin ROOT_CAP boundary behaviour in tools/capture.py (issue #253)."""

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


class RootCapTest(unittest.TestCase):
    def test_cap_is_exact_integer(self) -> None:
        self.assertEqual(capture.ROOT_CAP, 128_000)
        self.assertIs(type(capture.ROOT_CAP), int)
        self.assertLess(capture.ROOT_CAP, capture.ACCOUNT_CAP)

    def test_verify_network_reads_root_with_root_cap(self) -> None:
        seen: list[tuple[str, int]] = []

        def fake_fetch(url: str, cap: int) -> bytes:
            seen.append((url, cap))
            return json.dumps(
                {
                    "network_passphrase": capture.PASSPHRASES["testnet"],
                    "horizon_version": "30.0.0",
                }
            ).encode()

        with mock.patch.object(capture, "fetch", fake_fetch):
            version = capture.verify_network(
                capture.ENDPOINTS["testnet"], capture.PASSPHRASES["testnet"]
            )
        self.assertEqual(version, "30.0.0")
        self.assertEqual(seen, [(capture.ENDPOINTS["testnet"] + "/", capture.ROOT_CAP)])

    def test_cap_rejects_oversized_response_in_fetch(self) -> None:
        class Response:
            status = 200

            def __enter__(self) -> Response:
                return self

            def __exit__(self, *args: object) -> None:
                return None

            def read(self, n: int) -> bytes:
                return b"x" * (capture.ROOT_CAP + 1)

        request = mock.MagicMock()
        opener = mock.MagicMock()
        opener.open.return_value = Response()
        with (
            mock.patch.object(capture, "OPENER", opener),
            mock.patch("urllib.request.Request", return_value=request),
            self.assertRaises(capture.Refused) as raised,
        ):
            capture.fetch("https://example.invalid/", capture.ROOT_CAP)
        self.assertIn(f"exceeds the {capture.ROOT_CAP} byte cap", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
