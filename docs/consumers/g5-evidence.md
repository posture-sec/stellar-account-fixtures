# Gate G5 evidence checklist

Readiness gate G5 is defined in `ROADMAP.md` section 3:

> **G5** At least one consumer (Gauge or Airlock) uses two or more fixtures in its own
> test suite and says which ones in that repository. **Issue:** #6.

G5 stays open until an external consumer repository names at least two fixtures from this
corpus in its own test suite, and a reviewer can verify that claim from that repository.
This guide gives the evidence a pull request must include before it ticks G5. It does not
supply evidence by itself, and reading this guide does not satisfy G5.

The gate and its tracking issue #6 are the source of truth. If this guide disagrees with
`ROADMAP.md` section 3 or issue #6, the roadmap row is right and this guide is stale.

## What counts as qualifying evidence

A qualifying claim has all of these properties:

- The consumer is an external repository, such as Gauge or Airlock. Tests in this
  repository do not count as a consumer.
- The consumer's own test suite reads two or more distinct fixtures from this corpus.
  Reading one fixture is a file access, not evidence that the corpus is consumed.
- The consumer names the fixtures it reads in its own repository, not only in this
  repository or in a pull request description here.
- The fixtures are pinned by content, for example by checking `sha256` from the sidecar
  or from `tools/manifest.py`, so a changed fixture fails the test.
- Tests run offline. A consumer test must not fetch the corpus over the network at test
  time. Vendoring or a local checkout is covered in [vendoring.md](vendoring.md) and
  [verify-digest.md](verify-digest.md).
- The claim names the consumer commit, the fixture paths, the test file, the test
  functions, a reproducible command and real terminal output showing the test run pass.

A fixture is never edited to satisfy a consumer. If the consumer needs a missing shape,
that is a separate capture task in this repository.

## Evidence checklist

Use this checklist for a G5 pull request. Every item must be present and verifiable.

- [ ] **Consumer repository name and URL.** Full repository name in `owner/name` form
      and a public URL, for example `https://github.com/<owner>/<repo>`.
- [ ] **Relevant consumer commit or revision.** A full commit SHA in the consumer
      repository, or an immutable revision, that contains the tests and fixture reads.
      A branch name alone is not sufficient.
- [ ] **At least two exact fixture paths.** Both fixture ids and the file paths the
      consumer tests read, for example the fixture directory plus `account.json` and
      `fixture.toml`. Name two or more distinct fixtures.
- [ ] **Consumer test file location.** The path inside the consumer repository for each
      test file that reads the fixtures.
- [ ] **Test function names.** The exact test function or test case names that read the
      fixtures, for example `TestRuleMultisigCustody` and `TestRuleIssuerAuthRequired`.
      Names must exist at the cited consumer commit.
- [ ] **Reproducible execution command.** The exact command a reviewer can run from a
      clean checkout of the consumer at the cited commit, with any required setup step.
- [ ] **Actual terminal output.** Real output from that command showing the named tests
      passing and, where the test suite prints them, the fixture ids or digests it read.
      Do not paste invented output or trim away failures.
- [ ] **Evidence links.** A link to the consumer repository tree or test file at the
      cited commit, and a link to the consumer's CI run when available.
- [ ] **Environment prerequisites.** Language runtime version, installed dependencies,
      whether the corpus is vendored or expected at a local path, and any environment
      variable such as `ACCOUNT_FIXTURES` that the consumer tests require. Tests must
      not require network access.
- [ ] **Attribution of work.** The consumer pull request and any review or acceptance
      status are linked. A contributor can open a consumer pull request but cannot claim
      it was accepted until its maintainers accept it.

## Reusable evidence submission template

Copy this template into a pull request or issue comment. Replace every placeholder. Do
not tick the checklist in this file; use it to build the real submission.

````markdown
## Gate G5 evidence

- Consumer repository: `<owner>/<repo>` (`https://github.com/<owner>/<repo>`)
- Consumer commit: `<full 40-character commit sha>`
- Corpus commit or release used: `<full commit sha in this repository>`
- Corpus access method: vendored directory | local checkout (see D-03)
- Prerequisites: `<runtime version and dependency install command>`
- Execution directory: `<directory inside the consumer checkout>`

### Fixtures read

| Fixture id | Exact path in consumer | Files read | Pinning check |
|---|---|---|---|
| `<fixture-one>` | `<path/to/fixture-one>` | `account.json`, `fixture.toml` | `<sha256 comparison or manifest check>` |
| `<fixture-two>` | `<path/to/fixture-two>` | `account.json`, `fixture.toml` | `<sha256 comparison or manifest check>` |

### Test files and test functions

- File: `<path/to/test_file>`
  - Test: `<test function name>`, reads `<fixture-one>`
  - Test: `<test function name>`, reads `<fixture-two>`

### Reproduction command

```bash
<setup command>
<test command>
```

### Terminal output

```text
<paste the real command output here, including the pass summary and any printed fixture ids or digests>
```

