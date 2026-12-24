#!/usr/bin/env python3
"""`sync_readme.py --check` against a stale README in a temporary directory (issue #134)."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import sync_readme


class SyncReadmeCheckModeTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.readme = self.root / "README.md"
        self.readme.write_text(
            "\n".join(
                [
                    sync_readme.METRICS_START,
                    sync_readme.METRICS_END,
                    sync_readme.SHAPE_GAPS_START,
                    sync_readme.SHAPE_GAPS_END,
                    "",
                ]
            ),
            encoding="utf-8",
        )
        patcher = mock.patch.multiple(
            sync_readme,
            README_PATH=self.readme,
            DATA_DIR=self.root / "data",
            count_tests=mock.Mock(return_value=7),
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.assertTrue(sync_readme.sync())

    def snapshot(self) -> dict[Path, bytes]:
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def run_check(self) -> tuple[int, str]:
        stderr = io.StringIO()
        argv = mock.patch("sys.argv", ["sync_readme.py", "--check"])
        with argv, contextlib.redirect_stderr(stderr):
            code = sync_readme.main()
        return code, stderr.getvalue()

    def test_synchronized_readme_passes(self) -> None:
        self.assertEqual(self.run_check(), (0, ""))

    def test_stale_metrics_fail_without_writing(self) -> None:
        current = self.readme.read_text(encoding="utf-8")
        self.assertIn("**7 passing**", current)
        self.readme.write_text(current.replace("**7 passing**", "**6 passing**"), encoding="utf-8")
        before = self.snapshot()
        code, message = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("are stale", message)
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
