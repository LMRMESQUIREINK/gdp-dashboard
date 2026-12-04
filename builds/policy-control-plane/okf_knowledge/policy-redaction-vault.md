---
type: Module
title: policy/redaction_vault.py
description: Destination / RedactionTable / PIIVault / redact_record_for_destination -- the Blueprint's redaction-by-destination table with a request-scoped reversible-pseudonym vault.
generated: { by: process:claude-code-session, at: 2026-12-04T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-04T00:00:00Z }
status: stable
stale_after: 2027-03-04T00:00:00Z
---
# policy/redaction_vault.py

An unclassified field (no `FieldPolicy` entry at all) fails toward
`REDACT` at every destination, never `PASS_THROUGH` by default. A
`PIIVault` is request-scoped by construction -- each instance holds
only the tokens it minted itself, so a token from one request's vault
is structurally unresolvable through a different request's vault
instance; this is the one place the redaction mechanism is enforced by
object capability (whoever doesn't hold the vault instance cannot
resolve anything) rather than a permission check. A real,
machine-confirmed leaf: no other module in this repo imports it yet,
and it imports nothing of its own beyond the stdlib.

## Consumers

None in this repo yet.
