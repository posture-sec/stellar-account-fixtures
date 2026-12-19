"""Capture defaults to the repository regardless of caller directory (#179)."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import capture

ROOT = Path(__file__).resolve().parents[1]
ARGS = ["--network", "public", "--account", "G", "--id", "sample", "--scenario", "test"]


class CaptureDefaultRootTest(unittest.TestCase):
    def test_default_is_repo_from_root_and_tools(self) -> None:
        for cwd in (ROOT, ROOT / "tools"):
            with self.subTest(cwd=cwd), contextlib.chdir(cwd):

                def observed(*args: object) -> Path:
                    self.assertEqual(args[4], ROOT)
                    return ROOT / "fixtures" / "sample"

                stdout = io.StringIO()
                with (
                    mock.patch.object(capture, "capture", side_effect=observed),
                    contextlib.redirect_stdout(stdout),
                ):
                    self.assertEqual(capture.main(ARGS), 0)
                self.assertEqual(stdout.getvalue(), "wrote fixtures/sample\n")

    def test_explicit_relative_override_resolves_from_caller(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
            expected = Path(tmp) / "custom"
            with (
                mock.patch.object(
                    capture, "capture", return_value=expected / "fixtures" / "sample"
                ) as call,
                contextlib.redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(capture.main([*ARGS, "--root", "custom"]), 0)
            self.assertEqual(call.call_args.args[4], expected)
