#!/usr/bin/env python3
"""Pin the repository-relative prefix on root document problems (issue #207).

Fixture problems use `fixtures/<name>: <message>`, root document problems use
`corpus/root-<network>.json: <message>`, and root sidecar problems use
`corpus/root-<network>.toml: <message>`. All three prefixes resolve from the
repository root, keep the network name in root problems, and remain sorted in
CLI output.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import validate  # noqa: E402


class ValidateRootPrefixTest(unittest.TestCase):
    networks = ("public", "testnet")

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(REPO_ROOT / "fixtures", self.root / "fixtures")
        shutil.copytree(REPO_ROOT / "corpus", self.root / "corpus")

    def _write_root(self, network: str, payload: bytes) -> Path:
        root_path = self.root / "corpus" / f"root-{network}.json"
        root_path.write_bytes(payload)
        sidecar = root_path.with_suffix(".toml")
        digest = hashlib.sha256(payload).hexdigest()
        text = sidecar.read_text(encoding="utf-8")
        sidecar.write_text(
            re.sub(r'^sha256 = ".*"$', f'sha256 = "{digest}"', text, count=1, flags=re.MULTILINE),
            encoding="utf-8",
        )
        return root_path

    def test_shipped_corpus_has_no_root_problems(self) -> None:
        problems, _ = validate.validate(REPO_ROOT)
        self.assertEqual(problems, [])

    def test_bad_passphrase_root_prefix_resolves_from_repo_root(self) -> None:
        for network in self.networks:
            with self.subTest(network=network):
                # A root document ends with a newline; the bad passphrase is the only
                # problem this case is about, so the payload carries the newline.
                bad_payload = (
                    json.dumps({"network_passphrase": "wrong passphrase"}) + "\n"
                ).encode("utf-8")
                self._write_root(network, bad_payload)

                problems, _ = validate.validate(self.root)
                self.assertEqual(len(problems), 1, problems)
                prefix, message = problems[0].split(": ", 1)
                expected_prefix = f"corpus/root-{network}.json"
                self.assertEqual(prefix, expected_prefix)
                self.assertTrue((self.root / prefix).is_file())
                self.assertIn(network, message)

                # Restore clean copy for the next subtest.
                shutil.copy2(
                    REPO_ROOT / "corpus" / f"root-{network}.json",
                    self.root / "corpus" / f"root-{network}.json",
                )
                shutil.copy2(
                    REPO_ROOT / "corpus" / f"root-{network}.toml",
                    self.root / "corpus" / f"root-{network}.toml",
                )

    def test_root_sidecar_problem_prefix_resolves_from_repo_root(self) -> None:
        sidecar = self.root / "corpus" / "root-public.toml"
        text = sidecar.read_text(encoding="utf-8")
        sidecar.write_text(
            re.sub(r'^sha256 = ".*"$', f'sha256 = "{"0" * 64}"', text, count=1, flags=re.MULTILINE),
            encoding="utf-8",
        )
        problems, _ = validate.validate(self.root)
        self.assertEqual(len(problems), 1, problems)
        prefix, _ = problems[0].split(": ", 1)
        self.assertEqual(prefix, "corpus/root-public.toml")
        self.assertTrue((self.root / prefix).is_file())

    def test_missing_root_problem_uses_repo_relative_prefix(self) -> None:
        (self.root / "corpus" / "root-testnet.json").unlink()
        problems, _ = validate.validate(self.root)
        self.assertEqual(
            problems,
            [f"corpus/root-testnet.json: {validate.MISSING_ROOT}"],
        )

    def test_mixed_fixture_and_root_problems_are_sorted_and_repo_relative(self) -> None:
        # Trigger one fixture problem and one root problem together.
        (self.root / "fixtures" / "default-plain" / "extra.txt").write_text("x\n", encoding="utf-8")
        self._write_root("public", b"{}\n")

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = validate.main(["--root", str(self.root)])

        self.assertEqual(code, 1)
        lines = [
            line for line in stderr.getvalue().splitlines() if not line.startswith("validate: ")
        ]
        self.assertEqual(len(lines), 2, lines)
        self.assertEqual(lines, sorted(lines))
        prefixes = [line.split(": ", 1)[0] for line in lines]
        self.assertEqual(prefixes, ["corpus/root-public.json", "fixtures/default-plain"])
        for prefix in prefixes:
            self.assertTrue((self.root / prefix).exists(), prefix)


if __name__ == "__main__":
    unittest.main()
