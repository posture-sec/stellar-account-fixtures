#!/usr/bin/env python3
"""A subdirectory inside a fixture is a validator problem, named once (issue #199).

``SCHEMA.md`` section 1 says a fixture directory holds exactly ``account.json`` and
``fixture.toml``. ``validate_fixture`` used to build its set of names from files only, so
a whole copied tree passed. This suite builds a fixture with a nested directory and pins
the message, ``fixtures/<name>: unexpected directory: <dir>``, one problem per directory,
nothing said about what is inside it, and a symlink to a directory reported like any other
and never entered.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import validate  # noqa: E402

FIXTURE_ID = "plain"
WHERE = f"fixtures/{FIXTURE_ID}"
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"


def valid_account_id() -> str:
    """A G... address whose version byte and CRC16 both verify."""
    body = bytes([validate.VERSION_ACCOUNT]) + bytes(range(32))
    raw = body + validate.crc16_xmodm(body).to_bytes(2, "little")
    bits = int.from_bytes(raw, "big")
    return "".join(ALPHABET[(bits >> (5 * (55 - index))) & 0x1F] for index in range(56))


class NestedDirectoryRefused(unittest.TestCase):
    def setUp(self) -> None:
        stage = tempfile.TemporaryDirectory(prefix="nested-directory-refused-")
        self.addCleanup(stage.cleanup)
        self.root = Path(stage.name)
        account_id = valid_account_id()
        account: dict[str, object] = {
            "account_id": account_id,
            "sequence": "1",
            "balances": [],
            "signers": [{"key": account_id, "weight": 1}],
            "thresholds": {"low_threshold": 0, "med_threshold": 0, "high_threshold": 0},
            "flags": {},
        }
        self.fixture_dir = self.root / "fixtures" / FIXTURE_ID
        self.fixture_dir.mkdir(parents=True)
        (self.fixture_dir / "account.json").write_bytes(
            (json.dumps(account, indent=2, sort_keys=True) + "\n").encode("utf-8")
        )
        labels = "".join(f'  "{label}",\n' for label in sorted(validate.shapes_of(account)))
        (self.fixture_dir / "fixture.toml").write_bytes(
            (
                "schema_version = 1\n"
                f'id = "{FIXTURE_ID}"\n'
                'kind = "synthetic"\n'
                'scenario = "synthetic: a directory inside a fixture is refused"\n'
                f'account_id = "{account_id}"\n'
                'network = "public"\n'
                f"shape = [\n{labels}]\n"
            ).encode()
        )
        corpus = self.root / "corpus"
        corpus.mkdir()
        document = (
            json.dumps({"network_passphrase": validate.NETWORKS["public"][1]}) + "\n"
        ).encode()
        (corpus / "root-public.json").write_bytes(document)
        (corpus / "root-public.toml").write_bytes(
            (
                'url = "https://horizon.stellar.org/"\n'
                'captured_at = "2026-11-25T00:00:00Z"\n'
                f'sha256 = "{hashlib.sha256(document).hexdigest()}"\n'
            ).encode()
        )

    def problems(self) -> list[str]:
        return validate.validate(self.root)[0]

    def test_a_fixture_without_a_directory_is_clean(self) -> None:
        self.assertEqual(self.problems(), [])

    def test_a_subdirectory_is_one_problem_naming_it(self) -> None:
        (self.fixture_dir / "backup").mkdir()
        self.assertEqual(self.problems(), [f"{WHERE}: unexpected directory: backup"])

    def test_what_is_inside_the_directory_is_not_listed(self) -> None:
        nested = self.fixture_dir / "backup" / "2026"
        nested.mkdir(parents=True)
        (nested / "account.json").write_text("{}\n", encoding="utf-8")
        (nested / "notes.txt").write_text("stray\n", encoding="utf-8")
        self.assertEqual(self.problems(), [f"{WHERE}: unexpected directory: backup"])

    def test_each_directory_is_its_own_problem_in_name_order(self) -> None:
        (self.fixture_dir / "zeta").mkdir()
        (self.fixture_dir / "alpha").mkdir()
        self.assertEqual(
            self.problems(),
            [f"{WHERE}: unexpected directory: alpha", f"{WHERE}: unexpected directory: zeta"],
        )

    def test_a_directory_and_a_file_are_reported_separately(self) -> None:
        (self.fixture_dir / "backup").mkdir()
        (self.fixture_dir / "notes.txt").write_text("stray\n", encoding="utf-8")
        self.assertEqual(
            self.problems(),
            [f"{WHERE}: unexpected file(s): notes.txt", f"{WHERE}: unexpected directory: backup"],
        )

    def test_a_directory_named_like_a_required_file_does_not_stand_in_for_it(self) -> None:
        (self.fixture_dir / "fixture.toml").unlink()
        (self.fixture_dir / "fixture.toml").mkdir()
        self.assertEqual(
            self.problems(),
            [
                f"{WHERE}: unexpected directory: fixture.toml",
                f"{WHERE}: missing file(s): fixture.toml",
            ],
        )

    def test_a_symlink_to_a_directory_is_reported_and_not_followed(self) -> None:
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "fixture.toml").write_text("not read\n", encoding="utf-8")
        try:
            os.symlink(elsewhere, self.fixture_dir / "linked", target_is_directory=True)
            os.symlink(self.fixture_dir, self.fixture_dir / "loop", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("this platform cannot create symlinks")
        self.assertEqual(
            self.problems(),
            [f"{WHERE}: unexpected directory: linked", f"{WHERE}: unexpected directory: loop"],
        )

    def test_the_shipped_corpus_is_still_clean(self) -> None:
        self.assertEqual(validate.validate(REPO_ROOT)[0], [])


if __name__ == "__main__":
    unittest.main()
