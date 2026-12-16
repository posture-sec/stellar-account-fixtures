#!/usr/bin/env python3
"""Pin main boundary behaviour (issue #247)."""

from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

import scripts.sync_readme as sync_readme


class MainTest(unittest.TestCase):
    def run_main(self, argv: list[str], *, ok: bool = True) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(sys, "argv", ["sync_readme.py", *argv]),
            mock.patch.object(sync_readme, "sync", return_value=ok) as sync_mock,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            code = sync_readme.main()
        self.assertEqual(sync_mock.call_args.kwargs["check"], "--check" in argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_default_and_check_boundaries_return_zero_when_sync_succeeds(self) -> None:
        self.assertEqual(self.run_main([]), (0, "", ""))
        self.assertEqual(self.run_main(["--check"]), (0, "", ""))

    def test_failed_sync_returns_one_for_both_modes(self) -> None:
        self.assertEqual(self.run_main([], ok=False)[0], 1)
        self.assertEqual(self.run_main(["--check"], ok=False)[0], 1)

    def test_unknown_option_exits_two_and_help_exits_zero(self) -> None:
        with (
            mock.patch.object(sys, "argv", ["sync_readme.py", "--bogus"]),
            redirect_stderr(io.StringIO()),
            self.assertRaises(SystemExit) as caught,
        ):
            sync_readme.main()
        self.assertEqual(caught.exception.code, 2)
        with (
            mock.patch.object(sys, "argv", ["sync_readme.py", "--help"]),
            redirect_stdout(io.StringIO()),
            self.assertRaises(SystemExit) as caught_help,
        ):
            sync_readme.main()
        self.assertEqual(caught_help.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
