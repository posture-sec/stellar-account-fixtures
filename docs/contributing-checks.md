# Contributor checks

This page pairs every local check in the `Checks` block of `CONTRIBUTING.md` with the CI
step that enforces it. The commands below match the steps in
`.github/workflows/ci.yml` and `.github/workflows/roadmap-check.yml`. If the two drift,
the workflow files are the source of truth and this page and `CONTRIBUTING.md` are
updated in the same pull request.

## Command to CI mapping

| Local command | CI workflow | Job | Step |
|---|---|---|---|
| `python3 validate.py` | `ci.yml` | `ci / python` | Corpus against its own sidecars (Python 3.11 only) |
| `python3 -m unittest test_validate` | `ci.yml` | `ci / python` | Tests (Python 3.11 and 3.12) |
| `python3 -m unittest discover -s tests -t tests` | `ci.yml` | `ci / python` | Tests (Python 3.11 and 3.12) |
| `ruff check .` | `ci.yml` | `ci / python` | Lint (Python 3.11 only) |
| `ruff format --check .` | `ci.yml` | `ci / python` | Format (Python 3.11 only) |
| `mypy` | `ci.yml` | `ci / python` | Types (Python 3.11 only) |
| `scripts/check_roadmap_touched.sh origin/main` | `roadmap-check.yml` | `roadmap-check / gate` | ROADMAP.md touched in the same change |
| `python3 scripts/roadmap_progress.py --check ROADMAP.md` | `roadmap-check.yml` | `roadmap-check / gate` | Progress table agrees with the task lines |
| `python3 scripts/sync_readme.py --check` | `roadmap-check.yml` | `roadmap-check / gate` | README metrics and badge endpoints are synchronized |

The recommended local sequence is:

```bash
python3 validate.py
python3 -m unittest test_validate
python3 -m unittest discover -s tests -t tests
ruff check . && ruff format --check .
mypy
scripts/check_roadmap_touched.sh origin/main
python3 scripts/roadmap_progress.py --check ROADMAP.md
python3 scripts/sync_readme.py --check
```

The combined `ruff check . && ruff format --check .` line is the local form of the two
separate lint and format steps. `mypy` with no arguments reads its target list from
`pyproject.toml`, which is the same list CI checks.

## What each command checks

### `python3 validate.py`

Validates the whole corpus: every fixture layout, every sidecar key and value, the
`sha256` of `account.json`, derived shape labels against declared labels, the root
documents and their provenance, and the secret-key scan. It exits 0 with
`validate: corpus agrees with itself` on stdout, 1 when a problem is found, and 2 when
the corpus directory cannot be read. The workflow runs it before any test because a
sidecar that no longer describes its capture is the failure this repository exists to
catch.

### `python3 -m unittest test_validate`

Runs the root suite covering the validator, the capture tool and the shipped corpus. Both
Python 3.11 and 3.12 run this step.

### `python3 -m unittest discover -s tests -t tests`

Runs the supporting suites under `tests/`, including the documentation checks, the
roadmap gate script tests and the capture boundary tests. Both suites are named
explicitly in CI because default discovery from the repository root skips a directory
that is not a package.

### `ruff check .`

Runs the lint rules configured in `pyproject.toml`. `ruff` is pinned in
`requirements-dev.txt` so a local run uses the same version as CI.

### `ruff format --check .`

Fails when a Python file would be reformatted. Run `ruff format .` to fix it.

### `mypy`

Type-checks the files listed under `[tool.mypy] files` in `pyproject.toml`. The list
includes `validate.py`, `tools/capture.py`, `scripts/check_docs_links.py`,
`test_validate.py` and selected test modules.

### `scripts/check_roadmap_touched.sh origin/main`

Fails when a pull request changes any file and does not also change `ROADMAP.md`. It
also refuses a roadmap edit that leaves `Last updated` unchanged or removes the date
line. CI passes the pull request base branch instead of `origin/main`:

```bash
scripts/check_roadmap_touched.sh "origin/${GITHUB_BASE_REF}"
```

On a push event CI uses the commit before the push instead, because `GITHUB_BASE_REF` is empty there.

Fetch the base branch first if `origin/main` is not present in your clone.

### `python3 scripts/roadmap_progress.py --check ROADMAP.md`

Fails when the progress table between the `PROGRESS` markers differs from the table
rendered from the task and gate lines. Fix it with
`python3 scripts/roadmap_progress.py`. See
[`docs/roadmap-progress.md`](roadmap-progress.md) for the parser rules and exit codes.

### `python3 scripts/sync_readme.py --check`

Fails when the README metrics table, accounts table, shape-gap list or the three badge
files under `site/data/` are stale, or when the shape-gap markers are missing or
duplicated. Fix it with `python3 scripts/sync_readme.py`. See
[`docs/metrics-sync.md`](metrics-sync.md) for inputs, badge formats and troubleshooting.

## Documentation link check

`python3 scripts/check_docs_links.py` checks relative markdown links and heading anchors
across `README.md`, `CONTRIBUTING.md`, `SCHEMA.md` and `docs/`. It is run by the test
suite, so it is covered by the unittest steps above rather than by a separate workflow
step. Run it directly after editing documentation:

```bash
python3 scripts/check_docs_links.py
```

## Exit codes and CI result

A green `ci / python` run on both 3.11 and 3.12 means the corpus validates, both suites
pass, and lint, format and types are clean on 3.11. A green `roadmap-check / gate` means
`ROADMAP.md` was touched and is current, the progress table matches the task lines, and
the README metrics and badges are synchronized. Both checks are required on `main`.

A local run proves only that the commands passed in that checkout. The hosted run is the
record for the pull request. See [`docs/ci-pipeline.md`](ci-pipeline.md) for the full step
order and what a green run does and does not prove.
