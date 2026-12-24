#!/usr/bin/env python3
"""A regular file directly under fixtures/ is reported (issue #177).

``validate()`` built its directory list with ``p.is_dir()``, so a stray file at the top of
``fixtures/`` (an editor backup, a half-moved fixture) was dropped before any check ran and
the corpus still reported ``corpus agrees with itself``. This suite builds a temporary
corpus, drops a file beside the fixture directories, and pins the one problem naming it and
the exit code 1.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import validate  # noqa: E402

FIXTURE_ID = "plain"
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"


def valid_account_id() -> str:
    body = bytes([validate.VERSION_ACCOUNT]) + bytes(range(32))
    raw = body + validate.crc16_xmodm(body).to_bytes(2, "little")
    bits = int.from_bytes(raw, "big")
    return "".join(ALPHABET[(bits >> (5 * (55 - index))) & 0x1F] for index in range(56))


class StrayRootFile(unittest.TestCase):
    def setUp(self) -> None:
        stage = tempfile.TemporaryDirectory(prefix="stray-root-file-")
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
        fixture_dir = self.root / "fixtures" / FIXTURE_ID
        fixture_dir.mkdir(parents=True)
        (fixture_dir / "account.json").write_bytes(
            (json.dumps(account, indent=2, sort_keys=True) + "\n").encode("utf-8")
        )
        # The shipped corpus carries fixtures/README.md as its index (issue #37), and the
        # validator allows exactly that one file beside the fixture directories.
        (self.root / "fixtures" / "README.md").write_bytes(b"# index\n")
        labels = "".join(f'  "{label}",\n' for label in sorted(validate.shapes_of(account)))
        (fixture_dir / "fixture.toml").write_bytes(
            (
                "schema_version = 1\n"
                f'id = "{FIXTURE_ID}"\n'
                'kind = "synthetic"\n'
                'scenario = "synthetic: a stray root file is refused"\n'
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

    def test_a_clean_corpus_with_the_readme_index_has_no_problem(self) -> None:
        self.assertEqual(self.problems(), [])

    def test_a_stray_file_is_one_problem_naming_it(self) -> None:
        (self.root / "fixtures" / "notes.txt").write_bytes(b"stray\n")

        self.assertEqual(self.problems(), ["fixtures: unexpected file(s): notes.txt"])

    def test_each_stray_file_is_named_in_name_order(self) -> None:
        (self.root / "fixtures" / "zeta.txt").write_bytes(b"z\n")
        (self.root / "fixtures" / "alpha.txt").write_bytes(b"a\n")

        self.assertEqual(
            self.problems(),
            [
                "fixtures: unexpected file(s): alpha.txt",
                "fixtures: unexpected file(s): zeta.txt",
            ],
        )

    def test_a_symlink_to_a_directory_is_not_reported_as_a_file(self) -> None:
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        try:
            os.symlink(elsewhere, self.root / "fixtures" / "linked", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("this platform cannot create symlinks")

        problems = self.problems()

        self.assertNotIn("fixtures: unexpected file(s): linked", problems)
        self.assertIn("fixtures/linked: missing file(s): account.json, fixture.toml", problems)

    def test_exit_code_is_one_through_the_cli(self) -> None:
        (self.root / "fixtures" / "notes.txt").write_bytes(b"stray\n")

        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "validate.py"), "--root", str(self.root)],
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("fixtures: unexpected file(s): notes.txt", result.stderr)

    def test_zero_em_dashes(self) -> None:
        content = Path(__file__).read_text(encoding="utf-8")
        self.assertNotIn("\u2014", content)


if __name__ == "__main__":
    unittest.main()
