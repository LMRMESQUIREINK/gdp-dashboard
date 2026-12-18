---
type: Module
title: policy/egress_gateway.py
description: EgressPolicy / check_destination / gated_fetch -- Google Cloud Agent Gateway's confirmed default-deny egress destination allow-list, applied before any outbound call.
generated: { by: process:claude-code-session, at: 2026-12-07T00:00:00Z }
verified:
  - { by: process:grep-import-scan, at: 2026-12-07T00:00:00Z }
status: stable
stale_after: 2027-03-07T00:00:00Z
---
# policy/egress_gateway.py

`check_destination()` is default-deny: an empty `EgressPolicy` blocks
every destination, matching Google Cloud's own real Agent Gateway
("by default, all connections are blocked unless an explicit IAM
policy grants access" -- confirmed directly against Google Cloud's
documentation, not assumed from the source article alone).
`gated_fetch()` wraps a real network-call function so a denied
destination never reaches it at all -- proven with a call counter, not
just documented as the intent. A real, machine-confirmed leaf: no
other module in this repo imports it yet, and it imports nothing of
its own beyond the stdlib (`urllib.parse`).

## Consumers

None in this repo yet.