### Evidence links

- Consumer test file at the cited commit: `<commit-pinned URL>`
- Consumer pull request or change: `<URL>`
- Consumer CI run: `<URL or "not available">`
- This repository's manifest or fixture sidecars used for pinning: `<commit-pinned URL or commit sha>`

### Statement

The consumer repository above names and reads the two fixtures listed here in its own
test suite at the cited commit. The output above is from a real run of the command on
that commit. Gate G5 is proposed to be ticked with `<owner>/<repo>` named as the
consumer.
````

## Illustrative example versus real evidence

The block below is an illustrative example of the template's shape only. It uses
placeholder values and made-up output. It is not evidence, it does not name a real
consumer, and it must never be copied into a G5 claim.

````markdown
## Gate G5 evidence

- Consumer repository: `example-org/example-consumer` (`https://github.com/example-org/example-consumer`)
- Consumer commit: `0000000000000000000000000000000000000000`
- Corpus commit or release used: `1111111111111111111111111111111111111111`
- Corpus access method: vendored directory at `testdata/stellar-account-fixtures`
- Prerequisites: Go 1.23 or newer; no network access required
- Execution directory: repository root

### Fixtures read

| Fixture id | Exact path in consumer | Files read | Pinning check |
|---|---|---|---|
| `multisig-custody` | `testdata/stellar-account-fixtures/multisig-custody` | `account.json`, `fixture.toml` | SHA-256 checked against sidecar `sha256` |
| `default-plain` | `testdata/stellar-account-fixtures/default-plain` | `account.json`, `fixture.toml` | SHA-256 checked against sidecar `sha256` |

### Test files and test functions

- File: `internal/rules/example_test.go`
  - Test: `TestExampleMultisigInput`, reads `multisig-custody`
  - Test: `TestExampleBaselineInput`, reads `default-plain`

### Reproduction command

```bash
go test ./internal/rules -run 'TestExample(MultisigInput|BaselineInput)' -v
```

### Terminal output

```text
=== RUN   TestExampleMultisigInput
--- PASS: TestExampleMultisigInput (0.00s)
=== RUN   TestExampleBaselineInput
--- PASS: TestExampleBaselineInput (0.00s)
PASS
ok  	example-org/example-consumer/internal/rules	0.012s
```

### Evidence links

- Consumer test file at the cited commit: `https://github.com/example-org/example-consumer/blob/0000000000000000000000000000000000000000/internal/rules/example_test.go`
- Consumer pull request or change: `https://github.com/example-org/example-consumer/pull/1`
- Consumer CI run: `not available`
- This repository's manifest or fixture sidecars used for pinning: `1111111111111111111111111111111111111111`

### Statement

This is an illustrative placeholder, not submitted evidence. Replace every value before
using the template for a real G5 claim.
````

Real evidence differs from this example in every field: it names a real consumer
repository and real commit, cites files that exist in that repository, uses test names
that exist at that commit, and pastes output from a command that was actually run.

## How maintainers independently reproduce the evidence

A reviewer should be able to verify the claim without trusting the submission text:

1. Open the consumer repository URL and confirm it is an external repository, not a
   directory in this corpus.
2. Check out or browse the consumer at the cited full commit SHA. Confirm the SHA exists
   and is reachable.
3. Open each cited test file at that commit. Confirm every named test function exists
   and reads the named fixture path rather than an inline or synthetic account.
4. Confirm at least two distinct fixture ids from this corpus are named and read. Check
   that the fixture files in the consumer match the corpus at the cited corpus commit,
   for example by comparing the `sha256` sidecar value with `python3 tools/manifest.py`
   output at that commit or with a checked-out fixture.
5. Confirm the test suite does not fetch the corpus over the network at test time and
   that any vendored or local path prerequisite is stated.
6. Run the exact reproduction command from a clean checkout of the consumer at the cited
   commit, with network disabled when practical, and compare the observed result with the
   pasted terminal output.
7. Open the evidence and CI links when present. Confirm any CI job is from the same
   consumer repository and commit.
8. If the consumer change is still an open pull request, say so. Do not treat an
   unmerged proposal as an accepted consumer until the consumer's own maintainers accept
   it.

Only after these checks may a G5 pull request tick the gate. The tick belongs in the pull
request that lands the consumer-side evidence, with the consumer repository named in
`ROADMAP.md`, the README consumer section updated, and issue #6 recording which rows
closed the gate. Ticking G5 because this checklist exists would be false evidence; this
checklist only records the requirements.

## Current status

No qualifying external consumer evidence is recorded in this guide. Gate G5 remains
open in `ROADMAP.md` section 3 and issue #6. This repository's own tests, the weekly
posture watch and the consumer example guides do not satisfy G5 on their own. See
[README.md](../../README.md#status-and-licence) for the current consumer status and
[CONTRIBUTING.md](../../CONTRIBUTING.md) for the pull request rules.
