#!/usr/bin/env python3
"""Capture one public Stellar account from Horizon into the corpus.

Stdlib only. The account resource is public data, so nothing is stripped and
nothing is invented: the bytes Horizon returns are written verbatim and the
sidecar records where they came from.

Exit codes: 0 wrote a fixture, 2 refused (bad input, unknown key, seed-shaped
string, network mismatch, older ledger), 1 the fetch failed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import tomllib
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

# The shape vocabulary belongs to the validator: one definition of what a
# fixture looks like, so a capture cannot invent a label nothing checks.
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
from validate import (  # noqa: E402
    ALLOWED_FILES,
    ID_SHAPE,
    NETWORKS,
    is_valid_account_id,
    scenario_error,
    shapes_of,
)
from validate import SEED_SHAPE as VALIDATOR_SEED_SHAPE  # noqa: E402

ENDPOINTS = {
    "public": "https://horizon.stellar.org",
    "testnet": "https://horizon-testnet.stellar.org",
}
# The passphrases belong to the validator, which compares a recorded root document
# against them; deriving the map keeps a correction in one place. The endpoint URLs
# stay here, beside the requests the tool makes.
PASSPHRASES = {network: passphrase for network, (_, passphrase) in NETWORKS.items()}
USER_AGENT = "stellar-account-fixtures-capture/0.1"
ACCOUNT_CAP = 512_000
ROOT_CAP = 128_000
# Per-request socket timeout in seconds; fixed so slow links fail promptly rather than hanging.
REQUEST_TIMEOUT = 15
# A secret seed is the same shape as an account id with a different version
# byte. Catching it here is cheaper than explaining it later.
SEED_SHAPE = re.compile(VALIDATOR_SEED_SHAPE.pattern.encode("ascii"))
ACCOUNT_SHAPE = re.compile(r"^G[A-Z2-7]{55}$")


class Refused(Exception):
    """A check said no. Reported as exit 2 with its reason."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A sidecar records one URL as the source of one capture, so a redirect lies.

    urllib follows 3xx by default. Following one would write bytes from somewhere
    else under the URL that was asked for, and the passphrase check on the root
    document would not see it.
    """

    def redirect_request(self, request, fp, code, message, headers, newurl):
        raise Refused(
            f"{request.full_url} answered {code} with a redirect to {newurl}; "
            "the corpus does not follow redirects"
        )


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url: str, cap: int) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last: Exception | None = None
    for attempt in range(3):
        try:
            with OPENER.open(request, timeout=REQUEST_TIMEOUT) as response:
                body = response.read(cap + 1)
        except urllib.error.HTTPError as exc:
            exc.close()
            if 400 <= exc.code < 500:
                raise Refused(f"{url} returned HTTP {exc.code}") from exc
            last = exc
            time.sleep(1.5 * (attempt + 1))
            continue
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
            time.sleep(1.5 * (attempt + 1))
            continue
        if len(body) > cap:
            raise Refused(f"response from {url} exceeds the {cap} byte cap")
        status = getattr(response, "status", 200)
        if status != 200:
            raise RuntimeError(f"{url} answered {status}")
        return body
    raise RuntimeError(f"{url} unreachable after 3 attempts: {type(last).__name__}")


def read_root(endpoint: str, expected: str) -> tuple[str, bytes]:
    """Fetch the root document once, check its passphrase, and return (version, body).

    The body is the exact bytes that were verified, so a caller that writes the root
    document to the corpus writes what it checked and does not ask the network again.
    """
    body = fetch(f"{endpoint}/", ROOT_CAP)
    try:
        root = json.loads(body)
    except ValueError as exc:
        raise Refused(f"{endpoint}/ did not return a JSON root document: {exc}") from exc
    if not isinstance(root, dict):
        raise Refused(f"{endpoint}/ returned {type(root).__name__}, expected an object")
    version = str(root.get("network_passphrase", ""))
    if version != expected:
        raise Refused(f"{endpoint} reports network_passphrase {version!r}, expected {expected!r}")
    # Horizon 30 stopped reporting coreversion on the root document.
    for key in ("coreversion", "horizon_version"):
        value = root.get(key)
        if value:
            return str(value), body
    print(
        "capture warning: server reports no coreversion or horizon_version; "
        "recording horizon_version='unknown'",
        file=sys.stderr,
    )
    return "unknown", body


def verify_network(endpoint: str, expected: str) -> str:
    return read_root(endpoint, expected)[0]


def toml_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def sidecar(
    *,
    fixture_id: str,
    account_id: str,
    network: str,
    scenario: str,
    source: str,
    digest: str,
    ledger: int,
    captured: str,
    core: str,
    shape: list[str],
) -> str:
    # Guard for direct callers of sidecar() (such as unit tests); capture() also checks
    # scenario_error() up front so bad scenarios are refused before any network request.
    problem = scenario_error(scenario)
    if problem:
        raise Refused(problem)
    shapes = ", ".join(f'"{toml_escape(token)}"' for token in sorted(shape))
    return (
        "# Written by tools/capture.py. Edit the capture, not this file.\n"
        "schema_version = 1\n"
        f'id = "{toml_escape(fixture_id)}"\n'
        'kind = "captured"\n'
        f'scenario = "{toml_escape(scenario)}"\n'
        f'account_id = "{toml_escape(account_id)}"\n'
        f'network = "{toml_escape(network)}"\n'
        f'source_url = "{toml_escape(source)}"\n'
        f'captured_at = "{captured}"\n'
        f"ledger = {ledger}\n"
        f'horizon_version = "{toml_escape(core)}"\n'
        f'sha256 = "{digest}"\n'
        f"shape = [{shapes}]\n"
    )


def root_sidecar(*, url: str, captured: str, digest: str) -> str:
    """Provenance for one captured root document, in the flat style of fixture.toml."""
    return (
        "# Written by tools/capture.py. Edit the capture, not this file.\n"
        f'url = "{toml_escape(url)}"\n'
        f'captured_at = "{captured}"\n'
        f'sha256 = "{digest}"\n'
    )


def existing_ledger(directory: Path) -> int:
    """The ledger recorded by a fixture that --update is about to replace."""
    manifest = directory / "fixture.toml"
    if not manifest.is_file():
        raise Refused(f"{manifest} is missing; cannot check that an update is newer")
    try:
        data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise Refused(f"cannot read the ledger in {manifest}: {exc}") from exc
    ledger = data.get("ledger")
    if not isinstance(ledger, int) or isinstance(ledger, bool):
        raise Refused(f"cannot read the ledger in {manifest}: {ledger!r} is not an integer")
    return ledger


def unexpected_entries(directory: Path) -> list[str]:
    """Names in `directory` the schema does not allow, sorted and never followed.

    Only entry names are read, so a symlink is reported by its own name and never
    traversed. Nothing is deleted: --update refuses instead of removing a file a
    contributor may have meant to keep.
    """
    return sorted(entry.name for entry in directory.iterdir() if entry.name not in ALLOWED_FILES)


def capture(
    fixture_id: str, account_id: str, scenario: str, network: str, root: Path, update: bool
) -> Path:
    if not ID_SHAPE.match(fixture_id):
        raise Refused(f"fixture id {fixture_id!r} is not kebab-case")
    # Refuse bad scenarios before any network request; sidecar() keeps its own guard for
    # callers that invoke sidecar() directly without going through capture().
    problem = scenario_error(scenario)
    if problem:
        raise Refused(problem)
    if not ACCOUNT_SHAPE.match(account_id):
        raise Refused(
            f"account {account_id!r} is not a G... ed25519 account id; "
            "M... and C... addresses are not captured here"
        )
    if not is_valid_account_id(account_id):
        raise Refused(
            f"account {account_id!r} is G-shaped but its checksum does not verify; "
            "a typo is refused here rather than 404ing at Horizon"
        )
    if network not in ENDPOINTS:
        raise Refused(f"unknown network {network!r}; expected one of {sorted(ENDPOINTS)}")
    directory = root / "fixtures" / fixture_id
    previous_ledger: int | None = None
    if directory.exists():
        if not update:
            raise Refused(f"{directory} already exists; pass --update to replace it")
        previous_ledger = existing_ledger(directory)
        extra = unexpected_entries(directory)
        if extra:
            raise Refused(
                f"{directory} has unexpected file(s): {', '.join(extra)}; "
                f"only {', '.join(sorted(ALLOWED_FILES))} belong in a fixture"
            )
    endpoint = ENDPOINTS[network]
    core, root_body = read_root(endpoint, PASSPHRASES[network])

    source = f"{endpoint}/accounts/{account_id}"
    body = fetch(source, ACCOUNT_CAP)
    try:
        payload = json.loads(body)
    except ValueError as exc:
        raise Refused(f"Horizon returned JSON this parser cannot read: {exc}") from exc
    if SEED_SHAPE.search(body):
        raise Refused("captured body contains a seed-shaped string; refusing to write it")
    if not isinstance(payload, dict):
        raise Refused(f"{source} returned {type(payload).__name__}, expected an account object")
    if payload.get("account_id") != account_id:
        raise Refused(
            f"response describes {payload.get('account_id')!r}, not the requested {account_id!r}"
        )
    ledger = int(payload.get("last_modified_ledger") or 0)
    if previous_ledger is not None and ledger < previous_ledger:
        raise Refused(
            f"refusing to replace fixture ledger {previous_ledger} with older ledger {ledger}"
        )

    directory.mkdir(parents=True, exist_ok=True)

    pretty = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    account_bytes = pretty.encode("utf-8")
    digest = hashlib.sha256(account_bytes).hexdigest()
    (directory / "account.json").write_bytes(account_bytes)
    captured = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    (directory / "fixture.toml").write_bytes(
        sidecar(
            fixture_id=fixture_id,
            account_id=account_id,
            network=network,
            scenario=scenario,
            source=source,
            digest=digest,
            ledger=ledger,
            captured=captured,
            core=core,
            shape=sorted(shapes_of(payload)),
        ).encode("utf-8")
    )

    corpus_file = root / "corpus" / f"root-{network}.json"
    corpus_file.parent.mkdir(parents=True, exist_ok=True)
    root_bytes = (json.dumps(json.loads(root_body), indent=2, sort_keys=True) + "\n").encode(
        "utf-8"
    )
    corpus_file.write_bytes(root_bytes)
    companion = root_sidecar(
        url=endpoint + "/",
        captured=captured,
        digest=hashlib.sha256(root_bytes).hexdigest(),
    )
    corpus_file.with_suffix(".toml").write_bytes(companion.encode("utf-8"))
    return directory


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--network", required=True, choices=sorted(ENDPOINTS))
    parser.add_argument("--account", required=True)
    parser.add_argument("--id", required=True, dest="fixture_id")
    parser.add_argument("--scenario", required=True)
    parser.add_argument(
        "--root", default=REPO_ROOT, type=Path, help="Corpus root (default: %(default)s)"
    )
    parser.add_argument("--update", action="store_true")
    args = parser.parse_args(argv)
    try:
        directory = capture(
            args.fixture_id,
            args.account,
            args.scenario,
            args.network,
            Path(args.root).resolve(),
            args.update,
        )
    except Refused as exc:
        print(f"capture refused: {exc}", file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"capture failed: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {directory.relative_to(Path(args.root).resolve())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
