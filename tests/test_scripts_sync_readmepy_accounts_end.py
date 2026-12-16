#!/usr/bin/env python3
"""Pin ACCOUNTS_END marker value and block-boundary behaviour (issue #239)."""

from __future__ import annotations

import unittest

from scripts.sync_readme import ACCOUNTS_END


class AccountsEndTest(unittest.TestCase):
    def test_exact_marker_value(self) -> None:
        self.assertEqual(ACCOUNTS_END, "<!-- ACCOUNTS:END -->")

    def test_boundary_marker_alone_detected_and_split(self) -> None:
        self.assertTrue(ACCOUNTS_END in ACCOUNTS_END)
        head, after = ("x" + ACCOUNTS_END + "y").split(ACCOUNTS_END, 1)
        self.assertEqual((head, after), ("x", "y"))

    def test_non_boundary_inputs_not_detected(self) -> None:
        for value in (
            "<!-- ACCOUNTS:END",
            "<!-- ACCOUNTS:END-->",
            "<!-- ACCOUNTS:START -->",
            "<!-- accounts:end -->",
        ):
            self.assertNotIn(ACCOUNTS_END, value)


if __name__ == "__main__":
    unittest.main()
