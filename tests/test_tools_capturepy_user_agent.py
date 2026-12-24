#!/usr/bin/env python3
"""Pin USER_AGENT boundary behaviour (issue #251)."""

from __future__ import annotations

import unittest
import urllib.request
from unittest import mock

from tools import capture


class FakeResponse:
    status = 200

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def read(self, limit: int) -> bytes:
        return b"{}"[:limit]


class FakeOpener:
    def __init__(self) -> None:
        self.request: urllib.request.Request | None = None
        self.timeout: int | None = None

    def open(self, request: urllib.request.Request, timeout: int) -> FakeResponse:
        self.request = request
        self.timeout = timeout
        return FakeResponse()


class UserAgentTest(unittest.TestCase):
    def test_exact_user_agent_version(self) -> None:
        self.assertEqual(capture.USER_AGENT, "stellar-account-fixtures-capture/0.1")
        self.assertTrue(capture.USER_AGENT.startswith("stellar-account-fixtures-capture/"))
        self.assertFalse(capture.USER_AGENT.endswith("/0.2"))

    def test_fetch_sends_user_agent_and_fifteen_second_timeout(self) -> None:
        opener = FakeOpener()
        with mock.patch.object(capture, "OPENER", opener):
            self.assertEqual(capture.fetch("https://example.invalid/account", 10), b"{}")
        assert opener.request is not None
        self.assertEqual(opener.request.get_header("User-agent"), capture.USER_AGENT)
        self.assertEqual(opener.timeout, 15)

    def test_user_agent_is_not_empty_or_whitespace(self) -> None:
        self.assertTrue(capture.USER_AGENT.strip())
        with mock.patch.object(capture, "USER_AGENT", ""):
            opener = FakeOpener()
            with mock.patch.object(capture, "OPENER", opener):
                capture.fetch("https://example.invalid/account", 10)
            assert opener.request is not None
            self.assertFalse(opener.request.get_header("User-agent"))


if __name__ == "__main__":
    unittest.main()
