# Roadmap progress tooling

`ROADMAP.md` carries a progress table between two HTML comment markers. The table is
derived data: `scripts/roadmap_progress.py` reads the phase headings, the task lines and
the gate lines, then renders the table. A row edited by hand disagrees with the task
lines and fails the `roadmap-check / gate` workflow.

This page explains what the script parses, how to regenerate the table, what `--check`
does, and what a correct pull request diff looks like.

## What the script reads

The script is standard library Python 3.11+ and imports nothing outside the standard
library. It reads `ROADMAP.md` as text and matches these patterns:

| Pattern | Regex | Meaning |
|---|---|---|
| Phase heading | `^### Phase (\d+): (.+)$` | Starts a new phase bucket. A phase heading needs at least one task line under it. |
| Task line | `^- \[([ x~])\] \*\*(\d+\.\d+)\*\*` | A phase task. `x` counts as done; a space or `~` counts as not done. |
| Gate line | `^- \[([ x~])\] \*\*(G\d+)\*\*` | A readiness gate. Gates are counted in the separate `Gates` row. |
| Progress block | `<!-- PROGRESS:START -->` and `<!-- PROGRESS:END -->` | The markers around the generated table. Both must exist exactly once. |

Task matching strips leading whitespace from the line before it applies the regex. The
phase heading match is applied to the raw line, so a `### Phase N:` heading must start at
column one. A checkbox of `~` is a half-landed task and counts exactly like an empty box.
The gate row is labelled `G1 to G<count>` when gate lines exist.

Phase titles lose a trailing parenthetical, so `### Phase 0: Ground truth (blocks
everything)` renders as `Ground truth`. Phase 9 is the backlog and sits outside the
readiness total: phases 0 through 8 are summed into the `All phases` row, and phase 9 is
listed after the other phase rows. A phase with no task lines, a file with no phase
headings, and a file with no `PROGRESS` markers are all refusals with exit code 1 and a
message on stderr rather than a traceback.

Progress percentages round `done / total * 100` to a whole number, and a row with a zero
denominator renders `0%` rather than crashing.

## Regenerating the table

From the repository root, with Python 3.11 or newer:

```bash
python3 scripts/roadmap_progress.py
```

With no path argument the script uses the `ROADMAP.md` beside the repository root, not
the current working directory. You can name another file:

```bash
python3 scripts/roadmap_progress.py path/to/ROADMAP.md
```

The run replaces only the text between `<!-- PROGRESS:START -->` and
`<!-- PROGRESS:END -->`. It exits 0 and prints nothing on success.

## `--check` mode

`roadmap-check / gate` runs the script with `--check` so CI never writes to the tree:

```bash
python3 scripts/roadmap_progress.py --check ROADMAP.md
```

Exit codes:

| Exit code | Meaning |
|---|---|
| 0 | The committed table equals the table rendered from the current task lines. Nothing is written. |
| 1 | The committed table disagrees with the task lines. The script prints `roadmap_progress: ROADMAP.md disagrees with its own task lines; run scripts/roadmap_progress.py without --check` on stderr and writes nothing. |
| 1 (other) | The file has no `PROGRESS` markers, has no phase heading, or has a phase heading with no tasks. The message names the problem. |
| 2 | The path is a directory or does not exist. The script prints one line naming the path and exits 2, matching the convention `validate.py` uses for a missing corpus. |

`--check` compares the full file text with the regenerated text, not only the table. A
missing newline or an extra blank line around the markers also fails the check.

## Resolving a `--check` failure

1. Run `python3 scripts/roadmap_progress.py --check ROADMAP.md` and read the stderr line.
2. Run `python3 scripts/roadmap_progress.py` to rewrite the block.
3. Inspect `git diff ROADMAP.md` and confirm the change matches your task edit.
4. Stage both the task edit and the regenerated table in the same commit.

Do not edit a percentage, a done count or a total by hand. If the regenerated table does
not show the change you expected, check that the task line starts with `- [x] **N.M**`
and sits under a `### Phase N:` heading.

## Expected diff

A pull request that ticks task 2.84 changes three things in `ROADMAP.md`: the `Last
updated` line, the task line, and the regenerated table. The diff looks like this:

```diff
-Last updated: 2026-12-19T17:40Z (merge upstream and retain all corpus fixes)
+Last updated: 2026-12-19T18:30Z (document the roadmap progress tooling)

-- [ ] **2.84** Document the roadmap progress tooling in `docs/roadmap-progress.md`. **Issue:** #123.
+- [x] **2.84** Document the roadmap progress tooling in `docs/roadmap-progress.md`. **Issue:** #123. (done 2026-12-19 18:30: added the guide and regenerated the table.)

 | Phase | Name | Done | Total | Progress |
 |---|---|---|---|---|
-| 2 | Coverage | 81 | 83 | 98% |
+| 2 | Coverage | 85 | 87 | 98% |
-| **All phases** | **Readiness total** | **106** | **109** | **97%** |
+| **All phases** | **Readiness total** | **110** | **113** | **97%** |
```

The exact numbers depend on the current roadmap. The shape of the diff is the rule: the
table changes only in rows whose counts moved, and it changes in the same commit as the
task line.

A docs-only or tooling pull request that adds no task still updates `Last updated` and
adds a changelog row, as section 0 of `ROADMAP.md` requires. A pull request that changes
another file must touch `ROADMAP.md` or `scripts/check_roadmap_touched.sh` refuses it.

## Related files

- `ROADMAP.md` section 0 states the update rule.
- `docs/contributing-checks.md` maps this check to its CI workflow step.
- `scripts/roadmap_progress.py` holds the parser and renderer.
- `scripts/sync_readme.py` regenerates the README tables; see
  [`docs/metrics-sync.md`](metrics-sync.md).
