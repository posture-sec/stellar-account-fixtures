#!/usr/bin/env python3
"""Pin sidecar boundary behaviour in tools/capture.py (issue #264)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import capture  # noqa: E402

ACCOUNT_ID = "GAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAWHF"


def make_sidecar(**overrides: object) -> str:
    fields: dict[str, object] = {
        "fixture_id": "plain-one",
        "account_id": ACCOUNT_ID,
        "network": "public",
        "scenario": "a plain account used in a sidecar test",
        "source": f"https://horizon.stellar.org/accounts/{ACCOUNT_ID}",
        "digest": "0" * 64,
        "ledger": 7,
        "captured": "2026-12-16T00:00:00Z",
        "core": "30.0.0",
        "shape": ["has_data", "single_signer"],
    }
    fields.update(overrides)
    return capture.sidecar(**fields)  # type: ignore[arg-type]


class SidecarTest(unittest.TestCase):
    def test_valid_sidecar_lists_sorted_shapes_and_fields(self) -> None:
        text = make_sidecar()
        self.assertTrue(text.startswith("# Written by tools/capture.py"))
        self.assertIn('id = "plain-one"\n', text)
        self.assertIn('kind = "captured"\n', text)
        self.assertIn('shape = ["has_data", "single_signer"]\n', text)
        self.assertIn(f'source_url = "https://horizon.stellar.org/accounts/{ACCOUNT_ID}"\n', text)
        self.assertIn('horizon_version = "30.0.0"\n', text)
        self.assertIn("ledger = 7\n", text)

    def test_empty_shape_renders_an_empty_list(self) -> None:
        self.assertIn("shape = []\n", make_sidecar(shape=[]))

    def test_quotes_and_backslashes_in_values_are_escaped(self) -> None:
        text = make_sidecar(scenario='a "quoted" scenario \\ test')
        self.assertIn('scenario = "a \\"quoted\\" scenario \\\\ test"\n', text)

    def test_invalid_scenario_is_refused(self) -> None:
        with self.assertRaises(capture.Refused):
            make_sidecar(scenario="x" * 201)


if __name__ == "__main__":
    unittest.main()
