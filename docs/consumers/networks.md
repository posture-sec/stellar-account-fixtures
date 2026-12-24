# Selecting fixtures by network

Every fixture sidecar records the Stellar network that its `account.json` came from.
This guide explains the difference between the two networks in the corpus, how to read
the `network` key from `fixture.toml`, and how to filter fixtures in Python and shell
before a consumer test reads them.

The rule values are defined in
[SCHEMA.md section 3](../../SCHEMA.md#3-fixturetoml): `network` is required on captured
and synthetic fixtures and is either `public` or `testnet`. `validate.py` rejects any
other value.

## Public mainnet and testnet captures

The corpus contains two kinds of network capture:

- `public` means the Stellar public mainnet ledger. Captured fixtures with this value
  were read from `https://horizon.stellar.org` against the passphrase
  `Public Global Stellar Network ; September 2015`.
- `testnet` means the Stellar test network. Captured fixtures with this value were read
  from `https://horizon-testnet.stellar.org` against the passphrase
  `Test SDF Network ; September 2015`.

The two networks use different passphrases, different Horizon endpoints and different
root documents. `corpus/root-public.json` and `corpus/root-testnet.json` record the
root documents that `validate.py` checks against the declared network. See
[SCHEMA.md section 6](../../SCHEMA.md#6-root-documents) and
[network conformance audit](../../corpus/network-conformance.md) for the full contract.

The corpus currently holds 15 fixtures:

| Network | Fixtures | Fixture ids |
|---|---|---|
| `public` | 12 | `asset-heavy-exchange`, `coordinator-data-entry`, `default-plain`, `domain-and-inflation`, `issuer-auth-required`, `liquidity-pool-share`, `multisig-custody`, `null-home-domain`, `sponsored-trustlines`, `ten-balances-boundary`, `unnormalized-home-domain`, `whitespace-home-domain` |
| `testnet` | 3 | `testnet-multisig`, `testnet-plain`, `testnet-sponsored` |

Of the 12 `public` fixtures, 11 are captured reads and one (`null-home-domain`) is
synthetic. All three `testnet` fixtures are captured reads. These counts are derived
from the sidecars on the current branch; run the examples below to confirm them on your
checkout rather than relying on a remembered count.

## Why select by network

Consumer tests must select fixtures that match the network of the code under test.

- A mainnet-facing rule test, a compliance check or a documentation example that pins a
  mainnet capture should select `network = "public"`. It should not accidentally read a
  testnet account and report a mainnet result.
- An integration test that simulates a testnet Horizon call, uses the testnet network
  passphrase or checks the testnet branch of a parser should select `network = "testnet"`.
  A testnet transaction signature built with the testnet passphrase cannot be checked
  against a mainnet account state.
- A fixture is not interchangeable with a fixture from the other network even when both
  share a shape label. For example, `multi_signer` appears on both networks, but the
  account id, ledger, history and trust assumptions differ.

The `network` key is also the only network marker in the sidecar. The account id grammar
does not encode the network, and a `G...` address can be valid on both networks. Always
read `network` from `fixture.toml`; never infer it from the account id or from the
fixture id.

## Read the network key in Python

Python 3.11 and newer include `tomllib` in the standard library. Run this script from
the repository root:

```python
import tomllib
from pathlib import Path

CORPUS = Path("fixtures")
by_network = {"public": [], "testnet": []}

for sidecar in sorted(CORPUS.glob("*/fixture.toml")):
    data = tomllib.loads(sidecar.read_text(encoding="utf-8"))
    network = data["network"]
    if network not in by_network:
        raise ValueError(f"{sidecar}: unexpected network {network!r}")
    by_network[network].append(data["id"])

for network in ("public", "testnet"):
    print(f"{network}: {len(by_network[network])}")
    for fixture_id in by_network[network]:
        print(f"  {fixture_id}")
```

This prints:

```text
public: 12
  asset-heavy-exchange
  coordinator-data-entry
  default-plain
  domain-and-inflation
  issuer-auth-required
  liquidity-pool-share
  multisig-custody
  null-home-domain
  sponsored-trustlines
  ten-balances-boundary
  unnormalized-home-domain
  whitespace-home-domain
testnet: 3
  testnet-multisig
  testnet-plain
  testnet-sponsored
```

To filter inside a consumer test, keep the sidecar beside `account.json` as described
in [vendoring.md](vendoring.md) and select on the parsed `network` value:

```python
import hashlib
import json
import tomllib
from pathlib import Path

def load_public_fixture(fixture_dir: Path) -> dict:
    sidecar = tomllib.loads((fixture_dir / "fixture.toml").read_text(encoding="utf-8"))
    if sidecar["network"] != "public":
        raise ValueError(f"{fixture_dir}: expected public, got {sidecar['network']!r}")
    account_path = fixture_dir / "account.json"
    if sidecar["kind"] == "captured":
        digest = hashlib.sha256(account_path.read_bytes()).hexdigest()
        if digest != sidecar["sha256"]:
            raise ValueError(f"{fixture_dir}: sha256 does not match account.json")
    return json.loads(account_path.read_text(encoding="utf-8"))

account = load_public_fixture(Path("fixtures/multisig-custody"))
print(account["account_id"])
```

For a testnet test, compare against `"testnet"` instead. The guard makes a wrong
network choice fail loudly rather than silently using the wrong ledger state.

## Filter in shell

The same read works from a shell loop. This example prints the fixture id and account
id for one network:

```bash
python3 - <<'PY'
import tomllib
from pathlib import Path

for sidecar in sorted(Path("fixtures").glob("*/fixture.toml")):
    data = tomllib.loads(sidecar.read_text(encoding="utf-8"))
    if data["network"] == "public":
        print(data["id"], data["account_id"])
PY
```

The `testnet` form is the same loop with the comparison changed:

```bash
python3 - <<'PY'
import tomllib
from pathlib import Path

for sidecar in sorted(Path("fixtures").glob("*/fixture.toml")):
    data = tomllib.loads(sidecar.read_text(encoding="utf-8"))
    if data["network"] == "testnet":
        print(data["id"], data["account_id"])
PY
```

To filter both networks in one command:

```bash
for network in public testnet; do
  echo "== ${network} =="
  python3 - "$network" <<'PY'
import sys
import tomllib
from pathlib import Path

wanted = sys.argv[1]
for sidecar in sorted(Path("fixtures").glob("*/fixture.toml")):
    data = tomllib.loads(sidecar.read_text(encoding="utf-8"))
    if data["network"] == wanted:
        print(data["id"])
PY
done
```

The consumer tool `tools/manifest.py` also prints each fixture's `network` field as
JSON. A shell pipeline can filter its output when the consumer already uses the
manifest:

```bash
python3 tools/manifest.py | python3 -c 'import json, sys
for line in sys.stdin:
    record = json.loads(line)
    if record["network"] == "testnet":
        print(record["id"], record["account_id"], record["ledger"], record["sha256"])'
```

The manifest records include the same network values because `tools/manifest.py` reads
the sidecars. See [README.md](../../README.md#using-it-from-another-project) for the
manifest contract.

## Captured data is not live account state

A fixture is a point-in-time `GET /accounts/<id>` response. The sidecar records its
ledger, capture time and digest, but nothing in this repository re-reads the account
after the capture lands. A mainnet or testnet fixture therefore does not establish
current live account state:

- Signers, thresholds, flags, balances, home domain and sequence number can change
  after the captured ledger.
- A testnet account can be merged or reset by its owner.
- The digest proves that the files still match the captured bytes. It does not prove
  that the chain still matches the files.

Live network reads belong to a monitoring or audit system, not to this corpus. The
weekly posture watch in `.github/workflows/posture-watch.yml` is the only job in this
repository that reads a live account, and it watches one testnet account behind
`.posture/gauge.toml`. It does not update fixtures automatically. For the separation
between fixture data and live evaluation, see [no-expectations.md](no-expectations.md)
and [SCHEMA.md section 8](../../SCHEMA.md#8-what-this-schema-does-not-do).
