#!/usr/bin/env python3
"""``capture`` reads the network root document once per run (issue #201).

``verify_network`` fetched ``<endpoint>/`` to check the passphrase, then ``capture`` fetched
it again to write ``corpus/root-<network>.json``. That cost a second request on every run,
and the file written was not the document that had been verified: a root that changed
between the two reads was written unchecked. These tests serve a fake network through
``capture.fetch``, count the requests, and pin that the written root is the verified one.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402

ACCOUNT_ID = "GAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAWHF"
ENDPOINT = capture.ENDPOINTS["public"]
ROOT_URL = ENDPOINT + "/"
ACCOUNT_URL = f"{ENDPOINT}/accounts/{ACCOUNT_ID}"


class FakeNetwork:
    """Serves the root and one account through capture.fetch and records every request."""

    def __init__(self, roots: list[dict[str, object]]) -> None:
        self.roots = roots
        self.requests: Counter[str] = Counter()

    def __call__(self, url: str, cap: int) -> bytes:
        self.requests[url] += 1
        if url == ROOT_URL:
            index = min(self.requests[url], len(self.roots)) - 1
            return json.dumps(self.roots[index]).encode("utf-8")
        if url == ACCOUNT_URL:
            return json.dumps({"account_id": ACCOUNT_ID, "last_modified_ledger": 5}).encode()
        raise AssertionError(f"unexpected request: {url}")


def good_root(horizon_version: str = "30.0.0") -> dict[str, object]:
    return {
        "network_passphrase": capture.PASSPHRASES["public"],
        "horizon_version": horizon_version,
    }


class RootSingleFetch(unittest.TestCase):
    def setUp(self) -> None:
        stage = tempfile.TemporaryDirectory(prefix="root-single-fetch-")
        self.addCleanup(stage.cleanup)
        self.root = Path(stage.name)

    def run_capture(self, network: FakeNetwork) -> None:
        with mock.patch.object(capture, "fetch", network):
            capture.capture("single-fetch", ACCOUNT_ID, "root once", "public", self.root, False)

    def test_a_capture_asks_for_the_root_once_and_the_account_once(self) -> None:
        network = FakeNetwork([good_root()])

        self.run_capture(network)

        self.assertEqual(network.requests, Counter({ROOT_URL: 1, ACCOUNT_URL: 1}))

    def test_the_written_root_is_the_verified_document(self) -> None:
        network = FakeNetwork([good_root("30.0.0")])

        self.run_capture(network)

        written = json.loads((self.root / "corpus" / "root-public.json").read_text("utf-8"))
        self.assertEqual(written, good_root("30.0.0"))

    def test_a_root_that_changes_between_reads_cannot_replace_the_verified_one(self) -> None:
        # Under the old double fetch the second read, here a wrong network, was written.
        other: dict[str, object] = {
            "network_passphrase": "Test SDF Network ; September 2015",
            "horizon_version": "x",
        }
        network = FakeNetwork([good_root(), other])

        self.run_capture(network)

        written = json.loads((self.root / "corpus" / "root-public.json").read_text("utf-8"))
        self.assertEqual(written["network_passphrase"], capture.PASSPHRASES["public"])
        self.assertEqual(network.requests[ROOT_URL], 1)

    def test_a_refused_root_is_read_once_and_nothing_is_written(self) -> None:
        network = FakeNetwork([{"network_passphrase": "wrong"}])

        with self.assertRaises(capture.Refused):
            self.run_capture(network)

        self.assertEqual(network.requests, Counter({ROOT_URL: 1}))
        self.assertFalse((self.root / "fixtures").exists())
        self.assertFalse((self.root / "corpus").exists())

    def test_read_root_returns_the_version_and_the_exact_bytes(self) -> None:
        body = json.dumps(good_root("31.2.0")).encode("utf-8")

        with mock.patch.object(capture, "fetch", return_value=body) as fetch:
            version, returned = capture.read_root(ENDPOINT, capture.PASSPHRASES["public"])

        self.assertEqual(version, "31.2.0")
        self.assertIs(returned, body)
        fetch.assert_called_once_with(ROOT_URL, capture.ROOT_CAP)

    def test_verify_network_still_returns_only_the_version(self) -> None:
        body = json.dumps(good_root("31.2.0")).encode("utf-8")

        with mock.patch.object(capture, "fetch", return_value=body):
            self.assertEqual(
                capture.verify_network(ENDPOINT, capture.PASSPHRASES["public"]), "31.2.0"
            )


if __name__ == "__main__":
    unittest.main()
