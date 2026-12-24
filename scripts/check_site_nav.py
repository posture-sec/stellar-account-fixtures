#!/usr/bin/env python3
"""Check that every page in `site/` is reachable through the navigation menus.

Starting at `index.html`, follow the links inside `<nav>` elements. Exit 1 when a nav link
points at a file that does not exist, or when a page (other than `404.html`) is never reached.

Usage:
    scripts/check_site_nav.py [path-to-site]
"""

from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

SITE_DIR = Path(__file__).resolve().parents[1] / "site"
START_PAGE = "index.html"
UNLISTED = {"404.html"}


class NavLinks(HTMLParser):
    """Collect the local targets of every `<a href>` inside a `<nav>`."""

    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.targets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "nav":
            self.depth += 1
        elif tag == "a" and self.depth:
            url = urlsplit(dict(attrs).get("href") or "")
            if url.path and not url.scheme and not url.netloc:
                self.targets.append(unquote(url.path))

    def handle_endtag(self, tag: str) -> None:
        if tag == "nav" and self.depth:
            self.depth -= 1


def nav_links(page: Path) -> list[str]:
    parser = NavLinks()
    parser.feed(page.read_text(encoding="utf-8"))
    return parser.targets


def problems(site: Path) -> list[str]:
    """One sentence per broken nav link or unreachable page."""
    pages = {p.relative_to(site).as_posix() for p in site.rglob("*.html")}
    if START_PAGE not in pages:
        return [f"{START_PAGE} is missing"]
    found: list[str] = []
    for name in sorted(pages):
        for target in nav_links(site / name):
            if not ((site / name).parent / target).is_file():
                found.append(f"{name}: nav link to missing file {target}")
    reached: set[str] = set()
    queue = [START_PAGE]
    while queue:
        name = queue.pop()
        if name in reached or name not in pages:
            continue
        reached.add(name)
        for target in nav_links(site / name):
            resolved = ((site / name).parent / target).resolve()
            if resolved.is_relative_to(site.resolve()):
                queue.append(resolved.relative_to(site.resolve()).as_posix())
    found.extend(
        f"{name}: not reachable from the navigation of {START_PAGE}"
        for name in sorted(pages - reached - UNLISTED)
    )
    return found


def main(argv: list[str]) -> int:
    site = Path(argv[0]) if argv else SITE_DIR
    found = problems(site)
    for line in found:
        print(f"check_site_nav: {line}", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
