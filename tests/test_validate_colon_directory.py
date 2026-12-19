"""Directory comparison never parses the human problem label (#188)."""

import validate
from test_validate import Scratch


class ColonDirectoryTest(Scratch):
    def test_colon_directory_has_only_the_kebab_case_problem(self) -> None:
        fixture = self.fixtures["plain"]
        directory = self.root / "fixtures" / "a:b"
        fixture.body.parent.rename(directory)
        sidecar = directory / "fixture.toml"
        sidecar.write_text(sidecar.read_text().replace('id = "plain"', 'id = "a:b"'))
        corpus = validate.Corpus(self.root)
        validate.validate_fixture(corpus, directory, {})
        self.assertEqual(corpus.problems, ["fixtures/a:b: id 'a:b' is not kebab-case"])

    def test_mismatch_diagnostic_is_unchanged(self) -> None:
        fixture = self.fixtures["plain"]
        directory = fixture.body.parent
        sidecar = directory / "fixture.toml"
        sidecar.write_text(sidecar.read_text().replace('id = "plain"', 'id = "other"'))
        corpus = validate.Corpus(self.root)
        validate.validate_fixture(corpus, directory, {})
        self.assertEqual(
            corpus.problems, ["fixtures/plain: id 'other' does not match its directory name"]
        )
