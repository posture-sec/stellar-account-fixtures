import importlib.util
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MOD_PATH = REPO / "scripts" / "sync_readme.py"


def load_module():
    spec = importlib.util.spec_from_file_location("sync_readme", MOD_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class TestDripsKeshOss(unittest.TestCase):
    def test_repo_root_boundary(self):
        m = load_module()
        self.assertEqual(m.REPO_ROOT, REPO)

    def test_fixtures_dir_boundary(self):
        m = load_module()
        self.assertEqual(m.FIXTURES_DIR, REPO / "fixtures")

    def test_readme_path_boundary(self):
        m = load_module()
        self.assertEqual(m.README_PATH, REPO / "README.md")

    def test_data_dir_boundary(self):
        m = load_module()
        self.assertEqual(m.DATA_DIR, REPO / "site" / "data")
