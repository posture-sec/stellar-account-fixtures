#!/usr/bin/env python3
"""``scripts/sync_readme.py --check`` leaves the tree alone (issue #200).

``sync`` used to create ``site/data/`` before it looked at ``check``, so a failing check
in a clean checkout changed the tree it was checking. These tests point the script at a
temporary directory (``DATA_DIR`` and ``README_PATH``), so nothing in the real checkout is
touched, and pin both halves: a check creates no directory and writes no file, and still
fails on a missing or stale file; a normal run creates the directory and the files.
"""

from __future__ import annotations

import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from scripts import sync_readme  # noqa: E402

BADGES = ("badge-fixtures.json", "badge-status.json", "badge-tests.json")


class CheckIsReadOnly(unittest.TestCase):
    def setUp(self) -> None:
        stage = tempfile.TemporaryDirectory(prefix="sync-readme-check-")
        self.addCleanup(stage.cleanup)
        self.tmp = Path(stage.name)
        self.data_dir = self.tmp / "site" / "data"
        self.readme = self.tmp / "README.md"
        shutil.copyfile(REPO_ROOT / "README.md", self.readme)
        for patcher in (
            mock.patch.object(sync_readme, "DATA_DIR", self.data_dir),
            mock.patch.object(sync_readme, "README_PATH", self.readme),
            mock.patch.object(sync_readme, "count_tests", return_value=7),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def snapshot(self) -> dict[str, bytes | None]:
        """Every path under the temporary tree, with file bytes and None for a directory."""
        return {
            str(p.relative_to(self.tmp)): (p.read_bytes() if p.is_file() else None)
            for p in sorted(self.tmp.rglob("*"))
        }

    def check(self) -> bool:
        with contextlib.redirect_stderr(io.StringIO()):
            return sync_readme.sync(check=True)

    def test_a_check_without_the_directory_creates_nothing_and_fails(self) -> None:
        before = self.snapshot()

        self.assertFalse(self.check())

        self.assertFalse(self.data_dir.exists())
        self.assertFalse(self.data_dir.parent.exists())
        self.assertEqual(self.snapshot(), before)

    def test_a_normal_run_still_creates_the_directory_and_the_files(self) -> None:
        self.assertFalse(self.data_dir.exists())

        self.assertTrue(sync_readme.sync())

        self.assertEqual(sorted(p.name for p in self.data_dir.iterdir()), list(BADGES))

    def test_a_check_after_a_normal_run_passes_and_changes_nothing(self) -> None:
        sync_readme.sync()
        before = self.snapshot()

        self.assertTrue(self.check())

        self.assertEqual(self.snapshot(), before)

    def test_a_check_still_fails_on_a_stale_file_and_does_not_repair_it(self) -> None:
        sync_readme.sync()
        stale = self.data_dir / "badge-tests.json"
        stale.write_text('{"stale": true}\n', encoding="utf-8")
        before = self.snapshot()

        self.assertFalse(self.check())

        self.assertEqual(self.snapshot(), before)

    def test_a_check_still_fails_on_a_stale_readme_and_does_not_repair_it(self) -> None:
        sync_readme.sync()
        text = self.readme.read_text(encoding="utf-8")
        # An edit inside a generated block, which is what the script owns.
        self.assertIn("| Test Suite | **7 passing**", text)
        self.readme.write_text(
            text.replace("| Test Suite | **7 passing**", "| Test Suite | **8 passing**"),
            encoding="utf-8",
        )
        before = self.snapshot()

        self.assertFalse(self.check())

        self.assertEqual(self.snapshot(), before)

    def test_the_command_line_check_exits_one_and_leaves_the_directory_absent(self) -> None:
        with (
            mock.patch.object(sys, "argv", ["sync_readme.py", "--check"]),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(sync_readme.main(), 1)
        self.assertFalse(self.data_dir.exists())

        with mock.patch.object(sys, "argv", ["sync_readme.py"]):
            self.assertEqual(sync_readme.main(), 0)
        self.assertTrue(self.data_dir.is_dir())


if __name__ == "__main__":
    unittest.main()
