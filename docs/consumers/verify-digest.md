# Verify a fixture digest

Every captured fixture has a `fixture.toml` sidecar that records the SHA-256 digest of
the exact `account.json` bytes on disk. This guide shows how a consumer can check that
digest with the Python and Go standard libraries.

The sidecar format is defined in [SCHEMA.md](../../SCHEMA.md), and the repository
overview is in [README.md](../../README.md). Synthetic fixtures do not carry a digest.

## What the check does

The digest is calculated over the raw bytes of `account.json`, not over parsed JSON.
A changed byte, a changed line ending, a missing trailing newline, or an added blank
line changes the digest.

A captured fixture passes when:

1. `kind` is `captured`.
2. `sha256` is 64 lowercase hexadecimal characters.
3. `sha256` equals the lowercase SHA-256 hex digest of the `account.json` bytes.

`validate.py` applies the same check. Its `check_captured` function hashes the bytes
read from disk and compares the result with the sidecar `sha256` value.

## Python example

Python 3.11 or later includes `tomllib` in the standard library. Save this script as
`verify_digest.py` and pass a fixture directory:

```python
#!/usr/bin/env python3
"""Verify a fixture directory against its sidecar digest."""

import hashlib
import sys
import tomllib
from pathlib import Path


def verify(fixture_dir: Path) -> bool:
    try:
        sidecar_text = (fixture_dir / "fixture.toml").read_text(encoding="utf-8")
        sidecar = tomllib.loads(sidecar_text)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        print(f"{fixture_dir.name}: cannot read fixture.toml: {exc}", file=sys.stderr)
        return False

    kind = sidecar.get("kind")
    if kind == "synthetic":
        print(f"{fixture_dir.name}: synthetic fixture, no sha256 to verify")
        return True
    if kind != "captured":
        print(f"{fixture_dir.name}: unknown kind {kind!r}", file=sys.stderr)
        return False

    expected = sidecar.get("sha256")
    if (
        not isinstance(expected, str)
        or len(expected) != 64
        or any(char not in "0123456789abcdef" for char in expected)
    ):
        print(
            f"{fixture_dir.name}: sha256 is not 64 lowercase hex characters",
            file=sys.stderr,
        )
        return False

    try:
        body = (fixture_dir / "account.json").read_bytes()
    except OSError as exc:
        print(f"{fixture_dir.name}: cannot read account.json: {exc}", file=sys.stderr)
        return False

    actual = hashlib.sha256(body).hexdigest()
    if actual != expected:
        print(
            f"{fixture_dir.name}: sha256 mismatch: sidecar says {expected}, "
            f"bytes say {actual}",
            file=sys.stderr,
        )
        return False

    print(f"{fixture_dir.name}: ok ({actual})")
    return True


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_digest.py <fixture-dir>")
    raise SystemExit(0 if verify(Path(sys.argv[1])) else 1)
```

Run it from the repository root on a captured fixture:

```bash
python3 verify_digest.py fixtures/default-plain
```

## Go example

Go has no TOML parser in its standard library. The sidecar is flat TOML with one
section, so the example below scans for the `kind` and `sha256` lines without a
third-party dependency. Save it as `verify_digest.go`:

```go
package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
)

var (
	kindLine = regexp.MustCompile(`^\s*kind\s*=\s*"([^"]*)"\s*$`)
	shaLine  = regexp.MustCompile(`^\s*sha256\s*=\s*"([0-9a-f]{64})"\s*$`)
)

