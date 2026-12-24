#!/usr/bin/env python3
"""``scripts/sync_readme.py`` refuses a sidecar it cannot parse (issue #198).

``generate_accounts_table`` and ``count_networks`` used to swallow every exception from
``tomllib.load``. A broken sidecar then published a fixture row with an empty scenario and
left the fixture out of the network split, while ``--check`` reported the README as
current. These tests break one sidecar in a temporary copy, never in the checkout, and pin
the refusal: the file named on stderr in one line, no traceback, exit status 2, no blank
row, and nothing written.
"""

from __future__ import annotations

import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from scripts import sync_readme  # noqa: E402

BROKEN = "default-plain"
PREFIX = f"fixtures/{BROKEN}/fixture.toml: sidecar is not valid TOML: "


def break_sidecar(fixtures: Path) -> None:
    sidecar = fixtures / BROKEN / "fixture.toml"
    sidecar.write_bytes(sidecar.read_bytes() + b'scenario = "never closed\n')


class BrokenSidecarFunctions(unittest.TestCase):
    def setUp(self) -> None:
        stage = tempfile.TemporaryDirectory(prefix="sync-readme-broken-")
        self.addCleanup(stage.cleanup)
        self.tmp = Path(stage.name)
        self.fixtures = self.tmp / "fixtures"
        shutil.copytree(REPO_ROOT / "fixtures", self.fixtures)
        self.readme = self.tmp / "README.md"
        shutil.copyfile(REPO_ROOT / "README.md", self.readme)
        self.data_dir = self.tmp / "site" / "data"
        shutil.copytree(REPO_ROOT / "site" / "data", self.data_dir)
        for patcher in (
            mock.patch.object(sync_readme, "FIXTURES_DIR", self.fixtures),
            mock.patch.object(sync_readme, "README_PATH", self.readme),
            mock.patch.object(sync_readme, "DATA_DIR", self.data_dir),
            mock.patch.object(sync_readme, "count_tests", return_value=7),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def snapshot(self) -> dict[str, bytes]:
        return {
            str(p.relative_to(self.tmp)): p.read_bytes()
            for p in sorted(self.tmp.rglob("*"))
            if p.is_file()
        }

    def test_a_healthy_copy_renders_the_same_table_as_the_checkout(self) -> None:
        with mock.patch.object(sync_readme, "FIXTURES_DIR", REPO_ROOT / "fixtures"):
            shipped = sync_readme.generate_accounts_table()
        self.assertEqual(sync_readme.generate_accounts_table(), shipped)
        self.assertNotIn("|  |", shipped)

    def test_the_accounts_table_refuses_instead_of_writing_a_blank_row(self) -> None:
        break_sidecar(self.fixtures)
        with self.assertRaises(sync_readme.UnreadableSidecar) as caught:
            sync_readme.generate_accounts_table()
        self.assertTrue(str(caught.exception).startswith(PREFIX), caught.exception)

    def test_the_network_split_refuses_instead_of_dropping_the_fixture(self) -> None:
        break_sidecar(self.fixtures)
        with self.assertRaises(sync_readme.UnreadableSidecar) as caught:
            sync_readme.count_networks()
        self.assertTrue(str(caught.exception).startswith(PREFIX), caught.exception)

    def test_a_sidecar_that_is_not_utf8_is_named_too(self) -> None:
        (self.fixtures / BROKEN / "fixture.toml").write_bytes(b'id = "\xff"\n')
        with self.assertRaises(sync_readme.UnreadableSidecar) as caught:
            sync_readme.count_networks()
        self.assertIn(f"fixtures/{BROKEN}/fixture.toml: ", str(caught.exception))

    def test_sync_writes_nothing_in_either_mode(self) -> None:
        break_sidecar(self.fixtures)
        before = self.snapshot()
        for check in (True, False):
            with (
                self.subTest(check=check),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(sync_readme.UnreadableSidecar),
            ):
                sync_readme.sync(check=check)
            self.assertEqual(self.snapshot(), before)

    def test_a_broken_sidecar_without_its_account_file_still_stops_before_writing(self) -> None:
        break_sidecar(self.fixtures)
        (self.fixtures / BROKEN / "account.json").unlink()
        before = self.snapshot()
        with self.assertRaises(sync_readme.UnreadableSidecar):
            sync_readme.sync(check=False)
        self.assertEqual(self.snapshot(), before)


class BrokenSidecarCommandLine(unittest.TestCase):
    """The script as a subprocess over a temporary copy of the files it reads."""

    def setUp(self) -> None:
        stage = tempfile.TemporaryDirectory(prefix="sync-readme-broken-cli-")
        self.addCleanup(stage.cleanup)
        self.tmp = Path(stage.name)
        (self.tmp / "scripts").mkdir()
        shutil.copyfile(REPO_ROOT / "scripts" / "sync_readme.py", self.tmp / "scripts" / "x.py")
        for name in ("README.md", "SCHEMA.md"):
            shutil.copyfile(REPO_ROOT / name, self.tmp / name)
        shutil.copytree(REPO_ROOT / "fixtures", self.tmp / "fixtures")
        shutil.copytree(REPO_ROOT / "site" / "data", self.tmp / "site" / "data")
        break_sidecar(self.tmp / "fixtures")

    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(self.tmp / "scripts" / "x.py"), *args],
            capture_output=True,
            text=True,
            cwd=self.tmp,
            check=False,
        )

    def test_check_and_write_both_exit_two_with_one_line_and_no_traceback(self) -> None:
        readme = (self.tmp / "README.md").read_bytes()
        for args in (("--check",), ()):
            with self.subTest(args=args):
                result = self.run_script(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, "")
                lines = result.stderr.splitlines()
                self.assertEqual(len(lines), 1, result.stderr)
                self.assertTrue(lines[0].startswith(f"sync_readme: {PREFIX}"), lines[0])
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual((self.tmp / "README.md").read_bytes(), readme)


if __name__ == "__main__":
    unittest.main()
