#!/usr/bin/env python3
"""Every page under `site/` is reachable from the navigation (issue #136)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.check_site_nav import SITE_DIR, problems


class SiteNavTest(unittest.TestCase):
    def site(self, pages: dict[str, str]) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for name, body in pages.items():
            (root / name).write_text(body, encoding="utf-8")
        return root

    def test_committed_site_passes(self) -> None:
        self.assertEqual(problems(SITE_DIR), [])

    def test_orphan_page_is_named_even_with_a_link_outside_nav(self) -> None:
        site = self.site(
            {
                "index.html": '<nav><a href="index.html">x</a></nav><a href="lost.html">x</a>',
                "lost.html": "",
                "404.html": "",
            }
        )
        self.assertEqual(
            problems(site), ["lost.html: not reachable from the navigation of index.html"]
        )

    def test_broken_nav_link_is_named(self) -> None:
        site = self.site({"index.html": '<nav><a href="gone.html#top">x</a></nav>'})
        self.assertEqual(problems(site), ["index.html: nav link to missing file gone.html"])


if __name__ == "__main__":
    unittest.main()
