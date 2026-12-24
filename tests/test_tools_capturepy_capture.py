#!/usr/bin/env python3
"""Pin capture boundary behaviour in tools/capture.py (issue #265)."""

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
FIXTURE_ID = "plain-one"


class FakeHorizon:
    def __init__(self, payload: dict[str, object]) -> None:
        self.payload = payload
        self.urls: list[str] = []

    def __call__(self, url: str, cap: int) -> bytes:
        self.urls.append(url)
        if "/accounts/" in url:
            return json.dumps(self.payload).encode()
        return json.dumps(
            {"network_passphrase": capture.PASSPHRASES["public"], "horizon_version": "test"}
        ).encode()


class CaptureTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fake = FakeHorizon({"account_id": ACCOUNT_ID, "last_modified_ledger": 10})

    def run_capture(self, **overrides: object) -> Path:
        args: dict[str, object] = {
            "fixture_id": FIXTURE_ID,
            "account_id": ACCOUNT_ID,
            "scenario": "plain test account",
            "network": "public",
            "root": self.root,
            "update": False,
        }
        args.update(overrides)
        with mock.patch.object(capture, "fetch", self.fake):
            return capture.capture(**args)  # type: ignore[arg-type]

    def test_valid_capture_writes_fixture_and_root_documents(self) -> None:
        directory = self.run_capture()
        self.assertEqual(directory, self.root / "fixtures" / FIXTURE_ID)
        self.assertTrue((directory / "account.json").is_file())
        self.assertTrue((directory / "fixture.toml").is_file())
        self.assertTrue((self.root / "corpus" / "root-public.json").is_file())
        self.assertTrue((self.root / "corpus" / "root-public.toml").is_file())

    def test_invalid_fixture_id_is_refused_before_fetch(self) -> None:
        with self.assertRaises(capture.Refused) as raised:
            self.run_capture(fixture_id="Bad_ID")
        self.assertEqual(str(raised.exception), "fixture id 'Bad_ID' is not kebab-case")
        self.assertEqual(self.fake.urls, [])

    def test_invalid_account_shape_is_refused_before_fetch(self) -> None:
        with self.assertRaises(capture.Refused) as raised:
            self.run_capture(account_id="M" + "A" * 55)
        self.assertIn("is not a G... ed25519 account id", str(raised.exception))
        self.assertEqual(self.fake.urls, [])

    def test_existing_directory_requires_update(self) -> None:
        self.run_capture()
        with self.assertRaises(capture.Refused) as raised:
            self.run_capture()
        self.assertIn("already exists; pass --update", str(raised.exception))

    def test_update_refuses_an_older_ledger(self) -> None:
        self.run_capture()
        older = FakeHorizon({"account_id": ACCOUNT_ID, "last_modified_ledger": 9})
        with (
            mock.patch.object(capture, "fetch", older),
            self.assertRaises(capture.Refused) as raised,
        ):
            capture.capture(FIXTURE_ID, ACCOUNT_ID, "plain test account", "public", self.root, True)
        self.assertIn("refusing to replace fixture ledger 10", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
