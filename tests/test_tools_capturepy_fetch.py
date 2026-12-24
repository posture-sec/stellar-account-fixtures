#!/usr/bin/env python3
"""Pin fetch boundary behaviour in tools/capture.py (issue #261)."""

from __future__ import annotations

import sys
import unittest
import urllib.error
from http.client import HTTPMessage
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200) -> None:
        self.body = body
        self.status = status

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self, n: int) -> bytes:
        return self.body[:n]


class FetchTest(unittest.TestCase):
    def test_returns_body_up_to_cap_and_sends_user_agent(self) -> None:
        opener = mock.MagicMock()
        opener.open.return_value = FakeResponse(b"hello")
        seen_requests: list[object] = []

        def fake_request(url: str, headers: dict[str, str] | None = None) -> object:
            seen_requests.append((url, headers))
            return "request"

        with (
            mock.patch.object(capture, "OPENER", opener),
            mock.patch("urllib.request.Request", side_effect=fake_request),
        ):
            body = capture.fetch("https://horizon.stellar.org/", 10)
        self.assertEqual(body, b"hello")
        self.assertEqual(
            seen_requests, [("https://horizon.stellar.org/", {"User-Agent": capture.USER_AGENT})]
        )

    def test_body_over_cap_is_refused(self) -> None:
        opener = mock.MagicMock()
        opener.open.return_value = FakeResponse(b"x" * 11)
        with (
            mock.patch.object(capture, "OPENER", opener),
            self.assertRaises(capture.Refused) as raised,
        ):
            capture.fetch("https://horizon.stellar.org/", 10)
        self.assertIn("exceeds the 10 byte cap", str(raised.exception))

    def test_4xx_is_refused_without_sleeping(self) -> None:
        error = urllib.error.HTTPError(
            "https://horizon.stellar.org/accounts/G", 404, "Not Found", HTTPMessage(), None
        )
        opener = mock.MagicMock()
        opener.open.side_effect = error
        with (
            mock.patch.object(capture, "OPENER", opener),
            mock.patch.object(capture.time, "sleep") as sleep,
            self.assertRaises(capture.Refused) as raised,
        ):
            capture.fetch("https://horizon.stellar.org/accounts/G", 10)
        self.assertEqual(
            str(raised.exception), "https://horizon.stellar.org/accounts/G returned HTTP 404"
        )
        sleep.assert_not_called()
        self.assertEqual(opener.open.call_count, 1)

    def test_5xx_is_retried_three_times_then_fails(self) -> None:
        error = urllib.error.HTTPError(
            "https://horizon.stellar.org/", 500, "Server Error", HTTPMessage(), None
        )
        opener = mock.MagicMock()
        opener.open.side_effect = error
        with (
            mock.patch.object(capture, "OPENER", opener),
            mock.patch.object(capture.time, "sleep") as sleep,
            self.assertRaises(RuntimeError) as raised,
        ):
            capture.fetch("https://horizon.stellar.org/", 10)
        self.assertIn("unreachable after 3 attempts", str(raised.exception))
        self.assertEqual(opener.open.call_count, 3)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [1.5, 3.0, 4.5])


if __name__ == "__main__":
    unittest.main()
