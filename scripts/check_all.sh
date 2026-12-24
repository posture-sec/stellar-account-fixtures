#!/bin/sh
set -eu
CDPATH='' cd "$(dirname "$0")/.."

run() {
    printf '\n> %s\n' "$*"
    "$@"
}

run python3 validate.py
run python3 -m unittest test_validate
run python3 -m unittest discover -s tests -t tests
run ruff check .
run ruff format --check .
run mypy
run mypy validate.py tools/capture.py scripts/roadmap_progress.py scripts/sync_readme.py
run python3 scripts/roadmap_progress.py --check ROADMAP.md
run python3 scripts/sync_readme.py --check
printf '\nAll local checks passed.\n'
