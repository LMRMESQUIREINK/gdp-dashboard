# ArchFlow -- analysis

Source: a bare zip upload, `ArchFlow-main.zip` (sha256
`2ea10220af5c861993e8fd4afb0ab6a566757fe002eb1f25c84ee8067fd743a9`,
9,441,247 bytes, 426 files, 16MB extracted), plus a blog post URL
(`blog.gopenai.com/archflow-ai-native-system-architecture-platform-
e514939b31e2`) crediting Narender Keswani's real GitHub project,
"ArchFlow: AI-Native System Architecture Platform."

## Measured first

The real repo, `narender-rk10/ArchFlow`, is confirmed live and actively
maintained via `git ls-remote` (dependabot branches, a real current
HEAD commit `974183c2...`) -- not a one-off upload. The LICENSE file
is **CC BY-NC-ND 4.0** (Attribution-NonCommercial-NoDerivatives),
copyright Narender Keswani, matching the blog's own credit exactly
("All Acknowledgment, Credits & Copyrights: Narender Keswani") -- no
misattribution here, unlike several earlier sources this project has
checked. This is a materially stricter license than most sources this
project analyzes (MIT/Apache-2.0): no derivatives may be distributed,
no commercial use. The build below is an **independent
reimplementation** of one security PATTERN, built from understanding
it and written in its own structure/names -- not a copy of ArchFlow's
own code -- consistent with how this project has always worked from
every license tier, applied with extra care given the explicit
NoDerivatives term.

## Credited: every specific, checkable claim in the blog held up exactly

- **"49 MCP tools"** -- grepped directly: `backend/archflow/mcp_remote.py`
  (the real OAuth 2.1-protected Streamable HTTP MCP server) has exactly
  49 `@mcp.tool()` decorators. A separate, smaller stdio server
  (`mcp_server.py`) has 22 -- the blog's figure matches the real,
  full-featured remote server exactly, not the thinner one.
- **"10 AI providers via LiteLLM"** -- `backend/archflow/ai_providers.py`'s
  real `PROVIDERS` dict has exactly 10 entries (gemini, anthropic,
  openai, openrouter, mistral, groq, deepseek, xai, azure,
  openai_compatible). A real understatement within that exact figure,
  the less common direction: `openrouter` alone is "hundreds of models,
  one key," and `openai_compatible` covers any OpenAI-shaped endpoint
  (Ollama, vLLM, LM Studio, a LiteLLM proxy) -- so the real reach is far
  broader than "10" suggests, while the headline count is still exact.
- **All five named security mechanisms checked directly against code,
  not just read from the blog's prose**: scrypt password hashing
  (`users.py`), HttpOnly/SameSite=Lax session cookies (`users.py`/
  `accounts.py`/`sso.py`), a trusted-`Origin` CSRF check (`authz.py`/
  `main.py`/`users.py`), AES-256-GCM-encrypted org AI keys keyed by
  `ARCHFLOW_SECRET_KEY` (`accounts.py`/`compliance.py`/`integrations.py`/
  `jira.py`), SHA-256-hashed OAuth codes/API tokens (`auth.py`/
  `integrations.py`/`jira.py`/`diagrams.py`/`collab_sync.py`), real
  configurable trace redaction (`ARCHFLOW_TRACES=full|metadata|off`,
  `ARCHFLOW_TRACE_RETENTION_DAYS`, default 30, in `observability.py`).
- **Repository-analysis SSRF protection, read in full, the source of
  this round's build** (`backend/archflow/codegraph/sources.py`, 215
  lines): a real DNS-rebinding-safe guard -- resolve once, require
  EVERY resolved address public, then pin the actual `git clone`
  connection to that one validated IP via `-c
  http.curloptResolve=host:port:[ip]`, failing closed on a git older
  than 2.37 (the first release supporting that flag) unless an operator
  explicitly accepts the risk -- plus a separate subprocess worker
  (`codegraph/worker.py`) with its own documented timeout
  (`ARCHFLOW_CODEGRAPH_TIMEOUT`, default 600s), confirming the blog's
  "runs in a worker process" claim exactly.
- **OpenSpec hand-off is real, not reimplemented by ArchFlow itself**:
  `backend/openspec/package.json` pins the actual, independent npm
  package `@fission-ai/openspec@1.16.0`, invoked by
  `backend/archflow/openspec_service.py` -- an honest architecture
  (shelling out to the real upstream tool) rather than a from-scratch
  reimplementation claimed as something it isn't.
- **Slack notifications are real** -- `integrations.py` implements a
  genuine outgoing-webhook mechanism to `hooks.slack.com`/Microsoft
  Teams, sent in the background, never blocking the action that
  triggered them.

## The central finding: the blog's single most vivid example overstates what's built

Step 1 of the blog's own worked example: *"Capture requirements from
web chat, Slack, Telegram, WhatsApp, or a Google Meet call where the
ArchFlow agent listens, asks questions and updates the canvas live
while sharing it on screen."* Checked against the real code, component
by component, not assumed from the prose:

