#!/usr/bin/env python3
"""An --update refuses a fixture directory holding anything but the two schema files (issue #192).

A capture writes `account.json` and `fixture.toml`. When `--update` reuses an existing
fixture directory, a third file left there by hand or by an older tool would make the
corpus fail `validate.py`'s `unexpected file(s)` check after the capture succeeded. The
chosen behaviour is refusal before any network request, naming every unexpected entry;
nothing is deleted, so a file a contributor meant to keep is not at risk. Entries are
listed by name only and symlinks are never followed.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import tomllib
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools import capture  # noqa: E402

ACCOUNT_ID = "GAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAWHF"
FIXTURE_ID = "stray-file"
LEDGER = 500
ROOT_DOCUMENT = {
    "network_passphrase": capture.PASSPHRASES["public"],
    "horizon_version": "test",
}


class FakeHorizon:
    """One account read, recording every URL it is asked for."""

    def __init__(self, ledger: int = LEDGER) -> None:
        self.ledger = ledger
        self.calls: list[str] = []

    def __call__(self, url: str, cap: int) -> bytes:
        self.calls.append(url)
        if url.endswith("/"):
            return json.dumps(ROOT_DOCUMENT).encode("utf-8")
        return json.dumps({"account_id": ACCOUNT_ID, "last_modified_ledger": self.ledger}).encode(
            "utf-8"
        )


class UpdateStrayFileRefusal(unittest.TestCase):
    def setUp(self) -> None:
        stage = tempfile.TemporaryDirectory()
        self.addCleanup(stage.cleanup)
        self.root = Path(stage.name)
        self.fake = FakeHorizon()
        with mock.patch.object(capture, "fetch", self.fake):
            self.directory = capture.capture(
                FIXTURE_ID, ACCOUNT_ID, "stray file test", "public", self.root, False
            )
        self.fake.calls.clear()

    def update(self, ledger: int = LEDGER + 1) -> Path:
        self.fake.ledger = ledger
        with mock.patch.object(capture, "fetch", self.fake):
            return capture.capture(
                FIXTURE_ID, ACCOUNT_ID, "stray file test", "public", self.root, True
            )

    def test_the_initial_capture_wrote_exactly_the_two_schema_files(self) -> None:
        self.assertEqual(
            sorted(entry.name for entry in self.directory.iterdir()),
            ["account.json", "fixture.toml"],
        )

    def test_an_update_with_a_stray_file_is_refused_before_any_fetch(self) -> None:
        stray = self.directory / "notes.txt"
        stray.write_text("keep me\n", encoding="utf-8")
        body_before = (self.directory / "account.json").read_bytes()
        sidecar_before = (self.directory / "fixture.toml").read_bytes()
        with self.assertRaises(capture.Refused) as raised:
            self.update()
        message = str(raised.exception)
        self.assertIn("unexpected file(s)", message)
        self.assertIn("notes.txt", message)
        self.assertEqual(self.fake.calls, [])
        self.assertEqual(stray.read_text(encoding="utf-8"), "keep me\n")
        self.assertEqual((self.directory / "account.json").read_bytes(), body_before)
        self.assertEqual((self.directory / "fixture.toml").read_bytes(), sidecar_before)

    def test_every_stray_entry_is_named_in_sorted_order(self) -> None:
        (self.directory / "zzz.log").write_text("z\n", encoding="utf-8")
        (self.directory / "aaa.bak").write_text("a\n", encoding="utf-8")
        (self.directory / "account.json.bak").write_text("old\n", encoding="utf-8")
        with self.assertRaises(capture.Refused) as raised:
            self.update()
        message = str(raised.exception)
        self.assertIn("aaa.bak, account.json.bak, zzz.log", message)
        for name in ("aaa.bak", "account.json.bak", "zzz.log"):
            self.assertTrue((self.directory / name).is_file(), name)

    def test_a_symlink_is_reported_by_name_and_never_followed(self) -> None:
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "keep.txt").write_text("keep\n", encoding="utf-8")
        link = self.directory / "linked-notes"
        link.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(capture.Refused) as raised:
            self.update()
        message = str(raised.exception)
        self.assertIn("linked-notes", message)
        self.assertNotIn("keep.txt", message)
        self.assertTrue((outside / "keep.txt").is_file())
        self.assertTrue(link.is_symlink())

    def test_an_update_without_stray_files_still_replaces_the_fixture(self) -> None:
        self.update(LEDGER + 10)
        text = (self.directory / "fixture.toml").read_bytes().decode("utf-8")
        self.assertEqual(tomllib.loads(text)["ledger"], LEDGER + 10)
        self.assertEqual(
            sorted(entry.name for entry in self.directory.iterdir()),
            ["account.json", "fixture.toml"],
        )

    def test_main_reports_exit_two_naming_the_stray_file(self) -> None:
        (self.directory / "notes.txt").write_text("keep me\n", encoding="utf-8")
        self.fake.calls.clear()
        stderr = io.StringIO()
        with mock.patch.object(capture, "fetch", self.fake), redirect_stderr(stderr):
            code = capture.main(
                [
                    "--network",
                    "public",
                    "--account",
                    ACCOUNT_ID,
                    "--id",
                    FIXTURE_ID,
                    "--scenario",
                    "stray file test",
                    "--root",
                    str(self.root),
                    "--update",
                ]
            )
        self.assertEqual(code, 2)
        self.assertIn("capture refused", stderr.getvalue())
        self.assertIn("notes.txt", stderr.getvalue())
        self.assertEqual(self.fake.calls, [])


if __name__ == "__main__":
    unittest.main()
