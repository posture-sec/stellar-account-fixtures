#!/usr/bin/env python3
"""A sidecar that starts with a UTF-8 byte order mark is refused by name (issue #195).

An editor that saves "UTF-8 with BOM" writes the three bytes EF BB BF before the first key.
They are invisible in that editor, and before this check the only message was tomllib's
refusal of line 1, which never said what was on it. The BOM is refused, not stripped, so the
three bytes are written here at run time and the message is pinned.
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import validate  # noqa: E402

BOM = b"\xef\xbb\xbf"
WHERE = "fixtures/default-plain"
MESSAGE = "sidecar starts with a UTF-8 byte order mark (EF BB BF); save it as UTF-8 without a BOM"
SHIPPED = REPO_ROOT / "fixtures" / "default-plain" / "fixture.toml"


def problems_for(raw: bytes) -> tuple[list[str], dict | None]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "fixture.toml"
        path.write_bytes(raw)
        corpus = validate.Corpus(Path(tmp))
        data = validate.load_manifest(corpus, path, WHERE)
    return corpus.problems, data


class SidecarByteOrderMark(unittest.TestCase):
    def test_the_message_constant_is_the_pinned_text(self) -> None:
        self.assertEqual(validate.BOM_PROBLEM, MESSAGE)

    def test_a_bom_on_a_valid_sidecar_is_one_problem_that_names_it(self) -> None:
        problems, data = problems_for(BOM + SHIPPED.read_bytes())
        self.assertEqual(problems, [f"{WHERE}: {MESSAGE}"])
        self.assertIsNone(data)

    def test_no_unknown_or_missing_key_message_fires(self) -> None:
        problems, _ = problems_for(BOM + SHIPPED.read_bytes())
        joined = "\n".join(problems)
        self.assertNotIn("unknown key(s)", joined)
        self.assertNotIn("missing key(s)", joined)
        self.assertNotIn("not valid TOML", joined)
        self.assertNotIn("\ufeff", joined)

    def test_the_same_sidecar_without_the_bom_is_clean(self) -> None:
        problems, data = problems_for(SHIPPED.read_bytes())
        self.assertEqual(problems, [])
        self.assertIsNotNone(data)

    def test_a_bom_after_the_first_byte_is_not_this_problem(self) -> None:
        problems, _ = problems_for(b"# comment " + BOM + b"\n" + SHIPPED.read_bytes())
        self.assertNotIn(f"{WHERE}: {MESSAGE}", problems)

    def test_validate_reports_the_bom_once_for_a_corpus_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(REPO_ROOT / "corpus", root / "corpus")
            fixture = root / "fixtures" / "default-plain"
            shutil.copytree(REPO_ROOT / "fixtures" / "default-plain", fixture)
            sidecar = fixture / "fixture.toml"
            sidecar.write_bytes(BOM + sidecar.read_bytes())
            problems, _ = validate.validate(root)
        self.assertEqual(problems, [f"{WHERE}: {MESSAGE}"])


if __name__ == "__main__":
    unittest.main()
