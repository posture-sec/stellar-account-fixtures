#!/usr/bin/env python3
"""Pin the named REQUEST_TIMEOUT constant in tools/capture.py (issue #206).

Verifies that REQUEST_TIMEOUT is fixed at 15 seconds and that fetch() passes it to
OPENER.open on both initial requests and retries without changing the retry count or
backoff schedule.
"""

from __future__ import annotations

import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402

URL = "https://horizon.stellar.org/"


class FakeResponse:
    def __init__(self, body: bytes = b"{}", status: int = 200) -> None:
        self.body = body
        self.status = status

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def read(self, size: int) -> bytes:
        return self.body[:size]


class CaptureTimeoutTest(unittest.TestCase):
    def test_request_timeout_constant_is_fifteen_seconds(self) -> None:
        self.assertIsInstance(capture.REQUEST_TIMEOUT, int)
        self.assertEqual(capture.REQUEST_TIMEOUT, 15)

    def test_fetch_passes_request_timeout_to_opener_open(self) -> None:
        with mock.patch.object(capture.OPENER, "open", return_value=FakeResponse()) as opener:
            body = capture.fetch(URL, capture.ROOT_CAP)

        self.assertEqual(body, b"{}")
        opener.assert_called_once()
        self.assertEqual(opener.call_args.kwargs["timeout"], capture.REQUEST_TIMEOUT)
        self.assertEqual(opener.call_args.kwargs["timeout"], 15)

    def test_fetch_uses_named_constant_on_retries(self) -> None:
        with (
            mock.patch.object(capture, "REQUEST_TIMEOUT", 7),
            mock.patch.object(capture.time, "sleep") as sleep,
            mock.patch.object(
                capture.OPENER,
                "open",
                side_effect=[urllib.error.URLError("slow"), FakeResponse(b'{"ok":true}')],
            ) as opener,
        ):
            body = capture.fetch(URL, capture.ROOT_CAP)

        self.assertEqual(body, b'{"ok":true}')
        self.assertEqual([call.kwargs["timeout"] for call in opener.call_args_list], [7, 7])
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [1.5])


if __name__ == "__main__":
    unittest.main()
