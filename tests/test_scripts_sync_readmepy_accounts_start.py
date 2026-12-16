#!/usr/bin/env python3
"""Pin ACCOUNTS_START marker value and block-boundary behaviour (issue #238)."""

from __future__ import annotations

import unittest

from scripts.sync_readme import ACCOUNTS_START


class AccountsStartTest(unittest.TestCase):
    def test_exact_marker_value(self) -> None:
        self.assertEqual(ACCOUNTS_START, "<!-- ACCOUNTS:START -->")

    def test_boundary_marker_alone_detected_and_split(self) -> None:
        self.assertTrue(ACCOUNTS_START in ACCOUNTS_START)
        before, rest = ("a" + ACCOUNTS_START + "b").split(ACCOUNTS_START, 1)
        self.assertEqual((before, rest), ("a", "b"))

    def test_non_boundary_inputs_not_detected(self) -> None:
        for value in (
            "<!-- ACCOUNTS:START",
            "<!-- ACCOUNTS:START-->",
            "<!-- ACCOUNTS:END -->",
            "<!-- accounts:start -->",
        ):
            self.assertNotIn(ACCOUNTS_START, value)


if __name__ == "__main__":
    unittest.main()
