#!/usr/bin/env python3
"""Pin ID_SHAPE boundary behaviour in tools/capture.py (issue #256)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402


class IdShapeTest(unittest.TestCase):
    def test_kebab_case_ids_are_accepted(self) -> None:
        for value in ("a", "plain", "testnet-multisig", "a1-b2-c3", "x-0"):
            with self.subTest(value=value):
                self.assertIsNotNone(capture.ID_SHAPE.match(value))

    def test_boundary_invalid_ids_are_refused(self) -> None:
        for value in (
            "",
            "-leading",
            "trailing-",
            "double--hyphen",
            "Upper",
            "under_score",
            "with space",
            "dot.id",
            "slash/id",
        ):
            with self.subTest(value=value):
                self.assertIsNone(capture.ID_SHAPE.match(value))

    def test_pattern_is_anchored_to_the_whole_string(self) -> None:
        self.assertIsNone(capture.ID_SHAPE.match("good\nbad"))
        self.assertIsNotNone(capture.ID_SHAPE.match("good-bad"))


if __name__ == "__main__":
    unittest.main()
