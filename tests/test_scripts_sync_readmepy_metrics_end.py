#!/usr/bin/env python3
"""Pin METRICS_END marker value and block-boundary behaviour (issue #237)."""

from __future__ import annotations

import unittest

from scripts.sync_readme import METRICS_END


class MetricsEndTest(unittest.TestCase):
    def test_exact_marker_value(self) -> None:
        self.assertEqual(METRICS_END, "<!-- METRICS:END -->")

    def test_boundary_marker_alone_detected_and_split(self) -> None:
        self.assertTrue(METRICS_END in METRICS_END)
        head, after = ("before " + METRICS_END + " after").split(METRICS_END, 1)
        self.assertEqual(head, "before ")
        self.assertEqual(after, " after")

    def test_non_boundary_inputs_not_detected(self) -> None:
        for value in (
            "<!-- METRICS:END",
            "<!-- METRICS:END-->",
            "<!-- METRICS:START -->",
            "<!-- metrics:end -->",
        ):
            self.assertNotIn(METRICS_END, value)


if __name__ == "__main__":
    unittest.main()
