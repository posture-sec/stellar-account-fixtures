# README metrics sync

`README.md` contains generated blocks and the repository publishes Shields.io badge
endpoints under `site/data/`. Both are written by `scripts/sync_readme.py`. Editing a
count in `README.md` by hand makes it disagree with the tree, and
`python3 scripts/sync_readme.py --check` exits 1.

This page explains the marker contract, the generated content, the badge files and how
to fix a stale sync.

## Marker contract

`scripts/sync_readme.py` defines four marker pairs:

| Marker pair | File | Generated content |
|---|---|---|
| `<!-- METRICS:START -->` / `<!-- METRICS:END -->` | `README.md` | The status metrics table. |
| `<!-- ACCOUNTS:START -->` / `<!-- ACCOUNTS:END -->` | `README.md` | The fixture table, one row per fixture, sorted by id. |
| `<!-- SHAPE-GAPS:START -->` / `<!-- SHAPE-GAPS:END -->` | `README.md` | The uncovered shape-label list. |
| No markers | `site/data/badge-fixtures.json`, `badge-tests.json`, `badge-status.json` | Badge JSON, rewritten on every sync. |

The script replaces the text between the metrics markers and between the accounts
markers independently. The shape-gap markers must appear exactly once in `README.md`;
zero or more than one copy prints an error on stderr and makes the run fail. Text outside
the markers is left unchanged.

## Inputs the script counts

`count_fixtures()` counts directories under `fixtures/` that contain both `account.json`
and `fixture.toml`, so a half-written fixture does not inflate the count.

`count_networks()` reads `network` from each `fixture.toml` and returns the public and
testnet counts that appear in the `Verified Captures` row.

`count_tests()` loads `test_validate.py` from the repository root, counts its test cases
with `unittest.defaultTestLoader`, then discovers `tests/test_*.py` under `tests/` with
`unittest.TestLoader().discover`. It raises `RuntimeError` if discovery records any
import errors, so a broken test module fails the sync instead of quietly lowering the
count. The two suites are the same ones CI runs:

```bash
python3 -m unittest test_validate
python3 -m unittest discover -s tests -t tests
```

The total is the sum of both counts. See
[`docs/test-counts.md`](test-counts.md) for more on the suites.

## The metrics table

The table inside the `METRICS` markers has four indicator rows:

| Indicator | Value | Source |
|---|---|---|
| Verified Captures | `<fixtures> accounts` with the mainnet and testnet split | `fixtures/` |
| Test Suite | `<tests> passing` | `python -m unittest` |
| Integrity Assurance | `SHA-256 sidecars verified` | `validate.py` |
| Safety Invariant | `Zero secret keys (S...)` | Validator enforced |

The first two rows are computed on every run. The last two rows are fixed statements
about what `validate.py` enforces. The README prose does not repeat a static test count;
read the generated table or run the discovery commands to see the current number.

The accounts table is rendered from the `id` and `scenario` fields in each
`fixture.toml`, sorted by fixture id. Pipes in a scenario are escaped so the markdown
table stays well formed. The shape-gap block compares the vocabulary in `SCHEMA.md`
Section 5 with the union of `shape` labels in all fixture sidecars.

## Badge endpoints

A sync writes three Shields.io endpoint JSON files under `site/data/`:

| File | Label | Message | Color |
|---|---|---|---|
| `badge-fixtures.json` | `fixtures` | `<fixtures> verified` | `06b6d4` |
| `badge-tests.json` | `tests` | `<tests> passed` | `38bdf8` |
| `badge-status.json` | `corpus` | `active` | `10b981` |

Each file is written as `json.dumps(data, indent=2, sort_keys=True)` plus a trailing
newline. The object has four keys: `schemaVersion` (currently `1`), `label`, `message`
and `color`. The README header links the tests and fixtures badges to the published
endpoints under `https://posture-sec.github.io/stellar-account-fixtures/data/`.

A missing badge file counts as stale. The sync creates the directory and writes the
file. A badge file that exists with different content is also stale.

## Regenerating

From the repository root:

```bash
python3 scripts/sync_readme.py
```

The command rewrites the marked blocks in `README.md` and all three badge files. It
exits 0 on success and prints nothing.

## `--check` mode

CI runs the check from the `roadmap-check / gate` workflow:

```bash
python3 scripts/sync_readme.py --check
```

| Exit code | Meaning |
|---|---|
| 0 | `README.md` and every badge file match computed metrics. Nothing is written. |
| 1 | At least one target is stale or a shape-gap marker pair is missing or duplicated. The script writes nothing and prints `sync_readme: README metrics, accounts table, shape gap list, or badge data are stale. Run: python3 scripts/sync_readme.py` on stderr. |

`--check` never modifies files. Without `--check` the same comparison runs, but stale
files are rewritten.

## Troubleshooting a stale check

1. Run `python3 scripts/sync_readme.py --check` and read the stderr message.
2. Run `python3 scripts/sync_readme.py` to regenerate the README block and badge files.
3. Run `git diff README.md site/data/` and check that only the expected counts moved.
4. Commit the regenerated files with the change that caused the drift.

Common causes:

- A test was added, removed or renamed and the badge and table still show the old count.
- A fixture directory was added or removed without a sync.
- `scenario` text changed in a sidecar, which changes the accounts table.
- `shape` labels changed, or `SCHEMA.md` Section 5 changed, which changes the gap list.
- A test module under `tests/` fails to import, which makes the sync raise instead of
  printing a lower count. Fix the import error first.

## Related files

- `scripts/sync_readme.py` holds the renderers and the check.
- `README.md` holds the marker blocks.
- `site/data/badge-fixtures.json`, `site/data/badge-tests.json` and
  `site/data/badge-status.json` are the badge endpoints.
- `docs/contributing-checks.md` maps this check to its CI workflow step.
- [`docs/roadmap-progress.md`](roadmap-progress.md) covers the sibling roadmap table.
