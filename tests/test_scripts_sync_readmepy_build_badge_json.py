#!/usr/bin/env python3
"""Pin build_badge_json boundary behaviour (issue #245)."""

from __future__ import annotations

import unittest

from scripts.sync_readme import build_badge_json


class BuildBadgeJsonTest(unittest.TestCase):
    def test_empty_boundary_values_keep_exact_schema_keys(self) -> None:
        badge = build_badge_json("", "", "")
        self.assertEqual(badge, {"schemaVersion": 1, "label": "", "message": "", "color": ""})
        self.assertEqual(list(badge), ["schemaVersion", "label", "message", "color"])

    def test_representative_values_are_preserved_verbatim(self) -> None:
        badge = build_badge_json("tests", "373 passed", "38bdf8")
        self.assertEqual(
            badge,
            {"schemaVersion": 1, "label": "tests", "message": "373 passed", "color": "38bdf8"},
        )

    def test_each_call_returns_an_independent_dict(self) -> None:
        first = build_badge_json("fixtures", "15 verified", "06b6d4")
        second = build_badge_json("fixtures", "15 verified", "06b6d4")
        first["message"] = "changed"
        self.assertEqual(second["message"], "15 verified")


if __name__ == "__main__":
    unittest.main()
