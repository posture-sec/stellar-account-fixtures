# The CI pipeline

This page walks through `.github/workflows/ci.yml` step by step and pairs each hosted
step with the local command that runs the same check. It also explains why the steps
run in the order the workflow defines, and what a green run does and does not prove.

## Triggers and job shape

The workflow runs on every pull request and on every push to `main`. It has one job,
`checks`, published by the matrix as `ci / python (3.11)` and `ci / python (3.12)`. The job runs on `ubuntu-latest`
with a two-version matrix: Python `3.11` and `3.12`. Both matrix entries run the test
steps; corpus validation, lint, format and type checks run once on `3.11` as the primary
baseline to keep run times short.

The workflow token has `contents: read` and nothing else.

## Steps in order

### 1. Checkout and Python setup

`actions/checkout` and `actions/setup-python` are pinned by commit SHA, with the release
tag they resolve from in a comment. Setup selects `matrix.python-version`.

Local equivalent: clone the repository and create a virtual environment with the same
interpreter version.

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install the dev tools

The workflow runs `python -m pip install --quiet -r requirements-dev.txt`. The two dev
tools, `ruff` and `mypy`, are pinned in that file so the hosted run uses the same
versions as a local checkout.

Local equivalent:

```bash
python -m pip install --quiet -r requirements-dev.txt
```

### 3. Corpus against its own sidecars

On Python 3.11 the workflow runs `python validate.py`. This checks every fixture sidecar
against the bytes beside it, checks the root documents and their provenance sidecars,
and reports any problem on stderr with a non-zero exit.

Local equivalent:

```bash
python3 validate.py
```

### 4. Tests

The workflow runs both unittest suites on both Python versions and names each suite
explicitly:

```bash
python -m unittest test_validate
python -m unittest discover -s tests -t tests
```

The suites are named because default discovery from the repository root skips a
directory that is not a package. Naming both suites here means a new test tree cannot
be silently omitted from CI. The test count is not written into the workflow, and it is
not written into the README prose either; `scripts/sync_readme.py` derives it from the
same two suites. See [test counts](test-counts.md).

Local equivalent:

```bash
python3 -m unittest test_validate
python3 -m unittest discover -s tests -t tests
```

### 5. Lint

On Python 3.11 the workflow runs `ruff check .`.

Local equivalent:

```bash
ruff check .
```

### 6. Format

On Python 3.11 the workflow runs `ruff format --check .`.

Local equivalent:

```bash
ruff format --check .
```

### 7. Types

On Python 3.11 the workflow runs `mypy`. The target list lives in `pyproject.toml`.

Local equivalent:

```bash
mypy
```

## Why the steps run in this order

The corpus validator runs first, before any test, because a sidecar that no longer
describes its capture is the failure this repository exists to catch. When the corpus
itself is broken, that failure should be the first line of the log, not something a
unit test happens to trip over later. It also runs only once, on the baseline
interpreter, because the validator is the product and the second interpreter is there
to keep the test suite honest across versions.

The test suites run next. They cover the validator, the capture tool, the manifest, the
documentation checks and the roadmap gate scripts. Lint, format and type checks run
last because they are fast feedback on code style and typing rather than on whether the
corpus is true. Keeping them once on 3.11 avoids repeating the same answer for every
matrix entry.

## What a green run proves, and what it does not

A green `ci / python` run proves that on the runner for each matrix version:
`validate.py` exits 0 on the checked-out corpus, both unittest suites pass, and on 3.11
the ruff lint, ruff format and mypy checks are clean.

A green run does not prove:

- that the checks are required. Branch protection comes from the repository ruleset and
  the separate `roadmap-check / gate` workflow, not from this workflow. A workflow can
  be green on a pull request that the ruleset would still refuse to merge.
- that a capture still describes the live chain. The corpus is a point-in-time read;
  `.github/workflows/posture-watch.yml` is the scheduled job that watches the testnet
  multisig account and reports drift.
- that the documentation links resolve on their own. The docs link checks and other
  repository gates live in the unittest suites; this page describes the `ci / python`
  job only.
- anything about hosted state beyond the commit that ran. Re-run the workflow after a
  new push rather than quoting an earlier run.
