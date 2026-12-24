# Weekly posture watch capabilities and limits

This repository runs one scheduled workflow that reads a live Stellar account:
`.github/workflows/posture-watch.yml`. This guide documents what that workflow does,
what the pinned Gauge build can detect, what it cannot detect, what the `dry_run`
input changes, and how a contributor should triage findings posted to issue #29.

The watch is not static fixture validation, and it is not gate G5. `validate.py` checks
the files on disk. The watch reads one testnet account from Horizon and compares it with
the policy in `.posture/gauge.toml`.

## Workflow mechanics

The workflow is defined in `.github/workflows/posture-watch.yml`.

| Item | Current value |
|---|---|
| Trigger | `schedule` and `workflow_dispatch` only |
| Schedule | `41 6 * * 3`, which is Wednesday 06:41 UTC |
| Permissions | `contents: read`, `issues: write` |
| Concurrency | group `fixture-posture-watch`, `cancel-in-progress: false` |
| Action | `posture-sec/stellar-posture-watch@deaf7dcc482525c4583660643cf8251146afb466` |
| Gauge build | `gauge-ref: da656733fff839d5cf20f795460f4365a7254257` |
| Policy file | `.posture/gauge.toml` |
| Failure threshold | `fail-on: warn` |
| Build failure | `break-build: "false"` |
| Tracking issue | label `fixture-drift`, title `Fixture account drift` |
| No-change update | `update-on-no-change: "false"` |
| Dry run | `dry-run: ${{ inputs.dry_run || 'false' }}` |

On each run the workflow checks out this repository, then invokes the pinned composite
action. The action checks its inputs, checks out Gauge at the pinned commit, installs Go
from that checkout's `go.mod`, builds `stellar-gauge`, and runs:

```
stellar-gauge audit --config .posture/gauge.toml --format json --fail-on warn
```

The action renders a report body and a summary from Gauge's JSON report. It finds the
tracking issue by label and title, reading the previous state marker from the issue body
when one exists. When there is a new issue to open, or when the open finding list has
changed, it creates or updates issue #29 and posts a comment describing the change. When
the finding list is unchanged and `update-on-no-change` is off, it leaves the issue body
alone and reports `changed=false`. The workflow's final step prints one log line with
`gauge exited <code>, tracking issue <number>, changed=<value>` so a reader can see
which issue the write targeted.

The action treats a Gauge exit code of 2 (usage error) or 3 (account read failure) as a
hard workflow failure. Findings at `warn` or above set Gauge's exit code to 1, but
`break-build: "false"` means that finding does not turn the workflow red. The finding
belongs in issue #29; a red schedule should mean the read itself failed.

## The watched account and policy

`.posture/gauge.toml` declares one account:

| Field | Value |
|---|---|
| `network` | `testnet` |
| `endpoints` | `https://horizon-testnet.stellar.org` |
| `id` | `GCI76XDVHDGJMZGP5EWQYCZCYIBNBVABLPHWCKEZWJF2K4Z5SD74A4AV` |
| `name` | `testnet-multisig` |
| `role` | `other` |
| `expected_signers` | six entries: five keys at weight 1, and the account id at weight 0 |
| `expected_thresholds` | `low = 3`, `medium = 3`, `high = 3` |
| `expected_flags` | `auth_required`, `auth_revocable`, `auth_immutable`, `clawback` all `false` |
| `expect_locked` | `false` |

The account is the one in `fixtures/testnet-multisig/account.json`, captured at ledger
5535101 on 2026-11-03. Issue #29 is the baseline report opened on 2026-11-05 at ledger
5568533. The baseline body says that no findings were open across one account read, and
its account row shows six signers, thresholds 3/3/3, one balance, no flags set and no
home domain.

Only this one testnet account is in the policy. The other 14 fixtures, including the 12
public network fixtures and the other two testnet fixtures, are outside the watch.

## Three drift categories

The repository describes three drift categories for the watched account: an issuer flag
appearing, a home domain appearing, and the account ceasing to exist. The pinned Gauge
build does not handle all three in the same way, so each category needs a precise
statement.

### 1. Appearance of issuer flags

This is dynamically evaluated. `expected_flags` declares all four flags `false`. The
pinned Gauge build registers `flag-drift` and `flag-undeclared-clawback`. When a flag
changes from the declared value, `flag-drift` produces a `warn` finding. Because
`clawback` is declared `false`, a clawback change also reaches `flag-drift` instead of
`flag-undeclared-clawback`. This finding updates issue #29.

### 2. Appearance of a home domain

The project's prose lists a home domain appearing as a drift category, but the pinned
Gauge commit has no rule that evaluates `home_domain`. Its registered rules are only
`acct-missing`, `acct-network-mismatch`, `flag-drift` and `flag-undeclared-clawback`.
The action renders a `Home domain` column in the account table of a freshly rendered
report, but the action's change detection compares findings, not account table cells,
and `update-on-no-change` is off. A home-domain-only change therefore produces no
finding and does not by itself update issue #29. Do not rely on the scheduled watch to
alert on a home domain appearing. Treat it as a field shown in a rendered report, not as
an enforced check.

### 3. Account disappearance after an account merge

This is dynamically evaluated. When Horizon returns not found for the declared account,
the pinned Gauge build registers `acct-missing` at `high` severity. The message says the
account was not found on the endpoint and may never have been created or may have been
merged. The report marks the row `not found on this endpoint`, and issue #29 shows the
new finding. A merged account is the expected live cause for this capture.

## What signer and threshold changes do not trigger

