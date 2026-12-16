#!/usr/bin/env python3
"""Pin PASSPHRASES boundary behaviour (issue #250)."""

from __future__ import annotations

import json
import unittest
from unittest import mock

from tools import capture


class PassphrasesTest(unittest.TestCase):
    def test_exact_passphrase_map(self) -> None:
        self.assertEqual(
            capture.PASSPHRASES,
            {
                "public": "Public Global Stellar Network ; September 2015",
                "testnet": "Test SDF Network ; September 2015",
            },
        )
        self.assertNotEqual(capture.PASSPHRASES["public"], capture.PASSPHRASES["testnet"])

    def test_verify_network_accepts_matching_passphrase_for_both_networks(self) -> None:
        for network, phrase in capture.PASSPHRASES.items():
            body = json.dumps({"network_passphrase": phrase, "horizon_version": "30.0.0"}).encode()
            with mock.patch.object(capture, "fetch", return_value=body) as fetch:
                self.assertEqual(
                    capture.verify_network(capture.ENDPOINTS[network], phrase), "30.0.0"
                )
                fetch.assert_called_once_with(capture.ENDPOINTS[network] + "/", capture.ROOT_CAP)

    def test_verify_network_refuses_other_network_and_empty_passphrase(self) -> None:
        body = json.dumps({"network_passphrase": capture.PASSPHRASES["public"]}).encode()
        with (
            mock.patch.object(capture, "fetch", return_value=body),
            self.assertRaisesRegex(capture.Refused, "network_passphrase"),
        ):
            capture.verify_network(capture.ENDPOINTS["testnet"], capture.PASSPHRASES["testnet"])
        empty = json.dumps({"network_passphrase": ""}).encode()
        with (
            mock.patch.object(capture, "fetch", return_value=empty),
            self.assertRaisesRegex(capture.Refused, "reports network_passphrase ''"),
        ):
            capture.verify_network(capture.ENDPOINTS["public"], capture.PASSPHRASES["public"])


if __name__ == "__main__":
    unittest.main()
