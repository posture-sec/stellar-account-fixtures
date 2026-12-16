#!/usr/bin/env python3
"""Pin count_tests boundary behaviour (issue #242)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import scripts.sync_readme as sync_readme


class CountTestsTest(unittest.TestCase):
    def test_real_count_equals_both_discovered_suites(self) -> None:
        import test_validate

        suite1 = unittest.defaultTestLoader.loadTestsFromModule(test_validate)
        loader = unittest.TestLoader()
        suite2 = loader.discover(str(sync_readme.REPO_ROOT / "tests"), pattern="test_*.py")
        self.assertFalse(loader.errors)
        self.assertEqual(
            sync_readme.count_tests(), suite1.countTestCases() + suite2.countTestCases()
        )

    def test_empty_scratch_root_counts_zero_and_is_not_negative(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "test_validate.py").write_text("import unittest\n", encoding="utf-8")
            (root / "tests").mkdir()
            saved = sys.modules.pop("test_validate", None)
            try:
                with mock.patch.object(sync_readme, "REPO_ROOT", root):
                    self.assertEqual(sync_readme.count_tests(), 0)
            finally:
                if saved is not None:
                    sys.modules["test_validate"] = saved

    def test_discovery_error_raises_runtime_error_instead_of_returning_stale_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "test_validate.py").write_text("import unittest\n", encoding="utf-8")
            tests = root / "tests"
            tests.mkdir()
            (tests / "test_broken.py").write_text(
                'raise ImportError("broken discovered test")\n', encoding="utf-8"
            )
            saved = sys.modules.pop("test_validate", None)
            try:
                with (
                    mock.patch.object(sync_readme, "REPO_ROOT", root),
                    self.assertRaisesRegex(RuntimeError, "test discovery failed"),
                ):
                    sync_readme.count_tests()
            finally:
                if saved is not None:
                    sys.modules["test_validate"] = saved


if __name__ == "__main__":
    unittest.main()
