# Test counts

Test counts in this repository are derived, not typed. The same two unittest suites
that CI runs are the single source of truth for every count shown in the README and the
Shields.io test badge.

## The two suites

1. `test_validate.py` at the repository root. It holds the corpus and capture-path
   tests. `scripts/sync_readme.py` loads it as a module with
   `unittest.defaultTestLoader.loadTestsFromModule(test_validate)` and counts its test
   cases.
2. `tests/` discovered with `pattern="test_*.py"` from the `tests` directory, with
   `top_level_dir` set to the same directory. This covers the supporting tests,
   including the roadmap gate scripts, documentation checks and fixture notes.
   `scripts/sync_readme.py` uses `unittest.TestLoader().discover(...)` and raises
   `RuntimeError` if the loader recorded any import errors, so a broken test module
   fails the sync instead of quietly reducing the count.

The total is the sum of the two counts. The discovery rules mirror the commands run
locally and in CI:

```bash
python3 -m unittest test_validate
python3 -m unittest discover -s tests -t tests
```

Only `tests/test_*.py` is discovered by default. A module whose filename does not match
that pattern, for example a name with a hyphen, is not part of the count unless a test
imports it explicitly. Keep new test modules under `tests/` named `test_<name>.py` so
discovery includes them.

## Where the count is written

Running `python3 scripts/sync_readme.py` does three things with the derived count:

1. Writes the `Test Suite` row in the marked metrics table in `README.md`.
2. Writes the test badge JSON under `site/data/`.
3. Leaves everything else in the README untouched.

The README prose does not repeat static counts. To see the current number, read the
generated Status table in [`README.md`](../README.md#status) or run the discovery
commands above.

## Keeping it in sync

After adding, removing or renaming tests, run:

```bash
python3 scripts/sync_readme.py
```

CI does not need a separate test run to verify prose counts. The repository checks use
`python3 scripts/sync_readme.py --check`, which exits 1 when the generated table or
badge data no longer matches what discovery would produce, and the existing unit tests
cover the watch and gate behavior. If `--check` reports stale data, run the sync
command and commit the regenerated files with the test change.

## What this page does not claim

The derived count is the number of test cases unittest discovers in the two named
suites on the interpreter that runs the sync. It is not a coverage percentage and does
not say which Python versions were exercised. CI runs both suites on Python 3.11 and
3.12 as described in [the CI pipeline](ci-pipeline.md).
