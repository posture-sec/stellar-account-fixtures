#!/usr/bin/env python3
"""Pin generate_metrics_table boundary behaviour (issue #243)."""

from __future__ import annotations

import unittest

from scripts.sync_readme import METRICS_END, METRICS_START, generate_metrics_table


class GenerateMetricsTableTest(unittest.TestCase):
    def test_zero_boundary_inputs_render_exact_rows(self) -> None:
        table = generate_metrics_table(0, 0, 0, 0)
        self.assertTrue(table.startswith(METRICS_START + "\n"))
        self.assertTrue(table.endswith(METRICS_END))
        self.assertIn(
            "| Verified Captures | **0 accounts** (0 Mainnet, 0 Test) | `fixtures/` |", table
        )
        self.assertIn("| Test Suite | **0 passing** | `python -m unittest` |", table)

    def test_representative_inputs_and_custom_split_are_interpolated(self) -> None:
        table = generate_metrics_table(11, 250, 9, 2)
        self.assertIn(
            "| Verified Captures | **11 accounts** (9 Mainnet, 2 Test) | `fixtures/` |", table
        )
        self.assertIn("| Test Suite | **250 passing** | `python -m unittest` |", table)
        self.assertEqual(table.count(METRICS_START), 1)
        self.assertEqual(table.count(METRICS_END), 1)

    def test_default_split_parameters_are_eight_mainnet_one_test(self) -> None:
        table = generate_metrics_table(9, 95)
        self.assertIn(
            "| Verified Captures | **9 accounts** (8 Mainnet, 1 Test) | `fixtures/` |", table
        )


if __name__ == "__main__":
    unittest.main()
