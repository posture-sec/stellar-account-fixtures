#!/usr/bin/env python3
"""Pin ACCOUNT_SHAPE boundary behaviour in tools/capture.py (issue #255)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402

VALID = "G" + "A" * 55


class AccountShapeTest(unittest.TestCase):
    def test_valid_g_address_matches(self) -> None:
        self.assertIsNotNone(capture.ACCOUNT_SHAPE.match(VALID))
        self.assertIsNotNone(capture.ACCOUNT_SHAPE.match("G" + "Z" * 55))

    def test_non_g_prefixes_and_bad_lengths_are_rejected(self) -> None:
        for value in (
            "M" + "A" * 55,
            "C" + "A" * 55,
            "S" + "A" * 55,
            "G" + "A" * 54,
            "G" + "A" * 56,
            "",
        ):
            with self.subTest(value=value):
                self.assertIsNone(capture.ACCOUNT_SHAPE.match(value))

    def test_illegal_characters_and_lowercase_are_rejected(self) -> None:
        for ch in ("0", "1", "8", "9", "a", "-", " "):
            with self.subTest(ch=ch):
                self.assertIsNone(capture.ACCOUNT_SHAPE.match("G" + ch + "A" * 54))


if __name__ == "__main__":
    unittest.main()
