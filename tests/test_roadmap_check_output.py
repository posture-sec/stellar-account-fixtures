"""A stale roadmap produces one actionable stderr diagnostic (#181)."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "roadmap_progress.py"


class RoadmapCheckOutputTest(unittest.TestCase):
    def test_stale_failure_then_silent_current_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ROADMAP.md"
            path.write_text(
                "### Phase 2: Coverage\n- [x] **2.1** Test.\n"
                "<!-- PROGRESS:START -->\nstale\n<!-- PROGRESS:END -->\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--check", str(path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertEqual(
                result.stderr,
                f"roadmap_progress: {path} disagrees with its own task lines; "
                "run scripts/roadmap_progress.py without --check\n",
            )
            subprocess.run([sys.executable, str(SCRIPT), str(path)], check=True)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--check", str(path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
