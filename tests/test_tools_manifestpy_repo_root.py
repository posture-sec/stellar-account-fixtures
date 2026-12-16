#!/usr/bin/env python3
"""Pin REPO_ROOT boundary behaviour for tools/manifest.py (issue #267)."""

from __future__ import annotations

import unittest
from pathlib import Path

from tools import manifest

REPO_ROOT = Path(__file__).resolve().parents[1]


class ManifestRepoRootTest(unittest.TestCase):
    def test_repo_root_matches_checkout_parent_of_tools(self) -> None:
        self.assertEqual(manifest.REPO_ROOT, REPO_ROOT)
        self.assertEqual(manifest.REPO_ROOT, Path(manifest.__file__).resolve().parents[1])
        self.assertTrue(manifest.REPO_ROOT.is_dir())

    def test_repo_root_resolves_shipped_paths(self) -> None:
        self.assertTrue((manifest.REPO_ROOT / "tools" / "manifest.py").is_file())
        self.assertTrue((manifest.REPO_ROOT / "fixtures").is_dir())
        self.assertEqual(manifest.REPO_ROOT.name, "stellar-account-fixtures")

    def test_repo_root_is_absolute_and_not_its_parent(self) -> None:
        self.assertTrue(manifest.REPO_ROOT.is_absolute())
        self.assertNotEqual(manifest.REPO_ROOT, manifest.REPO_ROOT.parent)
        self.assertEqual(str(manifest.REPO_ROOT), str(Path.cwd().resolve()))


if __name__ == "__main__":
    unittest.main()
