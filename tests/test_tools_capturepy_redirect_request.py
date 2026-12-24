#!/usr/bin/env python3
"""Pin NoRedirect.redirect_request boundary behaviour in tools/capture.py (issue #259)."""

from __future__ import annotations

import sys
import unittest
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402


def bare_redirect_request(newurl: str, code: int = 302) -> None:
    handler = capture.NoRedirect()
    request = urllib.request.Request("https://horizon.stellar.org/accounts/GPUBLIC")
    handler.redirect_request(
        request,
        None,  # type: ignore[arg-type]
        code,
        "Found",
        {},  # type: ignore[arg-type]
        newurl,
    )


class RedirectRequestTest(unittest.TestCase):
    def test_any_redirect_is_refused_with_source_and_target(self) -> None:
        with self.assertRaises(capture.Refused) as raised:
            bare_redirect_request("https://example.invalid/elsewhere")
        self.assertEqual(
            str(raised.exception),
            "https://horizon.stellar.org/accounts/GPUBLIC answered 302 with a redirect to "
            "https://example.invalid/elsewhere; the corpus does not follow redirects",
        )

    def test_other_3xx_codes_carry_their_status(self) -> None:
        with self.assertRaises(capture.Refused) as raised:
            bare_redirect_request("https://horizon.stellar.org/other", code=301)
        self.assertIn("answered 301 with a redirect to", str(raised.exception))

    def test_is_an_http_redirect_handler(self) -> None:
        self.assertTrue(issubclass(capture.NoRedirect, urllib.request.HTTPRedirectHandler))


if __name__ == "__main__":
    unittest.main()
