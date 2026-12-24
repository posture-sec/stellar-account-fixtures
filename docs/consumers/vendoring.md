# Vendoring a fixture together with its sidecar

A fixture is two files, and a consumer that copies one of them has copied half a fixture.
`account.json` is the account as Horizon returned it. `fixture.toml` is the only place that
says which network it came from, which ledger it describes, when it was read and what its
bytes hash to ([SCHEMA.md section 3](../../SCHEMA.md#3-fixturetoml)). Vendor both, always,
and keep them in a directory named after the fixture id.

## What is lost when only `account.json` is copied

| Sidecar key | What a consumer can no longer tell without it |
|---|---|
| `network` | whether the account is on mainnet (`public`) or `testnet` |
| `ledger` | which ledger height the bytes describe; `last_modified_ledger` inside the JSON can be read, but nothing says it matched the capture |
| `captured_at` | when the read happened, and so how stale the copy is |
| `source_url` | which endpoint served it |
| `sha256` | whether the vendored bytes are still the bytes that were captured |
| `shape` | which labels the corpus derived, which is what a test selects by |
| `kind` | whether the fixture was captured at all, or is `synthetic` |

The capture is a point-in-time read ([SCHEMA.md section 2](../../SCHEMA.md#2-accountjson)):
an account that was multisig at ledger 65266865 can be single-signer tomorrow. Without the
sidecar a vendored copy cannot say which day it is from.

## Copy both files

Copy the directory, not the file. From a checkout of this repository at the commit you want:

```bash
mkdir -p tests/fixtures/stellar-account-fixtures
cp -R stellar-account-fixtures/fixtures/multisig-custody tests/fixtures/stellar-account-fixtures/
ls tests/fixtures/stellar-account-fixtures/multisig-custody
# account.json  fixture.toml
```

Copy the files byte for byte. Do not reformat the JSON, do not strip keys you do not read,
and do not convert line endings: the `sha256` in the sidecar is the digest of the file as
it sits on disk, so any edit turns the provenance claim into a false one.

## Read both, and check them against each other

The loader below uses only the standard library (Python 3.11 or newer, for `tomllib`). It
reads the sidecar, recomputes the digest of `account.json`, refuses a copy that no longer
matches, and returns the account together with its provenance. `CORPUS` is where your
vendored fixture directories live; here it defaults to a checkout of this repository.

```python
import hashlib
import json
import os
import tomllib
from pathlib import Path

CORPUS = Path(os.environ.get("ACCOUNT_FIXTURES", "stellar-account-fixtures")) / "fixtures"


def load_fixture(fixture_id: str) -> tuple[dict, dict]:
    """Return (account, sidecar) for one vendored fixture, or raise if they disagree."""
    directory = CORPUS / fixture_id
    raw = (directory / "account.json").read_bytes()
    sidecar = tomllib.loads((directory / "fixture.toml").read_text(encoding="utf-8"))

    if sidecar["id"] != fixture_id:
        raise ValueError(f"{directory}: sidecar id is {sidecar['id']!r}")
    if sidecar["kind"] == "captured":
        digest = hashlib.sha256(raw).hexdigest()
        if digest != sidecar["sha256"]:
            raise ValueError(f"{directory}: account.json was edited after capture")
    account = json.loads(raw)
    if account["account_id"] != sidecar["account_id"]:
        raise ValueError(f"{directory}: sidecar and account name different accounts")
    return account, sidecar


account, sidecar = load_fixture("multisig-custody")
print(sidecar["network"], sidecar["ledger"], sidecar["captured_at"])
print(len(account["signers"]), "signers")
```

Run against this repository, it prints:

```
public 65266865 2026-11-02T11:48:49Z
2 signers
```

A synthetic fixture has no `sha256`, `ledger`, `captured_at`, `source_url` or
`horizon_version`, because it was never read from a network; the `kind` check above is what
keeps the loader from demanding them.

## Use the provenance in the test

Put the provenance where a failure will show it, so that whoever reads a red test can tell
which capture it ran against without opening the vendored files:

```python
import unittest


class SignerParsingTest(unittest.TestCase):
    def test_multisig_custody_signers_are_parsed(self) -> None:
        account, sidecar = load_fixture("multisig-custody")
        context = f"{sidecar['id']} on {sidecar['network']} at ledger {sidecar['ledger']}"
        self.assertEqual(len(account["signers"]), 2, context)


unittest.main(argv=["vendoring"], exit=False)
```

Three habits keep a vendored copy honest:

- **Check the digest in the test run,** not once at copy time. A digest that is only checked
  when the file arrives says nothing about the edit made a month later.
- **Read `network` before trusting an account id.** The same id can exist on mainnet and on
  testnet with different state; this corpus has captures from both.
- **Refresh by copying again,** never by editing. A newer capture from `tools/capture.py
  --update` arrives with a new `ledger` and a new `sha256` in the same commit as the new
  bytes, so copying the directory again moves both together.

## Pin by content instead of by commit

`tools/manifest.py` prints one JSON line per fixture with its `id`, `account_id`, `network`,
`ledger` and `sha256`. Store the lines for the fixtures you vendor, and a later copy can be
checked against them without trusting a commit hash:

```bash
python3 stellar-account-fixtures/tools/manifest.py | grep '"id": "multisig-custody"'
```

The fixture ids are part of the contract and are not renamed. When a fixture has to be
replaced, [SCHEMA.md section 7](../../SCHEMA.md#7-versioning) says what happens, and the
pinned line is how a consumer notices.
