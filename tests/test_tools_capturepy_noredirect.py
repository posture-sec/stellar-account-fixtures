#!/usr/bin/env python3
"""Pin NoRedirect boundary behaviour in tools/capture.py (issue #258)."""

from __future__ import annotations

import sys
import unittest
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402


class NoRedirectTest(unittest.TestCase):
    def test_is_a_redirect_handler_and_constructs_cleanly(self) -> None:
        self.assertTrue(issubclass(capture.NoRedirect, urllib.request.HTTPRedirectHandler))
        self.assertIsInstance(capture.NoRedirect(), urllib.request.HTTPRedirectHandler)

    def test_redirect_is_refused_with_exact_message(self) -> None:
        handler = capture.NoRedirect()
        request = urllib.request.Request("https://horizon.stellar.org/accounts/GPUBLIC")
        with self.assertRaises(capture.Refused) as raised:
            handler.redirect_request(
                request,
                None,  # type: ignore[arg-type]
                302,
                "Found",
                {},  # type: ignore[arg-type]
                "https://elsewhere.invalid/accounts/GPUBLIC",
            )
        self.assertEqual(
            str(raised.exception),
            "https://horizon.stellar.org/accounts/GPUBLIC answered 302 with a redirect to "
            "https://elsewhere.invalid/accounts/GPUBLIC; the corpus does not follow redirects",
        )

    def test_non_302_codes_are_also_refused(self) -> None:
        handler = capture.NoRedirect()
        request = urllib.request.Request("https://horizon.stellar.org/")
        for code in (301, 303, 307, 308):
            with self.subTest(code=code), self.assertRaises(capture.Refused):
                handler.redirect_request(
                    request,
                    None,  # type: ignore[arg-type]
                    code,
                    "Redirect",
                    {},  # type: ignore[arg-type]
                    "https://elsewhere.invalid/",
                )


if __name__ == "__main__":
    unittest.main()
