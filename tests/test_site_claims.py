"""Check static coverage claims against the account bytes."""

import json
import re
import unittest
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, ClassVar

from validate import ALL_SHAPES, shapes_of

ROOT = Path(__file__).resolve().parents[1]


class Claims(HTMLParser):
    """Keep source lines and visible text for badges and table cells."""

    section: str
    tables: dict[str, list[list[tuple[int, str]]]]
    badges: list[tuple[int, str]]
    entries: list[tuple[int, str, str]]
    entry: bool
    badge: bool
    cell: bool
    line: int
    parts: list[str]

    def __init__(self, path: Path) -> None:
        super().__init__()
        self.section = ""
        self.tables = defaultdict(list)
        self.badges = []
        self.entries = []
        self.entry = False
        self.badge = False
        self.cell = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        line = self.getpos()[0]
        if tag == "section":
            self.section = attributes.get("id") or ""
        elif tag == "h3" and attributes.get("class") == "entry-name":
            self.entry = True
            self.line = line
            self.parts = []
        elif tag == "tr":
            self.tables[self.section].append([])
        elif tag in ("td", "th"):
            self.cell = True
            self.line = line
            self.parts = [attributes.get("aria-label") or ""]
        elif tag == "a" and attributes.get("href") == "shapes.html" and not self.cell:
            self.badge = True
            self.line = line
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.cell or self.badge or self.entry:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "section":
            self.section = ""
        elif tag == "h3" and self.entry:
            self.entries.append((self.line, self.parts[0].strip(), "".join(self.parts[1:]).strip()))
            self.entry = False
        elif tag in ("td", "th"):
            self.tables[self.section][-1].append((self.line, "".join(self.parts).strip()))
            self.cell = False
        elif tag == "a" and self.badge:
            value = " ".join("".join(self.parts).split())
            if value.startswith("Shapes "):
                self.badges.append((self.line, value))
            self.badge = False


class SiteClaims(unittest.TestCase):
    pages: ClassVar[dict[str, Claims]]
    accounts: ClassVar[dict[str, dict[str, Any]]]
    shapes: ClassVar[dict[str, set[str]]]
    counts: ClassVar[Counter[str]]
    gaps: ClassVar[frozenset[str]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.pages = {p.name: Claims(p) for p in (ROOT / "site").glob("*.html")}
        cls.accounts = {
            p.parent.name: json.loads(p.read_bytes())
            for p in (ROOT / "fixtures").glob("*/account.json")
        }
        cls.shapes = {key: shapes_of(body) for key, body in cls.accounts.items()}
        cls.counts = Counter(label for labels in cls.shapes.values() for label in labels)
        cls.gaps = ALL_SHAPES - cls.counts.keys()

    def test_shape_badges(self):
        for name, page in self.pages.items():
            self.assertTrue(page.badges, f"site/{name}:1 missing shape badge")
            for line, value in page.badges:
                self.assertEqual(value, f"Shapes {len(ALL_SHAPES)}", f"site/{name}:{line}")

    def test_grid(self):
        header, *rows, totals = self.pages["shapes.html"].tables["grid"]
        labels = [value for _, value in header[1:]]
        for line, label in header[1:]:
            self.assertIn(label, ALL_SHAPES, f"site/shapes.html:{line}")
        self.assertCountEqual(labels, ALL_SHAPES, f"site/shapes.html:{header[0][0]}")
        self.assertCountEqual(
            [r[0][1] for r in rows], self.shapes.keys(), f"site/shapes.html:{header[0][0]}"
        )
        for row in [*rows, totals]:
            line, key = row[0]
            self.assertEqual(len(row), len(header), f"site/shapes.html:{line}")
            for label, (line, value) in zip(labels, row[1:], strict=True):
                if row is totals:
                    expected = str(self.counts[label])
                else:
                    expected = "carried" if label in self.shapes[key] else "not carried"
                self.assertEqual(value, expected, f"site/shapes.html:{line} {key} {label}")

    def test_label_totals(self):
        entries = self.pages["shapes.html"].entries
        for line, label, tally in entries:
            where = f"site/shapes.html:{line} {label}"
            self.assertIn(label, ALL_SHAPES, where)
            self.assertEqual(tally, f"{self.counts[label]} of {len(self.accounts)}", where)
        self.assertCountEqual([label for _, label, _ in entries], ALL_SHAPES, "site/shapes.html:1")

    def test_gap_list(self):
        header, *rows = self.pages["shapes.html"].tables["gaps"]
        for row in rows:
            line, label = row[0]
            self.assertIn(label, self.gaps, f"site/shapes.html:{line}")
        self.assertCountEqual(
            [r[0][1] for r in rows], self.gaps, f"site/shapes.html:{header[0][0]}"
        )

    def test_consumer_counts_and_gaps(self):
        header, *rows = self.pages["consumers.html"].tables["selecting"]
        self.assertTrue(rows, f"site/consumers.html:{header[0][0]}")
        claims = []
        for row in rows:
            (_, _), (line, names), (count_line, counts), (note_line, note) = row
            labels = names.split(" / ")
            for label in labels:
                self.assertIn(label, ALL_SHAPES, f"site/consumers.html:{line}")
            expected = " / ".join(str(self.counts[label]) for label in labels)
            self.assertEqual(counts, expected, f"site/consumers.html:{count_line} {names}")
            where = f"site/consumers.html:{note_line}"
            for label in re.findall(r"(\w+) is uncovered", note):
                self.assertIn(label, self.gaps, where)
                claims.append(label)
            if "have no capture" in note:
                for flag in re.findall(r"auth_\w+", note):
                    self.assertIn(flag, self.gaps, where)
            if "many_balances" in labels:
                sizes = sorted(
                    (
                        len(self.accounts[key]["balances"])
                        for key, shapes in self.shapes.items()
                        if "many_balances" in shapes
                    ),
                    reverse=True,
                )
                self.assertEqual([int(n) for n in re.findall(r"\d+", note)], sizes, where)
        self.assertTrue(claims, f"site/consumers.html:{header[0][0]} missing uncovered claim")
