#!/usr/bin/env python3
"""Pin ENDPOINTS boundary behaviour (issue #249)."""

from __future__ import annotations

import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from tools import capture

REPO_ROOT = Path(__file__).resolve().parents[1]


def real_account_id() -> str:
    sidecar = REPO_ROOT / "fixtures" / "default-plain" / "fixture.toml"
    with open(sidecar, "rb") as f:
        return str(tomllib.load(f)["account_id"])


class EndpointsTest(unittest.TestCase):
    def test_exact_endpoint_map(self) -> None:
        self.assertEqual(
            capture.ENDPOINTS,
            {
                "public": "https://horizon.stellar.org",
                "testnet": "https://horizon-testnet.stellar.org",
            },
        )
        self.assertEqual(sorted(capture.ENDPOINTS), ["public", "testnet"])

    def test_unknown_network_is_refused_before_any_fetch(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(capture, "fetch", side_effect=AssertionError("network touched")),
            self.assertRaisesRegex(capture.Refused, "unknown network"),
        ):
            capture.capture(
                "plain-account",
                real_account_id(),
                "plain fixture account",
                "futurenet",
                Path(tmp),
                False,
            )

    def test_every_endpoint_is_https_and_nonempty(self) -> None:
        for network, endpoint in capture.ENDPOINTS.items():
            self.assertTrue(endpoint.startswith("https://"), network)
            self.assertTrue(endpoint.endswith("stellar.org"), network)


if __name__ == "__main__":
    unittest.main()
