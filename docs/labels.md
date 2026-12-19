# Issue labels and complexity tiers

Every issue in this repository carries labels that say what kind of work it is, which
part of the repository it touches and how large it is. This page lists the allowed
labels, maps each `area:` label to filesystem paths, explains the complexity tiers and
lists the labels that are not allowed.

The rules come from `CONTRIBUTING.md` and the issue forms in `.github/ISSUE_TEMPLATE/`.
When this page and a form disagree, the form is the source of truth and this page is
updated in the same pull request.

## Allowed labels

### Type labels

Exactly one `type:` label belongs on every issue.

| Label | Applied by | Meaning |
|---|---|---|
| `type: task` | `task.yml` | Work from a `ROADMAP.md` row. The issue body quotes the row and the row is the source of truth. |
| `type: fixture` | `fixture-request.yml` | The corpus lacks a shape label a consumer needs, and a real account or a documented search is the subject. |
| `type: bug` | `bug.yml` | The validator, the capture tool or a check does not behave as documented. |

Gate issues are issues about a readiness gate such as G2 or G5. They carry `type: task`
and put `kind: gate` in the PI-1 marker line rather than in a label. A gate closes when
the observation behind it changes, not with a code diff.

### Area labels

An issue carries the `area:` labels for the parts of the tree it touches. An issue that
spans two areas carries two labels rather than picking one. The four allowed areas are:

| Label | Owned paths | What belongs there |
|---|---|---|
| `area: fixtures` | `fixtures/**`, `corpus/capture-log.md` | Fixture directories (`account.json` and `fixture.toml`), the fixture index in `fixtures/README.md`, and the capture log. Adding, re-capturing or removing a fixture. |
| `area: schema` | `SCHEMA.md`, `validate.py`, `corpus/root-*.json`, `corpus/root-*.toml`, `corpus/shape-matrix.md`, `corpus/provenance.md` | The fixture format contract, the validator, the network root documents and their provenance sidecars, and reference pages derived from schema rules. |
| `area: tools` | `tools/**`, `scripts/**`, `.github/workflows/**`, `.github/scripts/**`, `docs/**` | `tools/capture.py`, `tools/manifest.py`, the `scripts/` gate and sync scripts, workflows, and contributor or tooling documentation pages. |
| `area: consumers` | `README.md`, `site/**`, `corpus/*.md` (consumer guides), `tests/test_consumer_contract.py` | The README contract, the published site, fixture selection guides reachable by outside consumers, and consumer-facing tests. |

The boundaries follow the directory layout in `README.md` and Section 1 of `SCHEMA.md`:

```text
fixtures/<fixture-id>/account.json   area: fixtures
fixtures/<fixture-id>/fixture.toml   area: fixtures
corpus/root-<network>.json           area: schema
corpus/root-<network>.toml           area: schema
tools/capture.py                     area: tools
tools/manifest.py                    area: tools
scripts/roadmap_progress.py          area: tools
scripts/sync_readme.py               area: tools
.github/workflows/ci.yml             area: tools
docs/*.md                            area: tools or area: schema by subject
README.md                            area: consumers
site/**                              area: consumers
```

A reference page under `docs/` that documents schema rules or labels, such as this page,
takes `area: schema` when its subject is the fixture contract and `area: tools` when its
subject is tooling such as the roadmap or metrics scripts. Do not invent a fifth `area:`
label.

### Complexity labels

Exactly one `complexity:` label belongs on every issue. The tier sets the expected size
of the work and the point value used by contributor programs.

| Label | Time estimate | Points | Typical work |
|---|---|---|---|
| `complexity: trivial` | Under a couple of hours | 100 | Add or correct a documentation page, pin one small check, fix a narrow message or script detail. |
| `complexity: medium` | About half a day | 150 | Add a fixture path or validator rule with tests, write a guide that needs cross-checking against code and CI, or change one script with edge-case coverage. |
| `complexity: high` | One day or more | 200 | Cover several shapes or modules, change a format contract across validator, tool and docs, or build a new gate or consumer integration. |

The time estimate is the guide. If an issue is close to a boundary, choose the tier that
matches the larger part of the work and say why in the issue body.

### Program and triage labels

| Label | Applied by | Meaning |
|---|---|---|
| `Stellar Wave` | Maintainers and the Wave bot | The work is shaped for a contributor outside this organization. It describes the shape of the task, not a promise of a reward. |
| `needs triage` | `bug.yml` and `fixture-request.yml` | The issue has not been reviewed yet. Maintainers remove it once the issue is classified. |
| `fixture-drift` | `.github/workflows/posture-watch.yml` | The scheduled watch action found drift on the tracked testnet account behind issue #29. Contributors do not apply this label. |

`Stellar Wave` does not replace any `type:`, `area:` or `complexity:` label. An issue
carries all of them.

## Banned labels

These labels are not allowed on issues in this repository:

- `invalid`, `wontfix`, `duplicate`, `stale` and other verdict labels that close a
  discussion without a roadmap decision. A declined task or gate is recorded as a
  written decision in `ROADMAP.md`, and the issue body records why.
- Labels that carry an external program marker, a reward claim or a payout promise, such
  as `bounty`, `hacktoberfest` or `paid`. `Stellar Wave` is the only program label for
  this repository and it is governed by the maintainers and the Wave bot.
- Any `area:`, `type:` or `complexity:` value outside the lists above. A new area
  prefix is a taxonomy change and needs a maintainer decision in `ROADMAP.md` first.

The policy on these labels is zero tolerance. Issue validation in automated tooling
rejects an issue that carries a banned label, and a pull request that adds a new label
outside this taxonomy fails review. Do not introduce a synonym by hand in the issue body
or in a comment.

## Choosing labels for a new issue

1. Pick one `type:` label. Use `type: task` when a roadmap row exists or is added in the
   pull request.
2. Pick every `area:` label for the paths the work touches.
3. Pick one `complexity:` label from the time estimate and point table.
4. Add `Stellar Wave` only when the work is portable to a contributor outside the
   organization.
5. Leave `needs triage` to the form. Do not add `fixture-drift`; the watch workflow owns
   it.

## Related files

- `CONTRIBUTING.md` defines the issue contract and the area and complexity labels.
- `.github/ISSUE_TEMPLATE/task.yml`, `.github/ISSUE_TEMPLATE/fixture-request.yml` and
  `.github/ISSUE_TEMPLATE/bug.yml` apply the type labels and describe the bodies.
- `SCHEMA.md` Section 1 defines the directory layout behind the area mapping.
- [`docs/issue-template.md`](issue-template.md) walks through the PI-1 issue body.