Signer weights and threshold changes are not dynamically evaluated by the pinned Gauge
version. At `da656733fff839d5cf20f795460f4365a7254257`, the `internal/rules/signers.go`
and `internal/rules/thresholds.go` files contain no rule implementation, and the rule
registry has no signer rule and no threshold rule. Gauge's own roadmap records that
those rules wait behind its task 0.7. `.posture/gauge.toml` states the same limit.

A seventh signer, a changed signer weight, or a changed threshold triple produces no
finding from the watch today. The expected signer list and threshold triple remain in
`.posture/gauge.toml` so the policy is already written down when those rules land.

## Declared expectations that are shape-checked only

Gauge's policy loader validates the shape of account expectation fields while reading
the TOML. At the pinned commit, four accepted expectation fields have no rule that
evaluates them against the live account:

| Field | Shape checked | Evaluated against live state |
|---|---|---|
| `expected_signers` | Yes: key format, weight range, duplicates | No signer rule at the pinned commit |
| `expected_thresholds` | Yes: threshold range | No threshold rule at the pinned commit |
| `expect_locked` | Yes: boolean decoded by the policy loader | No rule at the pinned commit |
| `home_domain` | Yes: domain syntax when present | No rule at the pinned commit |

`.posture/gauge.toml` declares the first three and omits `home_domain`. Its
`expected_flags` field is the one expectation field that is evaluated, through
`flag-drift`. A malformed value in any shape-checked field fails the policy load before
any account is read. A valid value in one of the four fields above does not create a
finding when the live account disagrees.

## The `dry_run` input

`dry_run` is a boolean input on `workflow_dispatch`, defaulting to `false`. The workflow
passes it as `dry-run: ${{ inputs.dry_run || 'false' }}`. A scheduled run has no
`inputs` context, so that expression resolves to `false` and the schedule takes the
writing path.

A dry run does not skip the live read. The action still checks out and builds Gauge,
fetches the account from the configured endpoint, runs the audit, renders the issue
body, and computes the summary. `sync_issue.py write --dry-run` then prints what it
would open or update without calling the issue API to create or edit an issue or post a
comment. On a dry run with no existing issue, the `issue-number` output is empty. Use
`dry_run` to check a policy edit before it can file an issue, and read the job log for
the printed render and `sync_issue` lines. The report JSON stays in a temporary file on
the runner.

## Triage findings on issue #29

Issue #29 is a tracking issue maintained by the action, not a normal task issue. Do not
close it, and do not hand-edit its `<!-- posture-watch:state v1 ... -->` marker. The
marker carries the previous finding fingerprints that the next run compares against.

When a run reports a change:

1. Open the workflow run log and read the final line. It names the Gauge exit code, the
   tracking issue number and the `changed` value. A value of `changed=true` means the
   open finding list differs from the previous body; `changed=false` means the body was
   left alone.
2. Read the issue body header and the finding table. Check the run date and ledger, the
   rule id (`acct-missing`, `acct-network-mismatch`, `flag-drift` or
   `flag-undeclared-clawback`), the account id, the fingerprint, the severity and the
   message.
3. Confirm the finding against the live testnet account with a separate read-only
   Horizon request. Do not submit a transaction and do not change signing keys or
   account settings.
4. Compare the live read with the captured fixture in
   `fixtures/testnet-multisig/account.json` and its sidecar
   `fixtures/testnet-multisig/fixture.toml`. The sidecar records the capture ledger,
   time, URL and digest.
5. Decide what should change. If the capture no longer describes the live account,
   propose a re-capture in a pull request. Re-capture only through `tools/capture.py`
   with `--network testnet`, the declared account id, `--id testnet-multisig`, a new
   scenario sentence and `--update`; the tool writes both files and the new digest.
   Never edit `account.json` or `fixture.toml` by hand. If the live change is expected
   or accepted, record the explanation on issue #29 and update the policy in a separate
   pull request with its own review.
6. If the run failed outright because Gauge exited 2 or 3, read the log and the uploaded
   `gauge-diagnostics` artifact when present. A network or endpoint failure is a read
   failure, not a finding about the account.

A finding on issue #29 means the policy and the live account disagree at one ledger.
It does not mean the account is unsafe, and a clean issue does not prove that the
account is secure.

## Static fixture validation and live posture monitoring

| Concern | Static fixture validation | Live posture watch |
|---|---|---|
| Tool | `python3 validate.py` | `.github/workflows/posture-watch.yml` and Gauge |
| Input | Fixture directories, sidecars, root documents | Live testnet Horizon read and `.posture/gauge.toml` |
| Network access | None | Reads the configured Horizon endpoint |
| Scope | Every fixture in the corpus | One testnet account |
| Checks | Layout, sidecar keys, digest, derived shape labels, root documents, seed scan | Gauge rules registered at the pinned commit and the policy expectations those rules read |
| Proves | The files agree with their own provenance and schema | The live account agreed with the policy rules at one ledger when the run executed |
| Does not prove | Anything about the current live account | Fixture digests, corpus shape coverage, signer or threshold stability, or current safety |

A green `validate.py` run says nothing about whether `fixtures/testnet-multisig`
still matches testnet. A clean issue #29 says nothing about whether the fixture files
on disk still match their sidecars. They check different things, and neither is gate
G5. Gate G5 asks for an external consumer test suite that names at least two fixtures.

## Changing this setup

This guide documents the current workflow, policy and pinned commit. Changing the
schedule, permissions, action pin, Gauge pin, policy expectations or issue settings is a
separate pull request with review. It also needs a roadmap update and refreshed
evidence from a real run. Do not change live accounts, signing keys or the watch
configuration as part of a documentation change.
