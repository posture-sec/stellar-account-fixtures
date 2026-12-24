#!/usr/bin/env python3
"""A seed-shaped finding says where the token is, never what it is (issue #197).

Before this, the refusal named the file and nothing else, and the largest account.json is
thousands of lines. The finding now carries the line, the column and the length of the
match, for both files, and the token is never echoed. The seed sample is built at run time
from thirty-two zero bytes, as the other suites do, so nothing in this tree is a key.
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

FIXTURE = "default-plain"
WHERE = f"fixtures/{FIXTURE}"


def encode_strkey(version: int, key: bytes) -> str:
    body = bytes([version]) + key
    raw = body + validate.crc16_xmodm(body).to_bytes(2, "little")
    bits = int.from_bytes(raw, "big")
    return "".join(
        validate.STRKEY_ALPHABET[(bits >> (5 * (55 - index))) & 0x1F] for index in range(56)
    )


ZERO_SEED = encode_strkey(144, bytes(32))
SHAPE_ONLY_SEED = "S" + "Q" * 55


class SeedFindingPosition(unittest.TestCase):
    def test_the_sample_is_a_decodable_seed(self) -> None:
        self.assertTrue(validate.is_valid_seed(ZERO_SEED))

    def test_line_column_and_length_are_reported(self) -> None:
        text = 'first = 1\nsecond = 2\nnote = "' + ZERO_SEED + '"\n'
        findings = validate.seed_findings(text, "sidecar")
        self.assertEqual(
            findings,
            [
                "sidecar contains a seed-shaped string and its checksum verifies at line 3, "
                "column 9 (56 characters); the corpus holds public data only"
            ],
        )

    def test_a_token_on_the_first_line_is_line_one_column_one(self) -> None:
        findings = validate.seed_findings(SHAPE_ONLY_SEED + "\n", "account.json")
        self.assertEqual(
            findings,
            [
                "account.json contains a seed-shaped string at line 1, column 1 "
                "(56 characters); the corpus holds public data only"
            ],
        )

    def test_each_match_gets_its_own_position(self) -> None:
        text = f"{ZERO_SEED}\n\n  {SHAPE_ONLY_SEED}\n"
        findings = validate.seed_findings(text, "account.json")
        self.assertEqual(len(findings), 2)
        self.assertIn("at line 1, column 1 ", findings[0])
        self.assertIn("at line 3, column 3 ", findings[1])

    def test_a_crlf_file_still_counts_lines(self) -> None:
        findings = validate.seed_findings(f"a\r\nb\r\n{ZERO_SEED}\r\n", "sidecar")
        self.assertIn("at line 3, column 1 ", findings[0])

    def test_the_token_is_never_echoed(self) -> None:
        for token in (ZERO_SEED, SHAPE_ONLY_SEED):
            for finding in validate.seed_findings(f"x {token} y\n", "sidecar"):
                self.assertNotIn(token, finding)
                self.assertIn("seed-shaped string", finding)

    def test_a_clean_text_has_no_findings(self) -> None:
        self.assertEqual(validate.seed_findings("nothing here\n", "sidecar"), [])


class SeedPositionInACorpus(unittest.TestCase):
    """Both call sites, driven through validate() over a copy of one shipped fixture."""

    def setUp(self) -> None:
        stage = tempfile.TemporaryDirectory(prefix="seed-position-")
        self.addCleanup(stage.cleanup)
        self.root = Path(stage.name)
        shutil.copytree(REPO_ROOT / "corpus", self.root / "corpus")
        self.fixture = self.root / "fixtures" / FIXTURE
        shutil.copytree(REPO_ROOT / "fixtures" / FIXTURE, self.fixture)

    def seed_problems(self) -> list[str]:
        problems, _ = validate.validate(self.root)
        return [p for p in problems if "seed-shaped string" in p]

    def test_account_json_finding_names_the_line(self) -> None:
        path = self.fixture / "account.json"
        lines = path.read_bytes().decode("utf-8").split("\n")
        lines.insert(3, f'  "zz_note": "{ZERO_SEED}",')
        path.write_bytes("\n".join(lines).encode("utf-8"))
        problems = self.seed_problems()
        self.assertEqual(
            problems,
            [
                f"{WHERE}: account.json contains a seed-shaped string and its checksum "
                "verifies at line 4, column 15 (56 characters); the corpus holds public data only"
            ],
        )

    def test_sidecar_finding_names_the_line(self) -> None:
        path = self.fixture / "fixture.toml"
        lines = path.read_bytes().decode("utf-8").split("\n")
        self.assertTrue(lines[2].startswith("id = "), lines[2])
        lines[2] = f'id = "{ZERO_SEED}"'
        path.write_bytes("\n".join(lines).encode("utf-8"))
        problems = self.seed_problems()
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(
            problems[0].startswith(f"{WHERE}: sidecar contains a seed-shaped string"), problems[0]
        )
        self.assertIn("at line 3, column 7 (56 characters)", problems[0])
        self.assertNotIn(ZERO_SEED, problems[0])

    def test_the_problem_count_is_unchanged_by_the_position(self) -> None:
        path = self.fixture / "account.json"
        lines = path.read_bytes().decode("utf-8").split("\n")
        lines.insert(3, f'  "a": "{ZERO_SEED}", "b": "{SHAPE_ONLY_SEED}",')
        path.write_bytes("\n".join(lines).encode("utf-8"))
        self.assertEqual(len(self.seed_problems()), 2)


if __name__ == "__main__":
    unittest.main()
