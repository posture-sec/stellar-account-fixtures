# Mapping shape labels to consumer rules

This guide maps each of the 24 shape labels in [SCHEMA.md](../../SCHEMA.md) section 5 to the
kinds of consumer rules or rule categories it can help exercise.

Shape labels describe account state. They are not canonical rule IDs for Gauge or
Airlock. This repository stores objective chain data and does not hold rule catalogs,
severities, or expectations. Gauge and Airlock own their own rule catalogs. The mapping
below is interpretive guidance.

## How to read this guide

- **Rule-falsifying** means a label can provide an input that makes a consumer rule
  pass or fail.
- **Metadata** means a label describes an account field that a rule may read, but it
  does not by itself state a configuration problem.
- Labels in mutually exclusive groups are listed together.
- Six labels have no captured specimen yet. They are marked `uncovered`.

## Rule-falsifying labels

### Signer structure

- `no_signers`: the `signers` list is empty or absent. Exercises rules that require at
  least one signer or that handle an account with no signers.
- `single_signer`: exactly one signer. Exercises single-signer account rules.
- `multi_signer`: two or more signers. Exercises multi-signer and signer-count rules.
- `master_is_signer`: a signer key equals `account_id`. Exercises rules that distinguish
  master key presence from control.
- `master_absent`: no signer key equals `account_id`. `uncovered`. Exercises
  revoked-master-key rules.

### Thresholds

- `thresholds_zero`: all three thresholds are 0. Exercises rules for unconfigured
  accounts.
- `thresholds_nonzero`: at least one threshold is nonzero. Exercises rules for
  configured accounts.

### Authorization flags

- `auth_required`: `flags.auth_required` is true. Exercises issuer authorization rules.
- `auth_revocable`: `flags.auth_revocable` is true. `uncovered`.
- `auth_immutable`: `flags.auth_immutable` is true. `uncovered`.
- `auth_clawback_enabled`: `flags.auth_clawback_enabled` is true. `uncovered`.

### Sponsorship

- `sponsored`: `num_sponsored` is greater than 0. Exercises rules that read sponsored
  entry counts.
- `not_sponsored`: `num_sponsored` is 0. Exercises rules for accounts with no sponsored
  entries.
- `sponsoring`: `num_sponsoring` is greater than 0. Exercises rules that read sponsoring
  counts.
- `not_sponsoring`: `num_sponsoring` is 0. Exercises rules for accounts that sponsor no
  entries.

### Balances

- `no_balances`: `balances` is empty. `uncovered`. Horizon does not return this for a
  live account.
- `many_balances`: `balances` has 10 or more entries. Exercises rules that handle large
  balance lists.

## Metadata labels

### Home domain

- `no_home_domain`: `home_domain` is absent or null.
- `blank_home_domain`: `home_domain` is a string that trims to empty.
- `has_home_domain`: `home_domain` is a non-blank string.

These labels support home domain parsing, trimming, and discovery rules.

### Inflation destination

- `has_inflation`: `inflation_destination` is set.
- `no_inflation`: `inflation_destination` is absent or null.

These labels support inflation destination handling rules.

### Data entries

- `has_data`: the `data` object is non-empty.
- `no_data`: the `data` object is empty or absent.

These labels support data entry parsing and empty-data handling rules.

## All 24 labels

| Label | Category | Captured specimen | Typical rule exercise |
|---|---|---|---|
| `no_signers` | Rule-falsifying: signers | No | Empty signer handling |
| `single_signer` | Rule-falsifying: signers | Yes | Single-signer account rules |
| `multi_signer` | Rule-falsifying: signers | Yes | Multi-signer account rules |
| `master_is_signer` | Rule-falsifying: signers | Yes | Master key presence rules |
| `master_absent` | Rule-falsifying: signers | No | Revoked master key rules |
| `thresholds_zero` | Rule-falsifying: thresholds | Yes | Unconfigured account rules |
| `thresholds_nonzero` | Rule-falsifying: thresholds | Yes | Configured account rules |
| `auth_required` | Rule-falsifying: authorization flags | Yes | Issuer authorization rules |
| `auth_revocable` | Rule-falsifying: authorization flags | No | Revocable authorization rules |
| `auth_immutable` | Rule-falsifying: authorization flags | No | Immutable authorization rules |
| `auth_clawback_enabled` | Rule-falsifying: authorization flags | No | Clawback authorization rules |
| `sponsored` | Rule-falsifying: sponsorship | Yes | Sponsored entry rules |
| `not_sponsored` | Rule-falsifying: sponsorship | Yes | Non-sponsored account rules |
| `sponsoring` | Rule-falsifying: sponsorship | Yes | Sponsoring count rules |
| `not_sponsoring` | Rule-falsifying: sponsorship | Yes | Non-sponsoring account rules |
| `no_balances` | Rule-falsifying: balances | No | Empty balance list handling |
| `many_balances` | Rule-falsifying: balances | Yes | Large balance list handling |
| `no_home_domain` | Metadata: home domain | Yes | Missing home domain handling |
| `blank_home_domain` | Metadata: home domain | Yes | Blank home domain handling |
| `has_home_domain` | Metadata: home domain | Yes | Home domain discovery rules |
| `has_inflation` | Metadata: inflation destination | Yes | Inflation destination handling |
| `no_inflation` | Metadata: inflation destination | Yes | Missing inflation destination handling |
| `has_data` | Metadata: data entries | Yes | Data entry parsing rules |
| `no_data` | Metadata: data entries | Yes | Empty data handling |

## Mutually exclusive groups

- `no_signers`, `single_signer`, and `multi_signer`
- `master_is_signer` and `master_absent`
- `thresholds_zero` and `thresholds_nonzero`
- `no_home_domain`, `blank_home_domain`, and `has_home_domain`
- `has_inflation` and `no_inflation`
- `has_data` and `no_data`
- `sponsored` and `not_sponsored`
- `sponsoring` and `not_sponsoring`

`no_balances` and `many_balances` are not a simple pair. An account can have between
1 and 9 balances and carry neither label.

## Labels without captured specimens

These six labels have no captured specimen in the current corpus:

- `auth_clawback_enabled`
- `auth_immutable`
- `auth_revocable`
- `master_absent`
- `no_balances`
- `no_signers`

`no_balances` cannot be captured from a live network. Stellar protocol reserve
requirements mean every account ledger entry holds at least its native balance, so
Horizon does not return an empty `balances` list for an existing account. A synthetic
fixture remains possible if the maintainers choose to record that decision.

## Consumer guidance

- Select fixtures with subset matching, such as `WANT <= set(sidecar["shape"])`.
- A shape label is an input description, not a verdict.
- Gauge and Airlock define their own rules, severities, and expectations.
- If a rule needs a label that is marked `uncovered`, check the coverage gaps in
  [README.md](../../README.md) before writing the test.

## See also

- [SCHEMA.md](../../SCHEMA.md) section 5, the shape vocabulary.
- [SCHEMA.md](../../SCHEMA.md) section 8, what the corpus does not do.
- [site/consumers.html](../../site/consumers.html) selecting by shape.
- [site/shapes.html](../../site/shapes.html) shape label matrix.