- **Web chat** -- real (`chat.py`, `DesignChat.tsx`). Confirmed.
- **Slack** -- real only as **outbound** notification (`integrations.py`'s
  webhook mechanism, "tell the org's channels about an event"). Grepped
  the whole backend for any inbound webhook route: the ONLY two that
  exist anywhere are both for Jira (`jira_sync.py:479`,`:495`). There is
  no inbound Slack listener, no conversational capture channel.
- **Telegram and WhatsApp** -- not real ArchFlow intake or notification
  channels at all. Every hit for either term in the whole codebase
  resolves to one of two places: `catalog.py`'s `"saas-whatsapp"` entry
  (a **drawable architecture-diagram component** representing a
  third-party service a DESIGNED SYSTEM might use) and `chat.py`'s
  architecture-template scaffolding ("WhatsApp / Telegram / Slack:
  Chat-based access through webhooks" as a proposed NODE in a generated
  diagram) -- both describe systems ArchFlow helps a user DESIGN, never
  a way to talk TO ArchFlow itself.
- **Google Meet, "listens... live while sharing it on screen"** -- the
  real mechanism, `meetings.py`, is asynchronous: upload a transcript
  or recording FILE (WebVTT/SRT/plain-text/Markdown/.docx exports, or
  an audio/video recording transcribed after the fact), propose
  requirements/decisions/action items from it, and -- the module's own
  docstring states this explicitly -- *"Nothing is applied by the
  upload"* until a human reviews and clicks accept. There is no
  real-time meeting-join, no live transcription stream, no live screen-
  share presence anywhere in the codebase.

Four of the blog's five named "live capture" channels, checked
individually, turn out to be either outbound-only, non-existent as an
ArchFlow-facing channel at all, or asynchronous upload-and-review
rather than the live, in-the-room agent presence the sentence
describes. This isn't a small imprecision -- it's the blog's own
headline illustration of the product's core pitch.

## A secondary, lighter-checked finding

Step 8's claim, *"MCP everywhere: everything the UI can do, an MCP
client... can do,"* doesn't hold at a simple count level: the real
backend has 190 REST endpoints (`grep -c` across every `@router.`/
`@app.` decorator) against 49 MCP tools -- roughly 4:1. Not every
endpoint maps to a distinct "thing a user can do" (many are CRUD sub-
operations), so this isn't a precise refutation, just evidence the
claim is a simplification rather than a literal one-to-one mapping
(SSO configuration, compliance checks, org/billing administration,
comments and live presence are plausible UI-only surfaces with no
obvious MCP-tool equivalent found in `mcp_remote.py`'s own 49).

## Credited but not built: the operation/versioning pipeline

`backend/archflow/ops.py`'s real mutation pipeline -- atomic op
batches (every op in a batch succeeds or none do), `base_rev`-gated
optimistic concurrency per FIELD (a batch is rejected with a
`ConflictError` only if a touched field changed to a DIFFERENT value
since the client's last-seen revision, not on any unrelated change),
soft-delete/restore/purge lifecycle for requirements, and "stale link"
tracking (a component's link to a requirement becomes stale when the
requirement changed after the component's own review) -- is a genuinely
well-specified mechanism, read in full and credited directly. Not
built this round: the SSRF/DNS-pinning finding below is the sharper,
more novel, and more clearly-scoped-gap candidate; a second build from
the same source in one round would be disproportionate.

## Built: `/builds/pinned-ssrf-guard/`

Checked `/builds/` first: an earlier round
(`/builds/surface-coverage-guard/README.md`) had already found and
credited this exact DNS-rebinding-safe-pinning pattern once, in a
different real source (Linkly's own `src/oauth/ssrf.ts`), but
explicitly left it unbuilt (*"None of these three were reimplemented
here"*). ArchFlow's `sources.py` is a second, independently-specified,
fully concrete worked example of the same pattern -- the standalone,
tested implementation this project's own portfolio was still missing.
A standalone, dependency-free Python reimplementation (not copied, per
the CC BY-NC-ND NoDerivatives term): host-and-every-resolved-address
public-IP validation, a `PinnedTarget` type whose own `pinned_connect()`
signature makes re-resolution structurally impossible (confirmed via
`inspect.signature()`), a pinned raw-HTTP GET preserving the real
`Host` header, and a `git clone` command builder matching ArchFlow's
own documented flag construction and version gate (git's own CLI
flags being its documented public interface, not ArchFlow's creative
expression).

Proven with the demonstration that actually matters, not just plausible
design: two real local TCP servers and a resolver stub that answers
differently on a second call (exactly what a rebinding DNS server
does) show the module's own pinned path always reaches the legitimate
server, while a **naive, re-resolving** approach built in the same test
-- the real mistake this module's design avoids -- genuinely lands on
the attacker's server the moment it makes that second resolver call.
30/30 checks pass, stable across 5 repeated runs. Three real issues
found and fixed in this round's own test suite (not the module, each
caught by actually running the tests): an assertion for a port
restriction the module deliberately doesn't enforce, a rebinding demo
that first tried routing a loopback test-server address through the
module's own (correctly strict) full validation, and a genuine
`ConnectionRefusedError` from reusing single-accept test servers across
two separate demonstrations. Full write-up, including the deliberate
more-permissive-than-ArchFlow port design choice and what's honestly
left unbuilt (TLS/SNI, a live end-to-end pinned git clone), in
`/builds/pinned-ssrf-guard/README.md`.
