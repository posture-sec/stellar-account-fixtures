#!/usr/bin/env python3
"""Pin that a test suite which fails to load stops README sync (issue #186)."""

from __future__ import annotations

import shutil
import subprocess
import sys
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import scripts.sync_readme as sync_readme
from scripts.sync_readme import TestCountError, count_tests

REPO_ROOT = Path(__file__).resolve().parents[1]
SYNC_README = REPO_ROOT / "scripts" / "sync_readme.py"


class ReadmeTestCountFailureTest(unittest.TestCase):
    def run_sync_with_broken_import(
        self, *, broken: str
    ) -> tuple[subprocess.CompletedProcess[str], str, str]:
        with tempfile.TemporaryDirectory(prefix="readme-test-count-failure-") as tmp_dir:
            root = Path(tmp_dir)
            scripts = root / "scripts"
            tests = root / "tests"
            scripts.mkdir()
            tests.mkdir()
            shutil.copyfile(SYNC_README, scripts / "sync_readme.py")

            if broken == "test_validate":
                (root / "test_validate.py").write_text(
                    'raise ImportError("broken test_validate dependency")\n', encoding="utf-8"
                )
            else:
                (root / "test_validate.py").write_text("import unittest\n", encoding="utf-8")
                (tests / "test_broken_import.py").write_text(
                    'raise ImportError("broken discovered test dependency")\n', encoding="utf-8"
                )

            readme = root / "README.md"
            readme.write_text("README must remain unchanged\n", encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(scripts / "sync_readme.py"), "--check"],
                capture_output=True,
                text=True,
                cwd=root,
                check=False,
            )
            return result, readme.read_text(encoding="utf-8"), "README must remain unchanged\n"

    def test_broken_root_suite_fails_without_traceback(self) -> None:
        result, readme_after, expected = self.run_sync_with_broken_import(broken="test_validate")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("test_validate failed to load", result.stderr)
        self.assertIn("broken test_validate dependency", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(len(result.stderr.strip().splitlines()), 1)
        self.assertEqual(readme_after, expected)

    def test_broken_discovered_suite_fails_without_traceback(self) -> None:
        result, readme_after, expected = self.run_sync_with_broken_import(broken="discovered")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("test discovery failed", result.stderr)
        self.assertIn("broken discovered test dependency", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(len(result.stderr.strip().splitlines()), 1)
        self.assertEqual(readme_after, expected)

    def test_count_tests_raises_on_broken_discovery(self) -> None:
        with tempfile.TemporaryDirectory(prefix="readme-test-count-failure-") as tmp_dir:
            root = Path(tmp_dir)
            tests = root / "tests"
            tests.mkdir()
            (root / "test_validate.py").write_text("import unittest\n", encoding="utf-8")
            (tests / "test_broken_import.py").write_text(
                'raise ImportError("broken discovered test dependency")\n', encoding="utf-8"
            )
            saved = sys.modules.pop("test_validate", None)
            saved_path = list(sys.path)
            try:
                with (
                    mock.patch.object(sync_readme, "REPO_ROOT", root),
                    self.assertRaises(TestCountError),
                ):
                    count_tests()
            finally:
                sys.modules.pop("test_validate", None)
                if saved is not None:
                    sys.modules["test_validate"] = saved
                sys.path[:] = saved_path

    def test_zero_em_dashes(self) -> None:
        content = Path(__file__).read_text(encoding="utf-8")
        self.assertNotIn("\u2014", content)


if __name__ == "__main__":
    unittest.main()
