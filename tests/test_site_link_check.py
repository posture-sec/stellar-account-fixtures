#!/usr/bin/env python3
"""Check every internal link and fragment anchor in the static site (issue #111).

`.github/workflows/pages.yml` publishes `site/` verbatim, so a renamed page, a
moved asset or an `id` that changed on a card becomes a dead link the moment
it deploys. This suite parses every `site/*.html` page with the standard
library `html.parser`, resolves each local `href` and `src` against the files
under `site/`, and confirms that each `#fragment` names an element in the page
it points at. External URLs are recognised and skipped; nothing is fetched.

A broken reference is reported as `site/<page>:<line>: <attr>="<value>": <why>`.

Run: python3 -m unittest tests/test_site_link_check.py
"""

from __future__ import annotations

import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
SITE_DIR = REPO_ROOT / "site"

# Attributes that point at another resource. `href` covers <a> and <link>,
# `src` covers <script> and <img>.
LINK_ATTRS = ("href", "src")

# A scheme or a protocol-relative prefix means the target is not a file in site/.
EXTERNAL_SCHEMES = ("http", "https", "mailto", "tel", "data", "javascript")


class _PageParser(HTMLParser):
    """Collect the anchor targets a page defines and the references it makes."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: set[str] = set()
        self.references: list[tuple[int, str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._record(tag, attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._record(tag, attrs)

    def _record(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line, _ = self.getpos()
        for name, value in attrs:
            if value is None:
                continue
            if name == "id" or (tag == "a" and name == "name"):
                self.anchors.add(value)
            elif name in LINK_ATTRS:
                self.references.append((line, name, value))


def parse_page(path: Path) -> _PageParser:
    parser = _PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser


def is_external(value: str) -> bool:
    if value.startswith("//"):
        return True
    scheme = urlsplit(value).scheme.lower()
    return bool(scheme) and (scheme in EXTERNAL_SCHEMES or len(scheme) > 1)


def broken_references(site_dir: Path) -> list[str]:
    """Return one line per internal reference in site_dir/*.html that does not resolve."""
    site_dir = site_dir.resolve()
    pages = sorted(site_dir.glob("*.html"))
    parsed = {page: parse_page(page) for page in pages}
    problems: list[str] = []

    def anchors_of(target: Path) -> set[str]:
        if target not in parsed:
            parsed[target] = parse_page(target)
        return parsed[target].anchors

    for page in pages:
        label = f"{site_dir.name}/{page.relative_to(site_dir).as_posix()}"
        for line, attr, value in parsed[page].references:
            where = f'{label}:{line}: {attr}="{value}"'
            if is_external(value):
                continue
            parts = urlsplit(value)
            path_part = unquote(parts.path)
            fragment = unquote(parts.fragment)

            if path_part:
                target = (page.parent / path_part).resolve()
                if target.is_dir():
                    target = target / "index.html"
                if not target.is_relative_to(site_dir):
                    problems.append(f"{where}: points outside {site_dir.name}/")
                    continue
                if not target.is_file():
                    rel = target.relative_to(site_dir).as_posix()
                    problems.append(f"{where}: no such file {site_dir.name}/{rel}")
                    continue
            else:
                target = page

            if not fragment:
                continue
            if target.suffix.lower() != ".html":
                problems.append(f"{where}: fragment on a non-HTML target")
            elif fragment not in anchors_of(target):
                rel = target.relative_to(site_dir).as_posix()
                problems.append(f'{where}: no element with id="{fragment}" in {rel}')
    return problems


class SiteLinkCheckTest(unittest.TestCase):
    def test_every_internal_link_in_the_site_resolves(self) -> None:
        pages = sorted(SITE_DIR.glob("*.html"))
        self.assertGreater(len(pages), 0, "site/ has no HTML pages to check")
        problems = broken_references(SITE_DIR)
        self.assertEqual(problems, [], "broken internal links:\n" + "\n".join(problems))

    def test_the_pages_named_in_the_issue_are_checked(self) -> None:
        names = {page.name for page in SITE_DIR.glob("*.html")}
        for name in (
            "index.html",
            "consumers.html",
            "shapes.html",
            "schema.html",
            "capture.html",
            "404.html",
        ):
            self.assertIn(name, names)

    def test_zero_em_dashes_in_this_file(self) -> None:
        self.assertNotIn("\u2014", Path(__file__).read_text(encoding="utf-8"))


class SiteLinkCheckSyntheticTest(unittest.TestCase):
    """Drive the checker over temporary sites with known defects."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="site-link-check-")
        self.addCleanup(tmp.cleanup)
        self.site = Path(tmp.name) / "site"
        self.site.mkdir()

    def write(self, name: str, body: str) -> None:
        target = self.site / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")

    def test_valid_links_fragments_and_assets_pass(self) -> None:
        self.write(
            "index.html",
            '<link rel="stylesheet" href="assets/site.css">\n'
            '<a href="#top">top</a><h1 id="top">x</h1>\n'
            '<a href="shapes.html#has_home_domain">shape</a>\n'
            '<a href="shapes.html?view=all">query</a>\n'
            '<a href="./">self</a><a href="#">nothing</a>\n'
            '<script src="assets/site.js"></script>\n',
        )
        self.write("shapes.html", '<div id="has_home_domain"></div><a name="legacy"></a>\n')
        self.write("assets/site.css", "")
        self.write("assets/site.js", "")
        self.write("other.html", '<a href="shapes.html#legacy">old anchor</a>\n')
        self.assertEqual(broken_references(self.site), [])

    def test_external_links_are_skipped_not_fetched(self) -> None:
        self.write(
            "index.html",
            '<a href="https://example.invalid/missing">a</a>\n'
            '<link href="//fonts.example.invalid/x.css">\n'
            '<a href="mailto:nobody@example.invalid">m</a>\n',
        )
        self.assertEqual(broken_references(self.site), [])

    def test_missing_page_is_reported_with_file_and_line(self) -> None:
        self.write("index.html", '<p>one</p>\n<p>two</p>\n<a href="gone.html">x</a>\n')
        self.assertEqual(
            broken_references(self.site),
            ['site/index.html:3: href="gone.html": no such file site/gone.html'],
        )

    def test_missing_anchor_in_another_page_is_reported(self) -> None:
        self.write("index.html", '<a href="shapes.html#renamed">x</a>\n')
        self.write("shapes.html", '<div id="has_home_domain"></div>\n')
        self.assertEqual(
            broken_references(self.site),
            [
                'site/index.html:1: href="shapes.html#renamed": '
                'no element with id="renamed" in shapes.html'
            ],
        )

    def test_missing_in_page_anchor_is_reported(self) -> None:
        self.write("index.html", '<div id="main"></div>\n<a href="#mian">typo</a>\n')
        self.assertEqual(
            broken_references(self.site),
            ['site/index.html:2: href="#mian": no element with id="mian" in index.html'],
        )

    def test_missing_asset_is_reported(self) -> None:
        self.write("index.html", '<script src="assets/gone.js"></script>\n')
        self.assertEqual(
            broken_references(self.site),
            ['site/index.html:1: src="assets/gone.js": no such file site/assets/gone.js'],
        )

    def test_a_link_that_escapes_the_site_is_reported(self) -> None:
        (self.site.parent / "README.md").write_text("x", encoding="utf-8")
        self.write("index.html", '<a href="../README.md">up</a>\n')
        self.assertEqual(
            broken_references(self.site),
            ['site/index.html:1: href="../README.md": points outside site/'],
        )

    def test_every_broken_reference_is_reported_not_only_the_first(self) -> None:
        self.write("index.html", '<a href="a.html">a</a>\n<a href="#b">b</a>\n')
        self.write("404.html", '<a href="c.html">c</a>\n')
        self.assertEqual(len(broken_references(self.site)), 3)


if __name__ == "__main__":
    unittest.main()
