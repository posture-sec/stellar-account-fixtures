#!/usr/bin/env python3
"""Pin the --fixtures-dir flag in tools/manifest.py (issue #176).

``build_manifest()`` already accepts a directory, but the CLI ignored it: ``main()`` called
``parse_args()`` with no options, so a consumer could not point the manifest at a vendored
copy without importing the module. This suite pins the flag, the unchanged default and the
missing-directory refusal.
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

ACCOUNT = b'{"account_id": "G"}\n'
SHA = hashlib.sha256(ACCOUNT).hexdigest()


class ManifestDirFlagTest(unittest.TestCase):
    def setUp(self) -> None:
        stage = tempfile.TemporaryDirectory(prefix="manifest-dir-flag-")
        self.addCleanup(stage.cleanup)
        self.fixtures = Path(stage.name)

    def complete(self, name: str) -> None:
        directory = self.fixtures / name
        directory.mkdir()
        (directory / "account.json").write_bytes(ACCOUNT)
        (directory / "fixture.toml").write_bytes(
            (
                f'id = "{name}"\n'
                'account_id = "G"\n'
                'network = "public"\n'
                "ledger = 7\n"
                f'sha256 = "{SHA}"\n'
            ).encode()
        )

    def run_main(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(sys, "argv", argv),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            code = manifest.main()
        return code, out.getvalue(), err.getvalue()

    def serialized(self, directory: Path) -> str:
        lines = [
            json.dumps(record, sort_keys=True) + "\n"
            for record in manifest.build_manifest(directory)
        ]
        return "".join(lines)

    def test_flag_reads_the_given_directory(self) -> None:
        self.complete("vendored")

        code, out, err = self.run_main(["manifest.py", "--fixtures-dir", str(self.fixtures)])

        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, self.serialized(self.fixtures))

    def test_default_reads_the_checkout_fixtures_dir(self) -> None:
        self.complete("defaulted")
        with mock.patch.object(manifest, "FIXTURES_DIR", self.fixtures):
            code, out, err = self.run_main(["manifest.py"])

        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, self.serialized(self.fixtures))

    def test_missing_directory_prints_one_line_and_exits_nonzero(self) -> None:
        absent = self.fixtures / "absent"

        code, out, err = self.run_main(["manifest.py", "--fixtures-dir", str(absent)])

        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertEqual(err, f"manifest: no fixtures directory at {absent}\n")

    def test_zero_em_dashes(self) -> None:
        content = Path(__file__).read_text(encoding="utf-8")
        self.assertNotIn("\u2014", content)


if __name__ == "__main__":
    unittest.main()
