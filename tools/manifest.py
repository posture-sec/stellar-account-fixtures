#!/usr/bin/env python3
"""Generate a JSON Lines manifest of corpus fixtures for external consumers (issue #17, #18).

Prints one JSON object per line with id, account_id, network, ledger, kind, sha256 and
manifest_version, sorted by id, allowing consumer test suites (such as Gauge) to pin the corpus
by cryptographic content rather than repository commit hash.

Usage:
    python3 tools/manifest.py [--fixtures-dir <dir>]

With ``--fixtures-dir <dir>`` the manifest is read from that directory instead of the
repository checkout, so a consumer can pin a vendored copy without importing this module. An
absent directory prints one line on stderr and exits non-zero.

``manifest_version`` is the version of this record's shape, carried on every record rather than
on a header line: a consumer that reads each line as a fixture keeps working, and one that
cares can refuse a version it does not know. It is ``MANIFEST_VERSION`` and moves only when a
key is renamed, removed or changes meaning; adding a key is not a new version. It is not the
sidecar ``schema_version`` (``SCHEMA.md`` section 7), which describes ``fixture.toml``.
Synthetic records omit ledger because they were never captured;
captured records retain their integer ledger unchanged.

A directory under ``fixtures/`` that holds one of ``account.json`` and ``fixture.toml`` but
not the other is a fixture that lost a file or was half written, and it is reported, not
skipped: one line on stderr in the words ``validate.py`` uses (``fixtures/<name>: missing
file(s): <file>``) and exit status 1. A directory is skipped silently only when it holds
neither file, and a directory whose name starts with a dot (``.git``, ``.cache``) is never
looked at. No partial record is ever printed; the records of complete fixtures still are,
one JSON object per line.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES_DIR = REPO_ROOT / "fixtures"
# The shape of one manifest record. See the module docstring for when it moves.
MANIFEST_VERSION = 1


class ManifestError(Exception):
    """A sidecar sha256 disagrees with the account.json bytes beside it."""


REQUIRED_FILES = ("account.json", "fixture.toml")


def find_incomplete(fixtures_dir: Path | None = None) -> list[str]:
    """Name each directory that holds one of the two fixture files but not the other.

    The messages are ``validate.py``'s: ``fixtures/<name>: missing file(s): <file>``. A
    directory with neither file, and any directory whose name starts with a dot, is not a
    fixture and is not reported.
    """
    target_dir = fixtures_dir or FIXTURES_DIR
    if not target_dir.is_dir():
        return []
    problems: list[str] = []
    for fixture_dir in sorted(target_dir.iterdir()):
        if not fixture_dir.is_dir() or fixture_dir.name.startswith("."):
            continue
        missing = [name for name in REQUIRED_FILES if not (fixture_dir / name).is_file()]
        if len(missing) == 1:
            problems.append(f"fixtures/{fixture_dir.name}: missing file(s): {missing[0]}")
    return problems


def build_manifest(fixtures_dir: Path | None = None) -> list[dict[str, object]]:
    target_dir = fixtures_dir or FIXTURES_DIR
    if not target_dir.is_dir():
        return []

    records: list[dict[str, object]] = []
    for fixture_dir in sorted(target_dir.iterdir()):
        sidecar = fixture_dir / "fixture.toml"
        account_file = fixture_dir / "account.json"
        if fixture_dir.is_dir() and sidecar.is_file() and account_file.is_file():
            with open(sidecar, "rb") as f:
                data = tomllib.load(f)
            digest = hashlib.sha256(account_file.read_bytes()).hexdigest()
            declared = data.get("sha256", "")
            if isinstance(declared, str) and declared and declared != digest:
                raise ManifestError(
                    f"{sidecar}: sidecar sha256 {declared} does not match account.json ({digest})"
                )
            record: dict[str, object] = {
                "id": str(data.get("id", fixture_dir.name)),
                "account_id": str(data.get("account_id", "")),
                "network": str(data.get("network", "")),
                "kind": str(data.get("kind", "")),
                "sha256": digest,
                "manifest_version": MANIFEST_VERSION,
            }
            if data.get("kind") != "synthetic":
                record["ledger"] = data.get("ledger")
            records.append(record)

    records.sort(key=lambda r: str(r["id"]))
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fixtures-dir",
        type=Path,
        default=None,
        help="read fixtures from this directory instead of the repository checkout",
    )
    args = parser.parse_args()

    fixtures_dir = args.fixtures_dir
    if fixtures_dir is not None and not fixtures_dir.is_dir():
        print(f"manifest: no fixtures directory at {fixtures_dir}", file=sys.stderr)
        return 1

    incomplete = find_incomplete(fixtures_dir)
    try:
        records = build_manifest(fixtures_dir)
    except ManifestError as exc:
        print(f"manifest: {exc}", file=sys.stderr)
        return 1
    for record in records:
        print(json.dumps(record, sort_keys=True))
    for problem in incomplete:
        print(f"manifest: {problem}", file=sys.stderr)
    return 1 if incomplete else 0


if __name__ == "__main__":
    sys.exit(main())
