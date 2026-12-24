#!/usr/bin/env python3
"""Pin toml_escape boundary behaviour in tools/capture.py (issue #263)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402


class TomlEscapeTest(unittest.TestCase):
    def test_plain_and_empty_strings_are_unchanged(self) -> None:
        self.assertEqual(capture.toml_escape(""), "")
        self.assertEqual(capture.toml_escape("plain kebab id"), "plain kebab id")

    def test_backslashes_and_quotes_are_escaped(self) -> None:
        self.assertEqual(capture.toml_escape('say "hi"'), 'say \\"hi\\"')
        self.assertEqual(capture.toml_escape("a\\b"), "a\\\\b")

    def test_backslash_is_escaped_before_quotes(self) -> None:
        self.assertEqual(capture.toml_escape('\\"'), '\\\\\\"')
        self.assertEqual(capture.toml_escape("\\"), "\\\\")

    def test_other_whitespace_and_unicode_are_untouched(self) -> None:
        value = "line\twith unicode \u00e9"
        self.assertEqual(capture.toml_escape(value), value)


if __name__ == "__main__":
    unittest.main()
