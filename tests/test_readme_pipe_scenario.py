"""Account scenarios remain inside one Markdown table cell (#187)."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import sync_readme


class PipeScenarioTest(unittest.TestCase):
    def test_pipe_is_escaped_and_rows_stay_sorted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, scenario in (("z-last", "plain"), ("a-first", "treasury | reserve")):
                directory = root / name
                directory.mkdir()
                (directory / "account.json").write_text("{}", encoding="utf-8")
                (directory / "fixture.toml").write_text(
                    f'id = "{name}"\nscenario = "{scenario}"\n', encoding="utf-8"
                )
            with patch.object(sync_readme, "FIXTURES_DIR", root):
                table = sync_readme.generate_accounts_table()
            self.assertIn(r"| `a-first` | treasury \| reserve |", table)
            self.assertLess(table.index("a-first"), table.index("z-last"))
