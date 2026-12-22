# Why this corpus carries no expectations or rule ids

This repository stores objective chain data. It does not evaluate account configuration.

A fixture is a verbatim `GET /accounts/<id>` response plus a sidecar that records where it came from.
The sidecar records provenance such as the URL, capture time, `last_modified_ledger`, Horizon version, and SHA-256.
It does not record whether an account is well configured.

## What belongs here

- Cryptographic proof of a captured account response.
- Shape labels derived directly from the bytes.
- Provenance needed to verify the capture.

## What does not belong here

- Expected audit outcomes.
- Severity levels.
- Rule ids.
- Policy decisions.
- Compliance verdicts.

Those concerns belong to consumer engines such as Gauge and Airlock.
Gauge reads a real account and evaluates rules against it.
Airlock reads repositories.
This corpus provides inputs for those engines. It does not perform the evaluation.

## Why sidecars reject expectation fields

`validate.py` rejects unknown sidecar keys in `load_manifest()`.
This keeps sidecars from growing fields such as `expected_findings`, `severity`, or `compliance_rules`.
Adding such fields would require a schema change, not a new fixture.

See [README.md](../../README.md) section "What is here, and what it is not".
See [SCHEMA.md](../../SCHEMA.md) section 8, "What this schema does not do".
See [site/consumers.html](../../site/consumers.html) for the consumer integration contract.
