# Updating a vendored corpus

Pin a full Git commit while the corpus is pre-release. The commit identifies the
snapshot. Each fixture's `schema_version` tells a reader how to interpret its sidecar.
Two snapshots can both use version 1 and still give a test different inputs.

## Fixture identity and refreshes

Fixture IDs are immutable and never reused, even after removal. Keep the same
account, network and scenario under an ID. Give a different specimen a new ID.

Adding a fixture, correcting provenance or refreshing a capture changes the corpus
revision. For a refresh, run `tools/capture.py` with `--update` and the original ID,
account and network. The tool refuses an older last-modified ledger. An equal
ledger is allowed, so compare the bytes and SHA-256 even then. Review the new
account, sidecar, network root and root sidecar together. Run `python3 validate.py --report`
and record any shapes gained or lost before merging.

A pinned consumer can ignore unrelated additions. When adopting a new or changed
input, copy its account and sidecar from one commit along with the matching network
root and digest sidecar. Refresh other files you vendor if their bytes changed.
Verify digests, run validation on the snapshot, review expected results and update
the pin together. A metadata correction can matter even if the account digest holds.

## Schema changes

Follow [SCHEMA section 7](../SCHEMA.md#7-versioning). Document additive keys or labels
and update the validator before shipping data that uses them. Keep existing fixtures
valid. Strict readers that reject unknown keys must update before taking those files.

Increment `schema_version` to 2 for a renamed or removed key, a new requirement that
invalidates old files, changed label semantics or a change to the verbatim account
format. The validator must read both versions for one release cycle. Consumers should
reject unsupported versions explicitly and migrate their readers before re-vendoring.

## Release notes and retirement

Until releases are tagged, put consumer-facing notes in the PR and the
[roadmap changelog](../ROADMAP.md#7-changelog). Group changes under Added, Refreshed,
Deprecated, Removed or Schema. List affected IDs, old and new ledgers and digests for
refreshes, coverage changes, schema versions and any required migration. Cite the
previous pin so readers can compare snapshots.

Announce deprecation before removal. Keep the fixture available during the notice
period and state the reason, replacement ID if any and earliest removal revision.
Repeat the notice in the removal notes. Consumers that still need the old bytes
can keep their previous commit pin.
