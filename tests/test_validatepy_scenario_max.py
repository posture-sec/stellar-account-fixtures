"""Pin the inclusive scenario limit independently of fixture validation."""

import unittest

from validate import SCENARIO_MAX, scenario_error


class ScenarioMaxTests(unittest.TestCase):
    def test_limit_counts_characters_including_multibyte_text(self):
        self.assertEqual(SCENARIO_MAX, 200)
        self.assertIsNone(scenario_error("é" * SCENARIO_MAX))

    def test_first_character_beyond_limit_is_rejected(self):
        self.assertEqual(
            scenario_error("a" * (SCENARIO_MAX + 1)),
            "scenario must be at most 200 characters",
        )

    def test_typical_scenario_is_accepted(self):
        self.assertIsNone(scenario_error("The issuer requires authorization for trustlines."))
