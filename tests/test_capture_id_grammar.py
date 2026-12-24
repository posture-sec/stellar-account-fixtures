#!/usr/bin/env python3
"""The fixture-id grammar has one definition, in validate.py, shared by the tool (issue #193).

`tools/capture.py` used to compile its own copy of `^[a-z0-9]+(-[a-z0-9]+)*$`, so an edit
to `validate.py` could leave a capture writing an id the validator refuses, with the
failure appearing only after the network request. The constant is now imported, and this
suite pins that both modules expose the same object, the same pattern and flags, the same
accept/refuse behaviour, and the unchanged refusal text for an invalid id.
"""

from __future__ import annotations

import ast
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import validate  # noqa: E402
from tools import capture  # noqa: E402

CAPTURE = REPO_ROOT / "tools" / "capture.py"

VALID_IDS = ("a", "plain", "testnet-multisig", "a1-b2-c3", "x-0")
INVALID_IDS = (
    "",
    "-leading",
    "trailing-",
    "double--hyphen",
    "Upper",
    "under_score",
    "with space",
    "dot.id",
    "slash/id",
    "good\nbad",
)


def real_account_id() -> str:
    sidecar = REPO_ROOT / "fixtures" / "default-plain" / "fixture.toml"
    with open(sidecar, "rb") as f:
        return str(tomllib.load(f)["account_id"])


class CaptureIdGrammar(unittest.TestCase):
    def test_capture_imports_the_validators_pattern_object(self) -> None:
        self.assertIs(capture.ID_SHAPE, validate.ID_SHAPE)
        self.assertEqual(capture.ID_SHAPE.pattern, validate.ID_SHAPE.pattern)
        self.assertEqual(capture.ID_SHAPE.flags, validate.ID_SHAPE.flags)

    def test_capture_does_not_compile_its_own_id_pattern(self) -> None:
        """re.compile caches by pattern, so object identity alone can pass by luck."""
        tree = ast.parse(CAPTURE.read_text(encoding="utf-8"))
        assigned = [
            node.lineno
            for node in tree.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "ID_SHAPE" for target in node.targets
            )
        ]
        self.assertEqual(assigned, [], "tools/capture.py defines ID_SHAPE instead of importing it")
        imported = [
            alias.name if alias.asname is None else alias.asname
            for node in tree.body
            if isinstance(node, ast.ImportFrom) and node.module == "validate"
            for alias in node.names
        ]
        self.assertIn("ID_SHAPE", imported)

    def test_valid_and_invalid_ids_match_identically_in_both_modules(self) -> None:
        for value in VALID_IDS:
            with self.subTest(value=value):
                self.assertIsNotNone(capture.ID_SHAPE.match(value))
                self.assertIsNotNone(validate.ID_SHAPE.match(value))
        for value in INVALID_IDS:
            with self.subTest(value=value):
                self.assertIsNone(capture.ID_SHAPE.match(value))
                self.assertIsNone(validate.ID_SHAPE.match(value))

    def test_the_refusal_message_for_an_invalid_id_is_unchanged(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            self.assertRaisesRegex(capture.Refused, "^fixture id 'under_score' is not kebab-case$"),
        ):
            capture.capture(
                "under_score",
                real_account_id(),
                "grammar test",
                "public",
                Path(tmp),
                False,
            )


if __name__ == "__main__":
    unittest.main()
