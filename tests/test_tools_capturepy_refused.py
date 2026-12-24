#!/usr/bin/env python3
"""Pin Refused boundary behaviour in tools/capture.py (issue #257)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402


class RefusedTest(unittest.TestCase):
    def test_is_an_exception_subclass(self) -> None:
        self.assertTrue(issubclass(capture.Refused, Exception))
        self.assertFalse(issubclass(capture.Refused, RuntimeError))

    def test_carries_the_refusal_message(self) -> None:
        reason = "fixture id 'Bad' is not kebab-case"
        exc = capture.Refused(reason)
        self.assertEqual(str(exc), reason)
        with self.assertRaises(capture.Refused) as raised:
            raise exc
        self.assertIs(raised.exception, exc)
        self.assertEqual(raised.exception.args, (reason,))


if __name__ == "__main__":
    unittest.main()
