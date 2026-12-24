#!/usr/bin/env python3
"""``tools/manifest.py`` names a fixture directory that lost one of its two files (issue #202).

``build_manifest`` used to skip any directory without both ``account.json`` and
``fixture.toml``, so a fixture that lost a file simply was not in the manifest and the
consumer saw a shorter list and no error. This suite pins both halves of the rule: a
directory with exactly one of the files is reported on stderr in ``validate.py``'s words and
makes the exit status 1, and a directory that is not a fixture (neither file, or a hidden
name) is still skipped without a word. A partial record is never printed, and the records
of complete fixtures still come out one JSON object per line.
"""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from tools import manifest  # noqa: E402

ACCOUNT = '{"account_id": "G"}\n'
# The sidecar digest must match account.json: build_manifest refuses a disagreement.
SHA = hashlib.sha256(ACCOUNT.encode("utf-8")).hexdigest()


class IncompleteFixture(unittest.TestCase):
    def setUp(self) -> None:
        stage = tempfile.TemporaryDirectory(prefix="manifest-incomplete-")
        self.addCleanup(stage.cleanup)
        self.fixtures = Path(stage.name)

    def complete(self, name: str) -> None:
        directory = self.fixtures / name
        directory.mkdir()
        (directory / "account.json").write_text(ACCOUNT, encoding="utf-8")
        (directory / "fixture.toml").write_text(
            f'id = "{name}"\naccount_id = "G"\nnetwork = "public"\nledger = 7\nsha256 = "{SHA}"\n',
            encoding="utf-8",
        )

    def only(self, name: str, filename: str) -> None:
        directory = self.fixtures / name
        directory.mkdir()
        (directory / filename).write_text("{}\n" if filename.endswith("json") else 'id = "x"\n')

    def run_main(self) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(manifest, "FIXTURES_DIR", self.fixtures),
            mock.patch.object(sys, "argv", ["manifest.py"]),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            code = manifest.main()
        return code, out.getvalue(), err.getvalue()

    def test_a_directory_without_its_account_file_is_named_and_fails_the_run(self) -> None:
        self.complete("good")
        self.only("lost-account", "fixture.toml")

        code, _, err = self.run_main()

        self.assertEqual(code, 1)
        self.assertEqual(err, "manifest: fixtures/lost-account: missing file(s): account.json\n")

    def test_a_directory_without_its_sidecar_is_named_and_fails_the_run(self) -> None:
        self.complete("good")
        self.only("lost-sidecar", "account.json")

        code, _, err = self.run_main()

        self.assertEqual(code, 1)
        self.assertEqual(err, "manifest: fixtures/lost-sidecar: missing file(s): fixture.toml\n")

    def test_the_message_is_the_one_validate_py_prints(self) -> None:
        self.only("lost-account", "fixture.toml")

        (message,) = manifest.find_incomplete(self.fixtures)

        # validate.py reports `<where>: missing file(s): <names>` with where `fixtures/<name>`.
        self.assertEqual(message, "fixtures/lost-account: missing file(s): account.json")

    def test_every_incomplete_directory_is_named_in_name_order(self) -> None:
        self.only("zeta", "fixture.toml")
        self.only("alpha", "account.json")
        self.complete("good")

        code, _, err = self.run_main()

        self.assertEqual(code, 1)
        self.assertEqual(
            err.splitlines(),
            [
                "manifest: fixtures/alpha: missing file(s): fixture.toml",
                "manifest: fixtures/zeta: missing file(s): account.json",
            ],
        )

    def test_no_partial_record_is_printed_and_complete_ones_still_are(self) -> None:
        self.complete("good")
        self.only("half", "fixture.toml")

        _, out, _ = self.run_main()

        records = [json.loads(line) for line in out.splitlines()]
        self.assertEqual([record["id"] for record in records], ["good"])
        self.assertEqual(
            set(records[0]),
            {"id", "account_id", "network", "kind", "ledger", "sha256", "manifest_version"},
        )
        self.assertNotIn("half", out)

    def test_a_directory_with_neither_file_is_skipped_without_a_word(self) -> None:
        self.complete("good")
        (self.fixtures / "scratch").mkdir()
        (self.fixtures / "scratch" / "notes.txt").write_text("x\n", encoding="utf-8")

        code, out, err = self.run_main()

        self.assertEqual((code, err), (0, ""))
        self.assertEqual([json.loads(line)["id"] for line in out.splitlines()], ["good"])

    def test_a_hidden_directory_is_never_looked_at_even_with_one_file(self) -> None:
        self.complete("good")
        self.only(".cache", "account.json")
        (self.fixtures / ".git").mkdir()

        code, _, err = self.run_main()

        self.assertEqual((code, err), (0, ""))
        self.assertEqual(manifest.find_incomplete(self.fixtures), [])

    def test_a_file_beside_the_fixture_directories_is_ignored(self) -> None:
        self.complete("good")
        (self.fixtures / "stray.txt").write_text("x\n", encoding="utf-8")

        self.assertEqual(self.run_main()[0], 0)

    def test_a_clean_corpus_exits_zero_with_nothing_on_stderr(self) -> None:
        self.complete("one")
        self.complete("two")

        code, out, err = self.run_main()

        self.assertEqual((code, err), (0, ""))
        self.assertEqual(len(out.splitlines()), 2)

    def test_the_shipped_corpus_has_no_incomplete_directory(self) -> None:
        self.assertEqual(manifest.find_incomplete(), [])

    def test_a_missing_fixtures_directory_reports_nothing(self) -> None:
        self.assertEqual(manifest.find_incomplete(self.fixtures / "absent"), [])


if __name__ == "__main__":
    unittest.main()
