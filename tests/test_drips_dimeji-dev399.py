import importlib.util
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MOD_PATH = REPO / "scripts" / "roadmap_progress.py"


def load_module():
    spec = importlib.util.spec_from_file_location("roadmap_progress", MOD_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class TestDripsdimejiDev399(unittest.TestCase):
    def test_render_boundary_empty_rows(self):
        rp = load_module()
        readiness = rp.Count(key="sum", name="sum", done=0, total=0)
        out = rp.render([], readiness)
        self.assertIn("0%", out)

    def test_replace_block_boundary(self):
        rp = load_module()
        text = "head" + rp.START + "\nold\n" + rp.END + "tail"
        result = rp.replace_block(text, "new")
        self.assertEqual(result, "head" + rp.START + "\nnew\n" + rp.END + "tail")

    def test_counts_boundary_missing_markers(self):
        rp = load_module()
        with self.assertRaises(SystemExit):
            rp.counts("no markers here")
