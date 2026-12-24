"""Capture and validation agree on bounded seed-shaped tokens (#189)."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_capture_seed_no_dir import ACCOUNT_ID, FakeHorizon

import validate
from test_validate import ZERO_SEED
from tools import capture


class SeedBoundariesTest(unittest.TestCase):
    def test_long_base32_run_is_public_data(self) -> None:
        sample = "S" + "A" * 59
        self.assertEqual(validate.seed_findings(sample, "body"), [])
        body = json.dumps(
            {"account_id": ACCOUNT_ID, "last_modified_ledger": 1, "note": sample}
        ).encode()
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(capture, "fetch", FakeHorizon(body)),
        ):
            directory = capture.capture(
                "sample", ACCOUNT_ID, "a scenario", "public", Path(tmp), False
            )
            self.assertEqual(json.loads((directory / "account.json").read_bytes())["note"], sample)

    def test_checksum_valid_seed_is_still_refused_without_writing(self) -> None:
        self.assertTrue(validate.is_valid_seed(ZERO_SEED))
        body = json.dumps({"account_id": ACCOUNT_ID, "note": ZERO_SEED}).encode()
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(capture, "fetch", FakeHorizon(body)),
        ):
            with self.assertRaisesRegex(capture.Refused, "contains a seed-shaped string"):
                capture.capture("sample", ACCOUNT_ID, "a scenario", "public", Path(tmp), False)
            self.assertEqual(list(Path(tmp).iterdir()), [])
