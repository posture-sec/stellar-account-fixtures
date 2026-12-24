#!/usr/bin/env python3
"""Pin main boundary behaviour in tools/capture.py (issue #266)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402

ACCOUNT_ID = "GAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAWHF"


class FakeFetch:
    def __call__(self, url: str, cap: int) -> bytes:
        if "/accounts/" in url:
            return json.dumps({"account_id": ACCOUNT_ID, "last_modified_ledger": 5}).encode()
        return json.dumps(
            {"network_passphrase": capture.PASSPHRASES["public"], "horizon_version": "test"}
        ).encode()


class CaptureMainTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def argv(self, fixture_id: str = "plain-one") -> list[str]:
        return [
            "--network",
            "public",
            "--account",
            ACCOUNT_ID,
            "--id",
            fixture_id,
            "--scenario",
            "plain test account",
            "--root",
            str(self.root),
        ]

    def test_success_returns_zero_and_prints_relative_directory(self) -> None:
        stdout = io.StringIO()
        with mock.patch.object(capture, "fetch", FakeFetch()), redirect_stdout(stdout):
            code = capture.main(self.argv())
        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue().strip(), "wrote fixtures/plain-one")

    def test_refused_input_returns_two_with_diagnostic(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = capture.main(self.argv(fixture_id="Bad_ID"))
        self.assertEqual(code, 2)
        self.assertEqual(
            stderr.getvalue().strip(), "capture refused: fixture id 'Bad_ID' is not kebab-case"
        )

    def test_runtime_failure_returns_one_with_diagnostic(self) -> None:
        stderr = io.StringIO()
        with (
            mock.patch.object(capture, "capture", side_effect=RuntimeError("boom")),
            redirect_stderr(stderr),
        ):
            code = capture.main(self.argv())
        self.assertEqual(code, 1)
        self.assertEqual(stderr.getvalue().strip(), "capture failed: boom")

    def test_missing_required_argument_exits_two(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
            capture.main([])
        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