func main() {
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, "usage: verify_digest <fixture-dir>")
		os.Exit(2)
	}

	dir := os.Args[1]
	sidecar, err := os.Open(filepath.Join(dir, "fixture.toml"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "%s: %v\n", dir, err)
		os.Exit(1)
	}
	defer sidecar.Close()

	var kind, expected string
	scanner := bufio.NewScanner(sidecar)
	for scanner.Scan() {
		line := scanner.Text()
		if match := kindLine.FindStringSubmatch(line); match != nil {
			kind = match[1]
		}
		if match := shaLine.FindStringSubmatch(line); match != nil {
			expected = match[1]
		}
	}
	if err := scanner.Err(); err != nil {
		fmt.Fprintf(os.Stderr, "%s: %v\n", dir, err)
		os.Exit(1)
	}

	if kind == "synthetic" {
		fmt.Printf("%s: synthetic fixture, no sha256 to verify\n", dir)
		return
	}
	if kind != "captured" {
		fmt.Fprintf(os.Stderr, "%s: unknown kind %q\n", dir, kind)
		os.Exit(1)
	}
	if expected == "" {
		fmt.Fprintf(os.Stderr, "%s: missing or malformed sha256 in fixture.toml\n", dir)
		os.Exit(1)
	}

	body, err := os.ReadFile(filepath.Join(dir, "account.json"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "%s: %v\n", dir, err)
		os.Exit(1)
	}
	sum := sha256.Sum256(body)
	actual := hex.EncodeToString(sum[:])
	if actual != expected {
		fmt.Fprintf(
			os.Stderr,
			"%s: sha256 mismatch: sidecar says %s, bytes say %s\n",
			dir, expected, actual,
		)
		os.Exit(1)
	}

	fmt.Printf("%s: ok (%s)\n", dir, actual)
}
```

Run it from the repository root:

```bash
go run verify_digest.go fixtures/default-plain
```

## Synthetic fixtures

A fixture with `kind = "synthetic"` is authored, not captured. The schema forbids
`source_url`, `captured_at`, `ledger`, `horizon_version`, and `sha256` on synthetic
fixtures. Its `scenario` starts with `synthetic:`.

Both examples report that a synthetic fixture has no digest and return success. Do not
add a `sha256` key to a synthetic fixture. `validate.py` rejects synthetic fixtures
that carry provenance keys.

## Mismatch handling

Treat a digest mismatch as a failure. Do not ignore it and do not edit the sidecar to
match the new bytes.

`validate.py` reports a mismatch as:

```text
fixtures/<id>: sha256 does not match account.json (bytes say <first twelve hex>...)
```

A malformed digest is reported as:

```text
fixtures/<id>: sha256 '<value>' is not 64 lowercase hex characters
```

The examples exit non-zero on a mismatch, unknown kind, missing sidecar, or malformed
digest. A missing `account.json` also exits non-zero for a captured fixture; synthetic
fixtures return before reading that file. For a captured fixture, recover the correct bytes
with `git checkout -- fixtures/<id>/account.json` or re-capture with
`tools/capture.py --update`. Never change `sha256` by hand to hide a difference.

## Troubleshooting

- **`sha256 mismatch`:** Either the bytes of `account.json` changed, or the sidecar
  `sha256` value is incorrect or corrupted. Check `git diff` for edits, line ending
  changes, trailing whitespace, or a missing final newline. The digest is calculated over
  the raw bytes.
- **`sha256 is not 64 lowercase hex characters` / `malformed sha256`:** Check for
  uppercase letters, a short value, extra quotes or spaces, or a missing `sha256` line
  in a captured fixture.
- **`synthetic fixture, no sha256 to verify`:** This is expected for `kind = "synthetic"`.
  Synthetic fixtures have no digest.
- **`unknown kind`:** `kind` must be `captured` or `synthetic`.
- **TOML parse error:** Check that `fixture.toml` is valid flat TOML. `python3 validate.py`
  reports the exact line and column. Python's `tomllib` requires Python 3.11 or later.
- **CRLF, BOM, or trailing whitespace problems:** `validate.py` rejects sidecars with CRLF
  line endings, a UTF-8 byte order mark, or trailing whitespace. Save files as UTF-8
  without a BOM, use LF line endings, and end files with a newline.
- **File not found:** Pass the fixture directory itself (for example
  `fixtures/default-plain`), not the repository root. The directory must contain both
  `account.json` and `fixture.toml`.
- **A digest check passes but the corpus validation fails:** The digest check covers
  `account.json` only. Run `python3 validate.py` to check the full sidecar, shapes,
  root documents, and provenance fields.
