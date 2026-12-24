#!/usr/bin/env python3
"""Pin ACCOUNT_CAP boundary behaviour in tools/capture.py (issue #252)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402

ACCOUNT_ID = "GAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAWHF"


class AccountCapTest(unittest.TestCase):
    def test_cap_is_exact_integer(self) -> None:
        self.assertEqual(capture.ACCOUNT_CAP, 512_000)
        self.assertIs(type(capture.ACCOUNT_CAP), int)
        self.assertGreater(capture.ACCOUNT_CAP, capture.ROOT_CAP)

    def test_capture_requests_the_account_with_account_cap(self) -> None:
        caps: dict[str, int] = {}

        def fake_fetch(url: str, cap: int) -> bytes:
            caps["root" if url.endswith("/") else "account"] = cap
            if url.endswith("/"):
                return json.dumps(
                    {
                        "network_passphrase": capture.PASSPHRASES["public"],
                        "horizon_version": "test",
                    }
                ).encode()
            return json.dumps({"account_id": ACCOUNT_ID, "last_modified_ledger": 1}).encode()

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(capture, "fetch", fake_fetch):
            capture.capture(
                "plain-one", ACCOUNT_ID, "plain test account", "public", Path(tmp), False
            )
        self.assertEqual(caps["account"], capture.ACCOUNT_CAP)
        self.assertEqual(caps["root"], capture.ROOT_CAP)


if __name__ == "__main__":
    unittest.main()
