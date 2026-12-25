# Analysis: `vincanger/linkly-api-mcp-cli`

**Source:** `https://github.com/vincanger/linkly-api-mcp-cli/` (bare repo
link). Given directly after an earlier upload of the same project
(`linkly-api-mcp-cli-main.zip`) arrived as a 0-byte empty file — the link
is the real, working source for that failed upload.

## Measured before reading for meaning

Cloned fresh (`git clone --depth 20`), HEAD `4d639a456eb49130e39a5b921e0acd4ad41bfaa8`.
MIT licensed. A real, substantial Wasp (`wasp: { version: "^0.26.0" }`)
full-stack TypeScript app: ~150 source files under `src/`, a Prisma schema,
three Postgres migrations, a separate `cli/` package, a Playwright `e2e/`
suite, and a `docs/blog/` directory holding the actual draft blog post this
repo is written to accompany ("How to make your app usable by AI agents
(MCPs, APIs, CLIs)").

## What this is

**Linkly**: a small link shortener that counts clicks — not interesting in
itself. The repo's actual purpose, stated directly in its own README, is to
be the worked example behind a Wasp.sh blog post's central claim: build one
service layer (plain functions), then expose it through a dashboard, a REST
API, an MCP server, and a CLI as thin adapters over the same functions —
"put most of your care into the MCP server... use the API for code that
runs on its own... a CLI probably isn't necessary, unless agents need to
work with local files."

## Verified, not assumed

- **`@modelcontextprotocol/server`** — the repo pins `~2.1.0`. Confirmed
  real and current via `npm view` (published versions run through `2.6.0`
  as of this analysis) and by downloading the exact pinned version
  (`npm pack @modelcontextprotocol/server@2.1.0`) and reading its real
  `.d.mts` type definitions directly, rather than trusting the repo's
  import statements at face value: `createRequestStateCodec`,
  `inputRequired` (with a real `.elicitUrl()` builder), `inputResponse`,
  `CLIENT_CAPABILITIES_META_KEY`, `ElicitRequestURLParams`,
  `UrlElicitationRequiredError` all exist verbatim as real exports of the
  official Anthropic, PBC `modelcontextprotocol/typescript-sdk` package.
- **MCP protocol revision `2026-07-28`** — the repo's own code comment in
  `src/mcp/confirmations.ts` cites this exact date for "URL-mode
  elicitation." Confirmed directly inside the downloaded package's own
  bundled source (`grep -o '"20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]"'` against
  the real chunk files) — both `"2025-11-25"` (the prior revision) and
  `"2026-07-28"` appear as real, literal protocol-version strings in the
  SDK's own code, alongside a type comment reading "Removed from the spec
  by #2891 (2026-07-28)" for the predecessor mechanism this one replaced.
  Not invented terminology.
- **Client ID Metadata Documents (CIMD)** — `src/oauth/cimd.ts` implements
  an OAuth flow where `client_id` is itself an HTTPS URL serving a JSON
  metadata document, with no pre-registration or allowlist (the consent
  screen is the only boundary). Confirmed real via web search: this is
  `draft-ietf-oauth-client-id-metadata-document`, an active IETF OAuth
  working-group Internet-Draft (revision -03, dated November 2026) —
  genuinely current, co-authored by Aaron Parecki and Emelia Smith per
  IETF 126 meeting materials. One honest caveat worth stating: it is still
  an Internet-Draft with intended Standards Track status, not a finalized
  RFC — the spec could still change before it's done, though Linkly's own
  comments never overclaim its status. `redirectUriMatches()` separately
  and correctly implements RFC 8252 §7.3's loopback-redirect-port-wildcard
  rule (exact match required everywhere except `http://127.0.0.1:*` /
  `http://localhost:*`, which match regardless of port).
- **SSRF guards** (`src/oauth/ssrf.ts`) — since CIMD means fetching a URL
  chosen by whoever starts an OAuth flow, the real guard checks the
  DNS-resolved address *after* resolution, at connect time, specifically to
  defeat DNS-rebinding attacks that would otherwise slip past a
  pre-resolution check; it blocks the cloud-metadata endpoint
  (`169.254.169.254`) alongside the standard private/loopback/link-local
  ranges. Careful, correct engineering, credited directly — the same class
  of "actually thought about the attack" finding this project has credited
  before in REA's Go buildinfo parser and Scrapling's `_sanitize_for_ai`.

## The real finding: three hand-written drift checks, one generalizable pattern

The repo's own test suite — `src/mcp/parity.test.ts`, `tests/
cliParity.test.ts`, `tests/destructiveFlags.test.ts` — writes the identical
shape of check three times over, once per adjacent surface pair in the
Wasp-operations → MCP-tools → CLI-commands chain:

1. A real source list of identifiers, derived by grepping the actual source
   files (`waspOperationNames()` walks every `.wasp.ts` file for
   `query(name`/`action(name` matches — never typed from memory).
2. A hand-maintained map from each source id to a real target id, or an
   explained exclusion string (`"dashboard-only: consent has to come from
   the human, not from the app asking for access"`).
3. Three directional assertions — every source id is mapped, and *only*
   real source ids are mapped (`expect(waspOperationNames()).toEqual(
   Object.keys(OPERATION_COVERAGE).sort())`, an exact-set comparison in
   both directions, not a subset check); every non-excluded mapped value
   really exists on the target side; every target id is accounted for by
   the map or a separate, named exception list (`MCP_ONLY_TOOLS`).

`destructiveFlags.test.ts` adds a fourth, different kind of check on top of
the same three-surface chain: agreement of a *safety-relevant boolean
property* — OpenAPI's `x-destructive`, the MCP tool's `destructiveHint`,
the CLI command's `--yes` requirement — for the same operation across all
three surfaces, not merely "does this exist everywhere" but "do all three
sides agree on what it means." Only `deleteLink`/`delete_link`/`links
delete` is destructive; every other row agrees at `false` on all three
surfaces, confirmed directly from `src/links/openapi.ts` and
`src/links/mcp.ts`.

A real, important asymmetry, found by reading `cliParity.test.ts` closely
rather than assuming all three surface pairs need identical treatment: it
never does full reverse accounting of CLI commands. `cli/src/manifest.ts`'s
real `COMMANDS` array has two entries, `auth login` and `auth logout`, with
`tool: null` — legitimate CLI-only commands with no backing MCP tool,
because the CLI has its own concern (storing an access token locally)
beyond being a thin client of tools. The real test suite correctly never
requires every CLI command to trace back to a tool.

## Checked `/builds/` first

Nothing in this project's existing portfolio does this specific thing.
`agent-plugin-conformance` validates one manifest against the real Agent
Plugins spec; `skill-md-validator` validates one file's own frontmatter;
`okf-navigator`'s `drift_check.py` checks a documentation artifact against
a real import graph — all single-artifact-vs-reality checks, not
N-independently-maintained-surfaces-vs-each-other.

## Built: `/builds/surface-coverage-guard/`

A standalone, dependency-free Python reimplementation of the generalized
pattern: `check_source_coverage` / `check_mapped_targets_exist` /
`check_target_accounting` (the three directional checks, composed as
`audit_coverage()`) plus `check_property_agreement` /
`check_property_agreement_batch` (the fourth, boolean-agreement check).

Proven against two real, independent sources rather than synthetic
fixtures alone:

1. **Linkly's own real data** (`OPERATION_COVERAGE`, `MCP_ONLY_TOOLS`,
   `TOOL_TO_CLI`, the real destructive-flags table) reproduced verbatim
   from the cloned repo — running this module's checks reaches the same
   clean, zero-finding verdict the real, passing TypeScript test suite
   reaches.
2. **This project's own real three-way asymmetry**, confirmed by directly
   grepping the real files rather than trusting `CLAUDE.md`'s own prose
   description of the decision: `builds/trading-jarvis/
   jarvis_orchestrator.py` exposes exactly 3 Claude tools;
   `builds/prop-firm-mcp-server/server.py` exposes 5 real MCP tools (those
   3, plus `prop_firm_compare_sizes` and the app-only
   `prop_firm_refresh_compare_sizes`); `builds/trading-jarvis/
   run_strategy.py` has exactly 4 `--prop-*` action flags. This module
   correctly reads that real, deliberate asymmetry as clean once the real
   exclusion reasons are supplied, rather than manufacturing a false
   "drift" finding against a design decision this project already made on
   purpose.

Both real-data test classes also carry a planted-drift test (a renamed
tool, a new operation with no coverage-map entry, a new Claude tool never
wired into the real MCP server, a flipped `destructiveHint` with no
matching OpenAPI update) proving the detector actually fires on a
real-shaped regression, not just that it stays quiet on data already
correct. 29/29 tests pass; no bug found in this build's own first draft,
stated plainly rather than manufactured.

## Deliberately not built

CIMD and the SSRF guard are tightly coupled to Linkly's own Prisma-backed
OAuth server — nothing generalizable beyond "read the real IETF draft."
URL-mode elicitation is a real feature of the official
`@modelcontextprotocol/server` package anyone can install directly — a
reimplementation here would just be a worse copy of the real SDK. A live,
Docker/Postgres-backed run of Linkly itself wasn't attempted — extracting
the test pattern didn't need it. Wiring `surface-coverage-guard` into this
project's own trading-jarvis / prop-firm-mcp-server / run_strategy.py as a
committed, standing regression test (rather than a one-off proof run this
round) is a natural next move, left unbuilt this round.
