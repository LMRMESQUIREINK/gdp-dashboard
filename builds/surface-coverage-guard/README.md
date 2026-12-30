# surface-coverage-guard

A generalized cross-surface coverage/drift checker, extracted from reading
[`vincanger/linkly-api-mcp-cli`](https://github.com/vincanger/linkly-api-mcp-cli)
(MIT) — a real Wasp app that's the example repo for a Wasp.sh blog post on
making an app usable by AI agents (MCP server, REST API, CLI, all thin
adapters over one service layer).

## Why this is different from what's already in `/builds/`

Checked `/builds/` first: `agent-plugin-conformance` validates one manifest
against a spec, `skill-md-validator` validates one file's frontmatter,
`okf-navigator`'s `drift_check.py` checks a documentation artifact against a
real import graph. None of them do what this module does: given the **same
logical operation exposed through several independently-maintained
surfaces** (a Claude-tool list, a REST API, an MCP server's tool registry, a
CLI's argparse flags, ...), verify every surface stays in sync with every
other — not by re-deriving one from another, but by checking a
hand-maintained map against the real identifiers on both sides.

## The source: three real tests, one pattern, written by hand three times

Linkly's own test suite (`src/mcp/parity.test.ts`, `tests/cliParity.test.ts`,
`tests/destructiveFlags.test.ts`) writes the identical shape of check three
times, once per adjacent surface pair:

1. A **source list** of real identifiers, derived from the real source files
   (grepping `.wasp.ts` files for `query(name`/`action(name`, not typed from
   memory).
2. A **hand-maintained map** from each source id to either a real target id,
   or an explained exclusion string (`"dashboard-only: consent has to come
   from the human, not from the app asking for access"`).
3. Three directional assertions: every source id is mapped (and only real
   source ids are mapped — `expect(waspOperationNames()).toEqual(Object.keys(
   OPERATION_COVERAGE).sort())`), every non-excluded mapped value really
   exists on the target side, and every target id is accounted for by the map
   or a separate, named exception list (`MCP_ONLY_TOOLS`).

`destructiveFlags.test.ts` runs a fourth, different kind of check on top:
agreement of a **safety-relevant boolean property** (OpenAPI's
`x-destructive`, the MCP tool's `destructiveHint`, the CLI command's `--yes`
requirement) across three surfaces for the same operation — not just "does
this exist on both sides" but "do both sides agree on what it means."

This module is that pattern written once: `coverage_map.py`'s
`check_source_coverage` / `check_mapped_targets_exist` /
`check_target_accounting` are the three directional checks, and
`check_property_agreement` / `check_property_agreement_batch` are the
fourth. `audit_coverage()` runs all three directional checks together, in
the order Linkly's own `it()` blocks run them.

## A real asymmetry, confirmed by reading the source, not assumed

Not every surface pair needs all three directional checks. Reading
`cliParity.test.ts` closely: it never does full reverse accounting of CLI
commands. `cli/src/manifest.ts`'s real `COMMANDS` array has two entries,
`auth login` and `auth logout`, with `tool: null` — legitimate CLI-only
commands with no backing MCP tool at all, because the CLI has its own
concerns (storing a token locally) beyond being a thin client of tools.
Forcing `check_target_accounting` on that pair would manufacture two false
positives for behavior the real test suite correctly treats as fine —
proven directly in `TestRealLinklyMcpToCli.
test_full_target_accounting_would_false_positive_on_auth_commands`, which
runs the stricter check anyway and shows exactly what it would (wrongly)
flag. Which checks apply to a given surface pair is a property of whether
that target surface is meant to be a strict mirror of the source, or is
allowed its own extras — a judgment call for whoever wires this module up,
not something it can infer automatically.

## Proven against two real, independent sources, not synthetic fixtures alone

1. **Linkly's own real data**, reproduced verbatim from the cloned repo
   (`tests/fixtures.py`'s `LINKLY_*` constants): the real 19 Wasp operation
   names, the real 19-entry `OPERATION_COVERAGE` map, the real 11 MCP tool
   names and the real 4-entry `MCP_ONLY_TOOLS` exception list; the real
   `TOOL_TO_CLI` map and the real 12 CLI commands (10 tool-backed + 2
   `auth`-only); the real 10-row OpenAPI/MCP/CLI destructive-flag table
   (only `deleteLink`/`delete_link`/`links delete` is destructive — confirmed
   directly from `src/links/openapi.ts` and `src/links/mcp.ts`). Running
   this module's checks against that real data reaches the same clean
   (zero-finding) verdict the real, passing TypeScript test suite reaches.

2. **This project's own real three-way asymmetry**, confirmed by directly
   grepping the real files (not assumed from `CLAUDE.md`'s own prose
   description of the decision): `builds/trading-jarvis/
   jarvis_orchestrator.py` exposes exactly 3 Claude tools
   (`prop_firm_size_check`, `prop_firm_session_report`,
   `prop_firm_pass_probability`); `builds/prop-firm-mcp-server/server.py`
   exposes 5 real MCP tools (those 3, plus `prop_firm_compare_sizes` and the
   app-only `prop_firm_refresh_compare_sizes`); `builds/trading-jarvis/
   run_strategy.py` has exactly 4 `--prop-*` action flags. This is a real,
   already-deliberate asymmetry this project made in earlier rounds
   (`prop_firm_compare_sizes` was "deliberately CLI-only, not added as a
   fourth Claude tool" per `CLAUDE.md`'s own status log) — this module
   correctly reads it as clean, not as drift, once the real exclusion
   reasons are supplied.

Both real-data test classes also include a **planted-drift** test (renaming
a tool in one surface without updating the map, adding an operation with no
coverage-map entry, adding a Claude tool never wired into the real MCP
server, flipping one tool's `destructiveHint` without updating its OpenAPI
flag) — proving the detector actually fires on a real-shaped regression,
not just that it stays quiet on data that's already correct.

## What's real and well-engineered elsewhere in Linkly, credited but not rebuilt

- **CIMD** (`src/oauth/cimd.ts`) — Client ID Metadata Documents, where the
  OAuth `client_id` is itself an HTTPS URL serving the client's own JSON
  metadata, so any client can connect with no pre-registration or allowlist.
  Confirmed real and current via web search: `draft-ietf-oauth-client-id-
  metadata-document`, an active IETF OAuth working-group Internet-Draft
  (revision -03, Nov 2026) — still Standards Track, not yet a finalized RFC,
  a real caveat the repo's own comments don't overclaim past. Linkly's
  `redirectUriMatches()` also correctly implements the separate,
  correctly-cited RFC 8252 §7.3 loopback-port-wildcard redirect rule.
- **URL-mode elicitation** (`src/mcp/confirmations.ts`) — a destructive
  action (deleting a link) returns `confirmation_required`, and a client
  that declares it can open URLs gets asked to open the confirm page itself
  rather than being handed a bare link to relay. Verified directly against
  the real, official `@modelcontextprotocol/server` npm package (Anthropic,
  PBC) at the exact version Linkly pins (`~2.1.0`): `createRequestStateCodec`,
  `inputRequired.elicitUrl`, `inputResponse`, `CLIENT_CAPABILITIES_META_KEY`,
  and the real MCP protocol revision `2026-07-28` (alongside the older
  `2025-11-25`) all exist verbatim in the downloaded package's own type
  definitions — not invented terminology, a real, very recent SDK feature
  used correctly.
- **SSRF guards** (`src/oauth/ssrf.ts`) — the CIMD mechanism means fetching
  an HTTP request to a URL chosen by whoever starts an OAuth flow; the guard
  checks the DNS-resolved address at connect time (after resolution, not
  before), specifically defeating DNS-rebinding bypasses, and blocks the
  cloud-metadata endpoint (`169.254.169.254`) alongside the usual private
  ranges.

None of these three were reimplemented here: CIMD and the SSRF guard are
tightly coupled to Linkly's own Prisma-backed OAuth server (nothing to
generalize beyond "read the real IETF draft if you're building this"), and
URL-mode elicitation is a real SDK feature available to anyone who installs
`@modelcontextprotocol/server` directly — a reimplementation would just be a
worse copy of the real package.

**Update, a later round**: the DNS-rebinding-safe pinning pattern named
above as "nothing to generalize" was, in fact, worth building once a
second, independently-specified real source gave a cleaner, non-OAuth-
coupled worked example — see `/builds/pinned-ssrf-guard/`, built from
ArchFlow's own `codegraph/sources.py` (a repository-clone SSRF guard),
proving the same pattern this note first credited here.

## Tests

```
python3 -m unittest discover -s tests -v
```

29/29 pass. No bug found in this build's own first draft — every test
passed on the first real run, stated plainly rather than manufactured.

## Wired into `/builds/trading-jarvis/` as a standing regression test

Done the same day this build shipped. `coverage_map.py` was copied in
unmodified, and `/builds/trading-jarvis/test_surface_coverage.py` turns
this README's one-off proof into a standing check: every real source
list is now read from the live artifact on every run (a real
`import jarvis_orchestrator`, a real `prop-firm-mcp-server/
test_client.py` grep, a real `run_strategy.py --help` subprocess call)
rather than the hand-copied fixtures this README's own proof used. A
planted-drift test (a renamed tool with a stale map entry) confirms the
detector still fires in that real context. 7/7 checks pass; see that
build's own README for the full write-up.

## Deliberately not built

- A live `wasp compile`/Postgres-backed run of Linkly itself (needs Docker +
  a Wasp toolchain this round didn't need to install to extract the
  pattern).
- Auto-deriving a coverage map from source (e.g. walking two ASTs and
  guessing a correspondence) — the whole point of Linkly's own design is
  that the map is **hand-maintained and reviewed**, so a drift between the
  map and reality is a real signal a human needs to see, not something to
  paper over with inference.
