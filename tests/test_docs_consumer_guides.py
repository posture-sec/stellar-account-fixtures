#!/usr/bin/env python3
"""Run the code in the consumer guides against this checkout (issues #112, #113, #114).

`docs/consumers/*.md` show consumers how to read fixtures. A guide whose example no longer
runs, or whose printed output no longer matches the corpus, teaches the wrong thing, so each
guide's ```python blocks are joined in order and executed in a subprocess with
`ACCOUNT_FIXTURES` pointing at this repository. The run must exit 0, every embedded unittest
run must pass, and every plain block a guide introduces with "prints" must appear verbatim
in the output.

Run: python3 -m unittest tests/test_docs_consumer_guides.py
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
GUIDES_DIR = REPO_ROOT / "docs" / "consumers"
GUIDES = ("vendoring.md", "gauge.md", "airlock.md")

FENCE_RE = re.compile(r"^```([A-Za-z0-9_-]*)\n(.*?)^```\n", re.MULTILINE | re.DOTALL)


def code_blocks(text: str) -> list[tuple[str, str, str]]:
    """Return (language, body, prose before the block) for every fenced block."""
    blocks = []
    last_end = 0
    for match in FENCE_RE.finditer(text):
        blocks.append((match.group(1), match.group(2), text[last_end : match.start()]))
        last_end = match.end()
    return blocks


def run_guide(name: str) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    text = (GUIDES_DIR / name).read_text(encoding="utf-8")
    blocks = code_blocks(text)
    program = "\n\n".join(body for language, body, _ in blocks if language == "python")
    expected = [
        body
        for language, body, before in blocks
        if language == "" and "prints" in before.rstrip().rsplit("\n\n", 1)[-1]
    ]
    env = dict(os.environ, ACCOUNT_FIXTURES=str(REPO_ROOT))
    done = subprocess.run(
        [sys.executable, "-c", program],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        env=env,
        timeout=120,
    )
    return done, expected


class ConsumerGuidesRunTest(unittest.TestCase):
    def test_every_guide_is_present(self) -> None:
        for name in GUIDES:
            self.assertTrue((GUIDES_DIR / name).is_file(), name)

    def test_each_guide_has_python_to_run(self) -> None:
        for name in GUIDES:
            with self.subTest(guide=name):
                text = (GUIDES_DIR / name).read_text(encoding="utf-8")
                languages = [language for language, _, _ in code_blocks(text)]
                self.assertIn("python", languages)

    def test_guide_code_runs_and_matches_its_documented_output(self) -> None:
        for name in GUIDES:
            with self.subTest(guide=name):
                done, expected = run_guide(name)
                report = f"stdout:\n{done.stdout}\nstderr:\n{done.stderr}"
                self.assertEqual(done.returncode, 0, report)
                self.assertNotIn("FAILED", done.stderr, report)
                self.assertNotIn("Traceback", done.stderr, report)
                for block in expected:
                    self.assertIn(block, done.stdout, report)

    def test_embedded_unittest_runs_report_their_cases(self) -> None:
        # vendoring has one suite, gauge one, airlock two: each prints its own "OK".
        expected_ok = {"vendoring.md": 1, "gauge.md": 1, "airlock.md": 2}
        for name, count in expected_ok.items():
            with self.subTest(guide=name):
                done, _ = run_guide(name)
                self.assertEqual(done.stderr.count("\nOK\n"), count, done.stderr)

    def test_guides_contain_no_em_dashes(self) -> None:
        for path in [Path(__file__), *(GUIDES_DIR / name for name in GUIDES)]:
            self.assertNotIn("\u2014", path.read_text(encoding="utf-8"), str(path))


if __name__ == "__main__":
    unittest.main()
