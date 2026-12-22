#!/usr/bin/env python3
"""Walk the fixtures directory and load account.json with fixture.toml for each fixture.

Prints one summary line per fixture directory in alphabetical order, followed by the
scenario text. Missing files, unreadable files and parsing errors are reported with clear
messages and a non-zero exit status.
"""

import json
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES_DIR = REPO_ROOT / "fixtures"


class FixtureLoadError(Exception):
    """A fixture directory could not be read or parsed."""


def load_fixture(fixture_dir: Path) -> tuple[dict[str, object], dict[str, object]]:
    account_path = fixture_dir / "account.json"
    sidecar_path = fixture_dir / "fixture.toml"
    missing = [path.name for path in (account_path, sidecar_path) if not path.is_file()]
    if missing:
        missing_text = ", ".join(missing)
        raise FixtureLoadError(f"fixtures/{fixture_dir.name}: missing file(s): {missing_text}")

    try:
        account_text = account_path.read_text(encoding="utf-8")
        sidecar_text = sidecar_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise FixtureLoadError(f"fixtures/{fixture_dir.name}: cannot read files: {exc}") from exc

    try:
        account = json.loads(account_text)
    except json.JSONDecodeError as exc:
        raise FixtureLoadError(
            f"fixtures/{fixture_dir.name}: account.json is not valid JSON: {exc}"
        ) from exc
    if not isinstance(account, dict):
        raise FixtureLoadError(f"fixtures/{fixture_dir.name}: account.json is not an object")

    try:
        sidecar = tomllib.loads(sidecar_text)
    except tomllib.TOMLDecodeError as exc:
        raise FixtureLoadError(
            f"fixtures/{fixture_dir.name}: fixture.toml is not valid TOML: {exc}"
        ) from exc

    return account, sidecar


def main() -> int:
    if not FIXTURES_DIR.is_dir():
        raise SystemExit(f"error: fixtures directory not found: {FIXTURES_DIR}")

    fixture_dirs = sorted(
        (path for path in FIXTURES_DIR.iterdir() if path.is_dir()),
        key=lambda path: path.name,
    )
    if not fixture_dirs:
        raise SystemExit(f"error: no fixture directories found in {FIXTURES_DIR}")

    problems: list[str] = []
    for fixture_dir in fixture_dirs:
        try:
            account, sidecar = load_fixture(fixture_dir)
        except FixtureLoadError as exc:
            problems.append(str(exc))
            continue

        fixture_id = str(sidecar.get("id", fixture_dir.name))
        kind = str(sidecar.get("kind", "unknown"))
        network = str(sidecar.get("network", "unknown"))
        account_id = str(sidecar.get("account_id", account.get("account_id", "")))
        shapes = sidecar.get("shape")
        shape_count = len(shapes) if isinstance(shapes, list) else 0
        scenario = str(sidecar.get("scenario", ""))
        ledger = sidecar.get("ledger")
        ledger_text = str(ledger) if ledger is not None else "none"
        print(
            f"{fixture_id}: kind={kind} network={network} account_id={account_id} "
            f"shapes={shape_count} ledger={ledger_text}"
        )
        if scenario:
            print(f"  scenario: {scenario}")

    if problems:
        raise SystemExit("\n".join(f"error: {problem}" for problem in problems))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
