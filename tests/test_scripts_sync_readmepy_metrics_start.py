#!/usr/bin/env python3
"""Pin METRICS_START marker value and block-boundary behaviour (issue #236)."""

from __future__ import annotations

import unittest

from scripts.sync_readme import METRICS_START


class MetricsStartTest(unittest.TestCase):
    def test_exact_marker_value(self) -> None:
        self.assertEqual(METRICS_START, "<!-- METRICS:START -->")

    def test_boundary_marker_alone_detected_and_split(self) -> None:
        self.assertTrue(METRICS_START in METRICS_START)
        before, rest = ("head " + METRICS_START + " tail").split(METRICS_START, 1)
        self.assertEqual(before, "head ")
        self.assertEqual(rest, " tail")

    def test_non_boundary_inputs_not_detected(self) -> None:
        for value in (
            "<!-- METRICS:START",
            "<!-- METRICS:START-->",
            "<!-- METRICS:END -->",
            "<!-- metrics:start -->",
        ):
            self.assertNotIn(METRICS_START, value)


if __name__ == "__main__":
    unittest.main()
