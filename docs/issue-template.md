# How to write a PI-1 task issue

Every issue in this organization follows PI-1, the organization's issue contract,
defined in `posture-sec/.github`'s `ISSUE_CONTRACT.md`. The repository's task form is
`.github/ISSUE_TEMPLATE/task.yml`. This page explains what each of the nine numbered
sections needs in this repository, and ends with a complete filled specimen.

## Ground rules

- Start with the marker line. It names this repository, the roadmap task id and the
  contract version: `<!-- posture-issue: stellar-account-fixtures/TASK-ID | contract: PI-1 | kind: task -->`.
- Keep the nine section headings in order. A heading never disappears; if a section has
  nothing to say, say why in one sentence.
- The roadmap row is the source of truth. Quote its `Done when` clause in section 2, and
  if the issue and the row disagree, fix the roadmap first in the same pull request.
- Do not use em dashes anywhere in the body. Use commas, colons or short sentences.
- Keep the body roughly between 2500 and 5000 characters.
- Every path cited in section 3 must exist today, unless it is marked as a new path.

## Section by section

### Marker line and intent quote

The first line after the marker is a one-sentence intent quote. It says what stops
being true, or what starts working, when the issue closes. Keep it concrete.

### 1. Why this exists

Two to five sentences on the problem as it exists outside the issue. Name the drift,
the missing shape, or the rule that found it. Say which consumer is misled and why the
work belongs here rather than in a consumer's own tests.

### 2. Done when

One checklist box per observable condition. Start with the conditions copied from the
roadmap row's `Done when` clause. Include a box for the roadmap update itself: task row
ticked, changelog row stamped from `date -u`, progress table regenerated with
`python3 scripts/roadmap_progress.py`, and `Last updated` refreshed. Name the source of
truth at the bottom, usually `ROADMAP.md` section 1 or section 4, task TASK-ID.

### 3. Where the work lands

List the paths that exist today, one line each on what changes there, plus any new file
with its intended path and why it is new. Use the tree at the time of writing. Do not
cite a line number here unless you have read that line.

### 4. Read before writing

Ordered, three to six items, each a document and a section, or a source line that
exists. Include the governing `SCHEMA.md` section, the rules table in `CONTRIBUTING.md`,
and the setup command. If a line number has moved, cite the function or heading name
as the stable reference.

### 5. Rules that bind this issue

Name the two to five rows from the rules table in `CONTRIBUTING.md` that this change
can break, each with the refusal that enforces it. Always include the rule against
weakening, skipping or deleting a check to make something pass. For a fixture row,
always include the rule that a fixture is written by `tools/capture.py` rather than by
hand.

### 6. How to prove it

A fenced block with the commands in the order to run them, starting with the focused
test command and then the repository checks. Separate the local half from the hosted
half. The local half is what a person at a desk produces, including the account id,
network and ledger for a capture. The hosted half names the workflow and job whose log
carries the rest, who can trigger it, and what to write if you cannot. The repository
commands are:

```bash
python3 validate.py
python3 -m unittest discover -s tests -t tests
python3 -m unittest test_validate.py
ruff check .
ruff format --check .
mypy validate.py tools/capture.py scripts/roadmap_progress.py scripts/sync_readme.py
python3 scripts/roadmap_progress.py --check ROADMAP.md
python3 scripts/sync_readme.py --check
```

### 7. Out of scope

Name the adjacent temptations the issue does not authorize. For a fixture row that
usually includes no hand-edited `account.json` and no synthetic stand-in for a shape a
search could still find. Name any files or scripts the change must not touch.

### 8. Handoff

State the branch to cut from `main` (`feat/<task-id>-<slug>` or the agreed wave branch),
the pull request template sections this issue fills, the protected paths involved and
who reviews them, and the three things a reviewer checks first. The pull request body
must carry `Closes #<issue-number>` so the issue closes when the pull request merges.

### 9. When to stop and ask

Name the blockers specific to this issue, such as a missing fixture or a contract
version bump. Then say how to ask: comment on the issue, name the rule or roadmap row
that blocks you, and stop rather than guessing.

## Filled specimen

The example below is a complete task issue for a documentation change. It follows the
nine sections, cites paths that exist, keeps local proof separate from hosted proof and
uses no em dashes.

```markdown
<!-- posture-issue: stellar-account-fixtures/3.6 | contract: PI-1 | kind: task -->

> Document the CI job step by step so a contributor can run the same checks locally.

## 1. Why this exists

The CI workflow lives in `.github/workflows/ci.yml`, but contributors rarely read YAML
comments. The order of the checks and the split between the Python 3.11 baseline and
the two-version test matrix are visible only to someone who opens the file. This page
should let a contributor reproduce the hosted checks at a desk.

## 2. Done when

- [ ] `docs/ci-pipeline.md` describes every step of the `ci / python` job.
- [ ] Each step is paired with its exact local command.
- [ ] The page explains why the corpus validator runs before the tests.
- [ ] `CONTRIBUTING.md` links to the page from its Checks section.
- [ ] `ROADMAP.md` task 3.6 is ticked in this pull request, with a changelog row
      stamped from `date -u`, the progress table regenerated and `Last updated`
      refreshed.

Source of truth: `ROADMAP.md` section 4, task 3.6. If this issue and that row
disagree, the row is right and this issue is stale.

## 3. Where the work lands

- `docs/ci-pipeline.md` (new): reference page for the CI pipeline and local commands.
- `CONTRIBUTING.md`: link to the new page in the Checks section.

## 4. Read before writing

1. `.github/workflows/ci.yml` for the job steps and the baseline conditions.
2. `CONTRIBUTING.md` Checks section for the existing local command list.
3. `README.md` Status section for the generated metrics table.
4. `scripts/sync_readme.py` `count_tests` for how test counts are derived.

## 5. Rules that bind this issue

- Never weaken, skip or delete a check or a test to make something pass.
- Documentation describes only checks and paths that exist in the tree.
- Keep claims sourced: name the workflow step or command behind each statement.
- No em dashes in documentation.

## 6. How to prove it

```bash
python3 validate.py
python3 -m unittest discover -s tests -t tests
python3 scripts/check_docs_links.py
ruff check .
ruff format --check .
python3 scripts/roadmap_progress.py --check ROADMAP.md
python3 scripts/sync_readme.py --check
```

Local half: paste the output of the commands above and confirm the new page renders.

Hosted half: the `ci / python` job runs these checks on a pull request; paste the run
id when it exists, or say that the proof is local only.

## 7. Out of scope

Changing workflow triggers, adding jobs or editing `.github/workflows/ci.yml`.

## 8. Handoff

Branch `feat/3.6-ci-pipeline` from `main`. The pull request body carries `Closes #131`
and checks the documentation and roadmap boxes. Reviewers check the step list against
the workflow file, the local commands against `CONTRIBUTING.md`, and the roadmap row.

## 9. When to stop and ask

Stop if the workflow gains a new job or a platform matrix change that this page does
not cover. Comment on the issue with the step name and wait for a decision.
```
