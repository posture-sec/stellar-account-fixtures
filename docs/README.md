# Documentation index

This index maps the long-form documentation in this repository. It lists only the files
present on the current branch. Link checking runs through
`scripts/check_docs_links.py`, so every relative link below resolves to a file in the
tree.

Use this page as a starting point, then open the guide for your role.

## Specifications and core contracts

These files define the corpus format, the validation contract and the project state.

- [SCHEMA.md](../SCHEMA.md): the fixture schema contract, including layout,
  `account.json`, `fixture.toml`, the shape vocabulary, root documents, versioning and
  what the schema does not do.
- [ROADMAP.md](../ROADMAP.md): tasks by phase, readiness gates G1 to G5, decisions and
  the changelog. This is the source of truth for task status.
- [README.md](../README.md): the repository tour, generated fixture table, coverage gaps
  and command overview.
- [SECURITY.md](../SECURITY.md): security scope, provenance limits and reporting.
- [fixtures/README.md](../fixtures/README.md): one-page index of fixtures, networks,
  ledgers and declared shape labels.

## Contributor workflows

These guides explain how to propose a change and how the repository checks it.

- [CONTRIBUTING.md](../CONTRIBUTING.md): the rule table, the contributor workflow and
  the required checks for a pull request.
- [WAVE_SUBMISSION.md](WAVE_SUBMISSION.md): the Drips Stellar Wave submission packet,
  project summary and maintainer runbook.
- [ci-pipeline.md](ci-pipeline.md): step-by-step walk through
  `.github/workflows/ci.yml`, with the local command for each hosted step.
- [contributing-checks.md](contributing-checks.md): mapping from local commands to CI
  workflows and jobs.
- [issue-template.md](issue-template.md): the PI-1 issue contract and a filled example.
- [labels.md](labels.md): allowed labels, path ownership, tiers and banned labels.
- [roadmap-progress.md](roadmap-progress.md): the `ROADMAP.md` task syntax, progress
  table generation and `--check` behaviour.
- [metrics-sync.md](metrics-sync.md): README metric markers, badge endpoints and
  `scripts/sync_readme.py`.
- [test-counts.md](test-counts.md): how the test count in the README and badge is
  derived.

## Consumer integration guides

These guides live under `docs/consumers/` and show another project how to use the
fixtures without changing them.

- [gauge.md](consumers/gauge.md): point Gauge rule tests at the corpus, select by shape
  label and keep expectations in Gauge.
- [airlock.md](consumers/airlock.md): pair Airlock detector triggers with a clean
  baseline fixture.
- [vendoring.md](consumers/vendoring.md): copy `account.json` together with
  `fixture.toml`, check the digest and carry provenance into test messages.
- [verify-digest.md](consumers/verify-digest.md): verify a fixture SHA-256 digest in
  Python and Go.
- [shape-to-rule.md](consumers/shape-to-rule.md): map the 24 shape labels to consumer
  rule categories and mark uncovered labels.
- [no-expectations.md](consumers/no-expectations.md): why the corpus carries objective
  chain data and no expected outcomes, severities or rule ids.

Consumer guides added by other pull requests join this list after they merge. If a guide
you expect is not linked here, it is not present on this branch yet.

## Specimen reference notes

The `corpus/` directory holds reference notes about the captured specimens and root
documents, separate from the contributor guides above.

- [corpus/README.md](../corpus/README.md): map of the reference notes.
- [choosing-a-fixture.md](../corpus/choosing-a-fixture.md): question-driven fixture
  selection.
- [shape-matrix.md](../corpus/shape-matrix.md): fixture by shape label matrix.
- [provenance.md](../corpus/provenance.md): capture origins and digests.
- [capture-log.md](../corpus/capture-log.md): captures ordered by UTC timestamp.
- [signers.md](../corpus/signers.md): signer structures and master key presence.
- [thresholds.md](../corpus/thresholds.md): threshold combinations.
- [data-entries.md](../corpus/data-entries.md): the coordinator data entry.
- [home-domains.md](../corpus/home-domains.md): home domain values and SEP-1 notes.
- [network-conformance.md](../corpus/network-conformance.md): network and root document
  conformance audit.
- [root-diff.md](../corpus/root-diff.md): public and testnet root document differences.
- [ledger-ages.md](../corpus/ledger-ages.md): specimen freshness against root heads.
- [balances.md](../corpus/balances.md), [balance-types.md](../corpus/balance-types.md),
  [field-coverage.md](../corpus/field-coverage.md),
  [account-links.md](../corpus/account-links.md),
  [label-reachability.md](../corpus/label-reachability.md) and
  [recapture-example.md](../corpus/recapture-example.md): supporting analyses.

## Markdown under `docs/` and static pages under `site/`

The two documentation surfaces have different jobs:

| Surface | Location | Format and purpose |
|---|---|---|
| Long-form Markdown | `docs/`, plus root files and `corpus/` | Read on GitHub and in a checkout. Holds contracts, workflows and integration guides. Relative links are checked by `scripts/check_docs_links.py`. |
| Static website | `site/` | Plain HTML, CSS and JavaScript published to GitHub Pages by `.github/workflows/pages.yml` with no build step. Provides the interactive specimen vault, browser filtering, shape cards, schema and capture pages. Internal site links are checked by `tests/test_site_link_check.py`, and site navigation is checked by `scripts/check_site_nav.py`. |

A Markdown guide under `docs/` does not become a website page automatically, and a page
under `site/` is not a substitute for a contract in `docs/` or a root file. When a guide
and the site describe the same feature, update both only when the change requires it,
and keep the contract in the Markdown source.

Static site pages:

- [site/index.html](../site/index.html): specimen vault overview.
- [site/shapes.html](../site/shapes.html): shape labels and cards.
- [site/schema.html](../site/schema.html): schema reference page.
- [site/capture.html](../site/capture.html): capture tool page.
- [site/consumers.html](../site/consumers.html): consumer overview and links to the
  Markdown guides.

## Starting points by role

- **Consumer integrating the fixtures:** start with
  [SCHEMA.md](../SCHEMA.md), then [vendoring.md](consumers/vendoring.md),
  [verify-digest.md](consumers/verify-digest.md) and the guide for your tool,
  [gauge.md](consumers/gauge.md) or [airlock.md](consumers/airlock.md).
- **Contributor adding or fixing a fixture:** read
  [CONTRIBUTING.md](../CONTRIBUTING.md), [SCHEMA.md](../SCHEMA.md),
  [fixtures/README.md](../fixtures/README.md) and
  [choosing-a-fixture.md](../corpus/choosing-a-fixture.md).
- **Contributor changing docs or tooling:** read
  [CONTRIBUTING.md](../CONTRIBUTING.md), [ci-pipeline.md](ci-pipeline.md),
  [contributing-checks.md](contributing-checks.md) and
  [roadmap-progress.md](roadmap-progress.md), then update [ROADMAP.md](../ROADMAP.md) in
  the same pull request.
- **Maintainer or reviewer:** start with the readiness gates and tasks in
  [ROADMAP.md](../ROADMAP.md), the issue contract in [issue-template.md](issue-template.md)
  and the label rules in [labels.md](labels.md).
- **Wave applicant:** read [WAVE_SUBMISSION.md](WAVE_SUBMISSION.md) and
  [CONTRIBUTING.md](../CONTRIBUTING.md) before choosing a task.

## Keeping this index current

Add a link here in the same pull request that adds, moves or removes a Markdown guide.
Do not link to a file that does not exist on the target branch, run
`python3 scripts/check_docs_links.py`, and update `tests/test_docs_link_check.py` when the
checked file count changes.
