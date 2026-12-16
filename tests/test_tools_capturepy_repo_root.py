#!/usr/bin/env python3
"""Pin REPO_ROOT boundary behaviour (issue #248)."""

from __future__ import annotations

import sys
import tomllib
import unittest
from pathlib import Path

from tools import capture

REPO_ROOT = Path(__file__).resolve().parents[1]


class RepoRootTest(unittest.TestCase):
    def test_repo_root_is_the_parent_of_tools_and_matches_checkout(self) -> None:
        self.assertEqual(capture.REPO_ROOT, REPO_ROOT)
        self.assertEqual(capture.REPO_ROOT, Path(capture.__file__).resolve().parent.parent)
        self.assertTrue(capture.REPO_ROOT.is_dir())

    def test_repo_root_resolves_shipped_paths_and_is_on_sys_path(self) -> None:
        self.assertTrue((capture.REPO_ROOT / "tools" / "capture.py").is_file())
        self.assertTrue((capture.REPO_ROOT / "validate.py").is_file())
        sidecar = capture.REPO_ROOT / "fixtures" / "default-plain" / "fixture.toml"
        with open(sidecar, "rb") as f:
            self.assertTrue(tomllib.load(f)["id"])
        self.assertIn(str(capture.REPO_ROOT), sys.path)

    def test_repo_root_is_not_its_parent_or_cwd_relative_wrongly(self) -> None:
        self.assertNotEqual(capture.REPO_ROOT, capture.REPO_ROOT.parent)
        self.assertEqual(capture.REPO_ROOT.name, "stellar-account-fixtures")
        self.assertEqual(str(capture.REPO_ROOT), str(Path.cwd().resolve()))


if __name__ == "__main__":
    unittest.main()
