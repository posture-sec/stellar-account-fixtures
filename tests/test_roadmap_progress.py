#!/usr/bin/env python3
"""Exact table output of `roadmap_progress.render()` (issue #135)."""

from __future__ import annotations

import unittest

from scripts.roadmap_progress import END, START, Count, render, replace_block


class RenderTest(unittest.TestCase):
    def test_table_across_phase_states(self) -> None:
        rows = [
            Count("0", "Done", 6, 6),
            Count("1", "Empty", 0, 0),
            Count("2", "Thirds", 2, 3),
            Count("9 (backlog)", "Later", 0, 4),
            Count("Gates", "G1 to G5", 3, 5),
        ]
        expected = "\n".join(
            [
                "| Phase | Name | Done | Total | Progress |",
                "|---|---|---|---|---|",
                "| 0 | Done | 6 | 6 | 100% |",
                "| 1 | Empty | 0 | 0 | 0% |",
                "| 2 | Thirds | 2 | 3 | 67% |",
                "| 9 (backlog) | Later | 0 | 4 | 0% |",
                "| **All phases** | **Readiness total** | **8** | **9** | **89%** |",
                "| Gates | G1 to G5 | 3 | 5 | 60% |",
            ]
        )
        body = render(rows, Count("sum", "sum", 8, 9))
        self.assertEqual(body, expected)
        self.assertEqual(
            replace_block(f"a\n{START}\nold\n{END}\nb\n", body),
            f"a\n{START}\n{expected}\n{END}\nb\n",
        )

    def test_zero_readiness_total_does_not_divide_by_zero(self) -> None:
        body = render([], Count("sum", "sum", 0, 0))
        self.assertTrue(
            body.endswith("| **All phases** | **Readiness total** | **0** | **0** | **0%** |")
        )


if __name__ == "__main__":
    unittest.main()
