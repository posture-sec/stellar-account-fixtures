# Testing a Gauge rule against the corpus

[Gauge](https://github.com/posture-sec/guage) reads a real Stellar account and evaluates
rules against it. This guide shows a Gauge rule test that loads its input from this corpus
instead of carrying a hand-written account, picks that input by shape label rather than by
guessing, and keeps every expectation on Gauge's side.

## The one rule this guide follows

**The corpus supplies input. Gauge supplies the judgement.** Nothing in this repository says
whether an account is well configured: no expectations, no severities, no rule ids
([SCHEMA.md section 8](../../SCHEMA.md#8-what-this-schema-does-not-do)). A rule test reads a
fixture, runs the rule, and asserts what *the rule* should conclude. That assertion lives in
Gauge's test suite, and it is written by the rule's author.

So a test may read `fixture.toml` to choose its input and to label its failure messages. It
must never read a sidecar field as the expected answer: `shape` says what the account *is*
(for example `multi_signer`), not what a rule *should say* about it.

## Load the fixture

Vendor `account.json` together with `fixture.toml` (see [vendoring.md](vendoring.md)) and read
both. The loader below is the one from that guide, trimmed to what a rule test needs; it
checks the digest so an edited copy fails loudly instead of testing the wrong bytes.

```python
import hashlib
import json
import os
import tomllib
from pathlib import Path

CORPUS = Path(os.environ.get("ACCOUNT_FIXTURES", "stellar-account-fixtures")) / "fixtures"


def load_fixture(fixture_id: str) -> tuple[dict, dict]:
    directory = CORPUS / fixture_id
    raw = (directory / "account.json").read_bytes()
    sidecar = tomllib.loads((directory / "fixture.toml").read_text(encoding="utf-8"))
    if sidecar["kind"] == "captured" and hashlib.sha256(raw).hexdigest() != sidecar["sha256"]:
        raise ValueError(f"{directory}: account.json does not match its sidecar digest")
    return json.loads(raw), sidecar


def fixtures_with(*labels: str) -> list[str]:
    """Ids of every fixture whose sidecar shape carries all of `labels`, sorted."""
    found = []
    for sidecar_path in sorted(CORPUS.glob("*/fixture.toml")):
        sidecar = tomllib.loads(sidecar_path.read_text(encoding="utf-8"))
        if set(labels) <= set(sidecar["shape"]):
            found.append(sidecar["id"])
    return found


account, sidecar = load_fixture("multisig-custody")
print(sidecar["shape"])
print(fixtures_with("multi_signer", "thresholds_nonzero"))
```

Run against this repository, it prints the shape of `multisig-custody` and every fixture
that shares the two labels a signer rule cares about:

```
['has_inflation', 'master_is_signer', 'multi_signer', 'no_data', 'no_home_domain', 'not_sponsored', 'not_sponsoring', 'thresholds_nonzero']
['coordinator-data-entry', 'issuer-auth-required', 'multisig-custody', 'sponsored-trustlines', 'testnet-multisig']
```

## Choose the input by shape

The labels in a sidecar's `shape` are derived from the bytes by the validator, using the
vocabulary in [SCHEMA.md section 5](../../SCHEMA.md#5-the-shape-vocabulary). For a rule about
signers and thresholds, the labels that matter are:

| Label | Derived when |
|---|---|
| `multi_signer` | two or more signers |
| `single_signer` | exactly one signer |
| `thresholds_nonzero` | any threshold is nonzero |
| `thresholds_zero` | all three thresholds are 0 |

`fixtures/multisig-custody` is the shared custody shape: two signers, the master key at
weight 2, the second signer at weight 4, and thresholds 2/3/4 (low/medium/high). It carries
`multi_signer` and `thresholds_nonzero`. Select it by those labels, and a test written today
also runs against the next multi-signer capture the corpus adds, without being edited.

## A rule test, end to end

The rule below stands in for a Gauge rule. It is defined in the test file only so this page
runs on its own; in Gauge's suite the real rule takes its place, and only the import changes.
It reports when one signer other than the master key can reach the high threshold alone.

```python
import unittest


def one_key_reaches_high_threshold(account: dict) -> bool:
    """Stand-in for a Gauge rule: True when a non-master signer alone meets `high_threshold`."""
    high = account["thresholds"]["high_threshold"]
    return any(
        signer["key"] != account["account_id"] and 0 < high <= signer["weight"]
        for signer in account["signers"]
    )


class OneKeyReachesHighThresholdTest(unittest.TestCase):
    def test_multisig_custody_is_flagged(self) -> None:
        # Gauge's expectation, written here by the rule's author: in this capture the
        # second signer has weight 4 and the high threshold is 4.
        account, sidecar = load_fixture("multisig-custody")
        context = f"{sidecar['id']} at ledger {sidecar['ledger']}"
        self.assertTrue(one_key_reaches_high_threshold(account), context)

    def test_testnet_multisig_is_not_flagged(self) -> None:
        # Five signers at weight 1 against a high threshold of 3: no key acts alone.
        account, sidecar = load_fixture("testnet-multisig")
        self.assertFalse(one_key_reaches_high_threshold(account), sidecar["id"])

    def test_the_rule_runs_on_every_multi_signer_fixture(self) -> None:
        # Selection by shape: every fixture the corpus labels multi_signer is valid input,
        # whatever the rule concludes about it. The corpus says nothing about the answer.
        for fixture_id in fixtures_with("multi_signer"):
            with self.subTest(fixture=fixture_id):
                account, _ = load_fixture(fixture_id)
                self.assertIsInstance(one_key_reaches_high_threshold(account), bool)


unittest.main(argv=["gauge"], exit=False)
```

Three choices in that test are deliberate:

- **The expected outcome is a literal in the test,** not a value read from `fixture.toml`.
  If the corpus re-captures `multisig-custody` and the account has changed, the test fails
  and the rule's author decides what the new capture means. The corpus never decides it.
- **The failure message names the fixture and its ledger,** so a red run says which capture
  it read without anyone opening the vendored files.
- **The third test only asks that the rule run,** so a new multi-signer capture widens the
  input set without silently adding an expectation nobody wrote.

## Name the fixtures you read

Gate G5 in [ROADMAP.md](../../ROADMAP.md) is met when a consumer uses two or more fixtures in
its own test suite and says which. A Gauge suite built from this guide does both: the
fixture ids are in the test code, and `tools/manifest.py` gives the digest to pin each one by
content (see [vendoring.md](vendoring.md#pin-by-content-instead-of-by-commit)).
