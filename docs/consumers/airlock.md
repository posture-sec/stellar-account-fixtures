# Testing Airlock detectors against the corpus

[Airlock](https://github.com/posture-sec/airlock) scans Stellar repositories. A detector test
needs two kinds of input: material the detector must flag (a true positive), and material it
must leave alone (the false-positive guard). This guide pairs two detectors with fixtures for
both kinds, and shows how to keep the inputs immutable while the assertions stay in Airlock.

## Baselines and triggers are different jobs

Keep the two kinds of fixture apart, in the test names as well as in the code:

- **A clean baseline** is a fixture no detector should ever fire on. In this corpus that is
  `fixtures/default-plain`: one signer, which is the master key at weight 1, all thresholds
  zero, and no home domain, data entries, inflation destination or sponsorship. Its own
  sidecar calls it "the account a rule has to leave alone". If a detector reports anything
  on it, the detector is wrong.
- **A trigger** is a fixture whose shape carries the property a detector looks for. Which
  fixture triggers which detector is Airlock's decision, written as an assertion in Airlock's
  tests. The corpus only supplies the bytes and the shape labels
  ([SCHEMA.md section 8](../../SCHEMA.md#8-what-this-schema-does-not-do)).

## Load fixtures without changing them

Vendor each fixture as its two files ([vendoring.md](vendoring.md)) and check the digest on
every run, so a detector is never tested against a copy someone tidied by hand. A scanner
reads raw text, so the loader returns the bytes as well as the parsed account.

```python
import hashlib
import json
import os
import tomllib
from pathlib import Path

CORPUS = Path(os.environ.get("ACCOUNT_FIXTURES", "stellar-account-fixtures")) / "fixtures"


def load_fixture(fixture_id: str) -> tuple[bytes, dict, dict]:
    """Return (raw bytes, parsed account, sidecar) for one vendored fixture."""
    directory = CORPUS / fixture_id
    raw = (directory / "account.json").read_bytes()
    sidecar = tomllib.loads((directory / "fixture.toml").read_text(encoding="utf-8"))
    if sidecar["kind"] == "captured" and hashlib.sha256(raw).hexdigest() != sidecar["sha256"]:
        raise ValueError(f"{directory}: account.json does not match its sidecar digest")
    return raw, json.loads(raw), sidecar
```

## Detector 1: a seed-shaped string in a repository

A credential detector looks for text shaped like a Stellar secret seed: `S` followed by 55
base32 characters. Every fixture here is full of `G...` account ids of exactly that length,
which makes the corpus a good false-positive guard: the capture tool and `validate.py` both
refuse to write or accept anything seed-shaped, so no fixture should ever trigger it.

| Input | Expected (Airlock's assertion) | Why |
|---|---|---|
| `default-plain`, both files | no finding | the clean baseline |
| every fixture, both files | no finding | 56-character `G...` ids must not be mistaken for seeds |
| `default-plain` with a seed-shaped string added by the test | one finding | the true positive, built in the test, never stored in the corpus |

The positive case is assembled at run time from a copy, because this corpus never holds a
seed, real or fake. Build the string in code rather than writing it into a file in your
repository, or your own scanner will flag your test suite.

```python
import re
import unittest

# Stand-in for an Airlock detector. In Airlock's suite the real detector replaces it.
SEED_SHAPED = re.compile(rb"\bS[A-Z2-7]{55}\b")


def seed_findings(text: bytes) -> list[bytes]:
    return SEED_SHAPED.findall(text)


class SeedDetectorTest(unittest.TestCase):
    def test_clean_baseline_is_not_flagged(self) -> None:
        raw, _, _ = load_fixture("default-plain")
        sidecar_bytes = (CORPUS / "default-plain" / "fixture.toml").read_bytes()
        self.assertEqual(seed_findings(raw + sidecar_bytes), [])

    def test_no_fixture_is_flagged(self) -> None:
        for path in sorted(CORPUS.glob("*/*")):
            with self.subTest(file=str(path.relative_to(CORPUS))):
                self.assertEqual(seed_findings(path.read_bytes()), [])

    def test_a_planted_seed_is_flagged(self) -> None:
        raw, _, _ = load_fixture("default-plain")
        planted = b"S" + b"A" * 55
        self.assertEqual(seed_findings(raw + b"\n" + planted + b"\n"), [planted])


unittest.main(argv=["airlock-seed"], exit=False)
```

## Detector 2: one key that can authorise everything

A configuration detector looks at a multi-signer account and reports when one signer other
than the master key reaches the high threshold alone. Here every input is a real capture,
and the pairing comes straight from the bytes:

| Fixture | Shape labels used | Bytes | Expected (Airlock's assertion) |
|---|---|---|---|
| `multisig-custody` | `multi_signer`, `thresholds_nonzero` | signer weights 2 (master) and 4, high threshold 4 | finding |
| `testnet-multisig` | `multi_signer`, `thresholds_nonzero` | five signers at weight 1, master at 0, high threshold 3 | no finding |
| `default-plain` | `single_signer`, `thresholds_zero` | master key only | no finding: the clean baseline |

```python
import unittest


def lone_key_findings(account: dict) -> list[str]:
    """Stand-in for an Airlock detector: non-master keys that meet the high threshold."""
    high = account["thresholds"]["high_threshold"]
    return [
        signer["key"]
        for signer in account["signers"]
        if signer["key"] != account["account_id"] and 0 < high <= signer["weight"]
    ]


class LoneKeyDetectorTest(unittest.TestCase):
    def test_clean_baseline_is_not_flagged(self) -> None:
        _, account, _ = load_fixture("default-plain")
        self.assertEqual(lone_key_findings(account), [])

    def test_custody_account_is_flagged(self) -> None:
        _, account, sidecar = load_fixture("multisig-custody")
        context = f"{sidecar['id']} at ledger {sidecar['ledger']}"
        self.assertEqual(len(lone_key_findings(account)), 1, context)

    def test_distributed_multisig_is_not_flagged(self) -> None:
        _, account, sidecar = load_fixture("testnet-multisig")
        self.assertEqual(lone_key_findings(account), [], sidecar["id"])


unittest.main(argv=["airlock-lone-key"], exit=False)
```

## Rules for detector tests

- **Every detector gets a `default-plain` case,** and that case expects nothing. A detector
  that cannot leave the plainest account on the network alone will drown its users in noise.
- **Expected findings are literals in Airlock's tests,** never values read from a sidecar.
  When a fixture is re-captured and the account has changed, the test fails and an Airlock
  maintainer decides what the new bytes mean.
- **Inputs are never edited in place.** A positive case that needs a mutation makes it on a
  copy in memory, as the planted seed above does, so the vendored fixture keeps matching its
  digest.
- **Name the fixture and its ledger in failure messages,** so a red run says which capture it
  read.

A suite built this way names two or more fixtures in its own tests, which is what gate G5 in
[ROADMAP.md](../../ROADMAP.md) asks a consumer to do.
