#!/usr/bin/env python3
"""Pin OPENER boundary behaviour in tools/capture.py (issue #260)."""

from __future__ import annotations

import sys
import unittest
import urllib.request
from pathlib import Path
from typing import Any, cast

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402


class OpenerTest(unittest.TestCase):
    def test_opener_is_an_opener_director_with_no_redirect_handler(self) -> None:
        self.assertIsInstance(capture.OPENER, urllib.request.OpenerDirector)
        opener = cast(Any, capture.OPENER)
        handlers = [h for h in opener.handlers if isinstance(h, capture.NoRedirect)]
        self.assertEqual(len(handlers), 1)

    def test_representative_normal_url_builds_a_request_without_network(self) -> None:
        request = urllib.request.Request(
            "https://horizon.stellar.org/", headers={"User-Agent": capture.USER_AGENT}
        )
        self.assertEqual(request.full_url, "https://horizon.stellar.org/")
        self.assertIsInstance(capture.OPENER, urllib.request.OpenerDirector)

    def test_boundary_redirect_through_the_opener_handler_is_refused(self) -> None:
        opener = cast(Any, capture.OPENER)
        handler = next(h for h in opener.handlers if isinstance(h, capture.NoRedirect))
        request = urllib.request.Request("https://horizon.stellar.org/accounts/G")
        with self.assertRaises(capture.Refused) as raised:
            handler.redirect_request(
                request,
                None,  # type: ignore[arg-type]
                302,
                "Found",
                {},  # type: ignore[arg-type]
                "https://evil.invalid/copy",
            )
        self.assertIn("the corpus does not follow redirects", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
