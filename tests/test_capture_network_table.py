#!/usr/bin/env python3
"""The network passphrases come from validate.py so the tool and validator cannot drift.

Issue #194. `tools/capture.py` verifies a fetched root document against its passphrase map while
`validate.py` checks the recorded root document against `NETWORKS`. The passphrases used
to be written twice, so a correction to one table left the other stale and the failure
looked like a network problem. The capture tool now derives `PASSPHRASES` from
`validate.NETWORKS`, keeping the endpoint URLs in the tool. This suite pins that the two
tables name the same networks with the same values and that the literal passphrases no
longer appear in the capture source.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import validate  # noqa: E402
from tools import capture  # noqa: E402

CAPTURE_SOURCE = (REPO_ROOT / "tools" / "capture.py").read_text(encoding="utf-8")


class CaptureNetworkTable(unittest.TestCase):
    def test_every_endpoint_network_has_a_matching_passphrase_in_the_validator(self) -> None:
        for network, endpoint in capture.ENDPOINTS.items():
            with self.subTest(network=network):
                self.assertIn(network, validate.NETWORKS)
                validator_endpoint, validator_passphrase = validate.NETWORKS[network]
                self.assertEqual(capture.PASSPHRASES[network], validator_passphrase)
                self.assertEqual(endpoint, validator_endpoint)

    def test_the_two_tables_name_the_same_networks(self) -> None:
        self.assertEqual(set(capture.ENDPOINTS), set(validate.NETWORKS))
        self.assertEqual(set(capture.PASSPHRASES), set(validate.NETWORKS))

    def test_the_capture_passphrase_map_is_derived_from_the_validator_table(self) -> None:
        self.assertEqual(
            capture.PASSPHRASES,
            {network: passphrase for network, (_, passphrase) in validate.NETWORKS.items()},
        )

    def test_the_passphrase_literals_do_not_appear_in_the_capture_source(self) -> None:
        for network, (_, passphrase) in validate.NETWORKS.items():
            with self.subTest(network=network):
                self.assertFalse(
                    passphrase in CAPTURE_SOURCE,
                    f"tools/capture.py embeds the {network} passphrase; derive it from "
                    "validate.NETWORKS instead",
                )

    def test_the_capture_source_still_holds_the_endpoint_urls(self) -> None:
        for network, (endpoint, _) in validate.NETWORKS.items():
            with self.subTest(network=network):
                self.assertIn(f'"{network}": "{endpoint}"', CAPTURE_SOURCE)


if __name__ == "__main__":
    unittest.main()
