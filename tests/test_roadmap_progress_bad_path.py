#!/usr/bin/env python3
"""A bad path argument is one sentence and exit 2, not a traceback (task 2.52).

`scripts/roadmap_progress.py --check` is a required check, and the rest of this
repository refuses bad input with a single line: `validate.py` exits 2 with
`validate: no readable corpus at ...` for a root it cannot read. A directory or a path
that does not exist used to reach `Path.read_text` and print an `IsADirectoryError` or
`FileNotFoundError` traceback instead, which is a stack trace where a sentence belongs.

Nothing here writes. Every case hands the script its own temporary path, so the roadmap
under version control is never the file being refused, and the one case that does read
this checkout runs `--check`, which cannot write.

Run: python3 -m unittest discover -s tests -t tests
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PROGRESS = REPO / "scripts" / "roadmap_progress.py"


def run_progress(*args: str) -> subprocess.CompletedProcess[str]:
    """Run the script as the gate runs it: as a subprocess, from the repository root."""
    return subprocess.run(
        [sys.executable, str(PROGRESS), *args],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )


class BadPath(unittest.TestCase):
    def assert_refused(self, done: subprocess.CompletedProcess[str], given: str, word: str) -> None:
        """Exit 2, nothing on stdout, and exactly one stderr line naming the path."""
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertEqual(done.stdout, "")
        lines = done.stderr.splitlines()
        self.assertEqual(len(lines), 1, lines)
        self.assertIn(given, lines[0])
        self.assertIn(word, lines[0])
        self.assertNotIn("Traceback", done.stderr)

    def test_a_directory_is_refused_in_one_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assert_refused(run_progress("--check", tmp), tmp, "directory")

    def test_a_missing_path_is_refused_in_one_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "there-is-no-roadmap.md")
            self.assert_refused(run_progress("--check", missing), missing, "no roadmap file")

    def test_the_refusal_does_not_depend_on_check_mode(self) -> None:
        # Without `--check` the script writes, so a directory has to be refused before it
        # gets that far. The missing path is the case that proves the write mode is guarded.
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "there-is-no-roadmap.md")
            self.assert_refused(run_progress(missing), missing, "no roadmap file")

    def test_a_directory_with_a_roadmap_inside_is_still_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "ROADMAP.md").write_text("# ROADMAP: scratch\n", encoding="utf-8")
            self.assert_refused(run_progress("--check", tmp), tmp, "directory")

    def test_the_default_path_still_passes(self) -> None:
        # The rule this change must not break: no argument means this repository's roadmap.
        done = run_progress("--check")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stderr, "")


if __name__ == "__main__":
    unittest.main()
