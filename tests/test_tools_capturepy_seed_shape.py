#!/usr/bin/env python3
"""Pin SEED_SHAPE boundary behaviour in tools/capture.py (issue #254)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402

SEED = ("S" + "A" * 55).encode()


class SeedShapeTest(unittest.TestCase):
    def test_matches_seed_shaped_bytes(self) -> None:
        self.assertIsNotNone(capture.SEED_SHAPE.search(SEED))
        self.assertIsNotNone(capture.SEED_SHAPE.search(b"prefix " + SEED + b" suffix"))

    def test_rejects_near_misses(self) -> None:
        for sample in (
            b"S" + b"A" * 54,
            b"G" + b"A" * 55,
            b"s" + b"A" * 55,
            b"S" + b"a" * 55,
            b"S" + b"1" * 55,
        ):
            with self.subTest(sample=sample):
                self.assertIsNone(capture.SEED_SHAPE.search(sample))

    def test_longer_run_is_not_a_bounded_seed(self) -> None:
        self.assertIsNone(capture.SEED_SHAPE.search(b"S" + b"A" * 56))

    def test_search_finds_a_seed_inside_a_json_body(self) -> None:
        body = b'{"data": {"key": "' + SEED + b'"}}'
        self.assertIsNotNone(capture.SEED_SHAPE.search(body))


if __name__ == "__main__":
    unittest.main()
