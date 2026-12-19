"""Pin --root relative to a caller outside the repository (#178)."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RelativeRootTest(unittest.TestCase):
    def test_copied_corpus_from_another_working_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            corpus = Path(tmp) / "vendor"
            corpus.mkdir()
            for name in ("fixtures", "corpus"):
                shutil.copytree(ROOT / name, corpus / name)
            for relative, cwd in ((".", corpus), ("vendor", Path(tmp))):
                with self.subTest(relative=relative):
                    result = subprocess.run(
                        [sys.executable, str(ROOT / "validate.py"), "--root", relative],
                        cwd=cwd,
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, "validate: corpus agrees with itself\n")
                    self.assertEqual(result.stderr, "")
