# Deep analysis: `neo4j-labs/llm-graph-builder` ("Knowledge Graph Builder")

**Source**: a bare zip upload, `llm-graph-builder-main.zip` (sha256
`88b93722fa7bd3ffaa55cb7b501529941a5b2eed5c78191659a53d74d130622b`, 358
files, 19MB extracted), no accompanying instruction. Per this project's
established bare-upload convention, the upload itself is the instruction.

## Measured, before reading for meaning

- `LICENSE` is a plain, unmodified Apache License 2.0.
- `README.md`'s own banner states: "This is an experimental Neo4j Labs
  project and not part of Neo4j's supported product lineup" — a Neo4j
  Labs product disclaimer present and visible, not buried.
- Confirmed real and currently active via a live fetch of
  `github.com/neo4j-labs/llm-graph-builder`: HTTP 200, no archived
  notice, Apache-2.0, **5.4k stars, 888 forks, 32 watchers, 1,362
  commits on `main`, 38 open issues, 24 open pull requests** — a real,
  substantial, actively-maintained production-oriented project, not a
  toy or an abandoned snapshot.
- Backend is FastAPI + LangChain (`backend/requirements.txt` pins
  `langchain==1.4.5`, `langchain-anthropic==1.7.6`, `fastapi==0.143.0`,
  among 11 named LLM-provider integrations: OpenAI, Gemini, Diffbot,
  Azure OpenAI, Anthropic, Fireworks, Groq, Amazon Bedrock, Ollama,
  DeepSeek, and any OpenAI-compatible base URL).
- Backend source is compact relative to the README's scope: 36 Python
  files, 6,968 total lines across `backend/src/` plus `score.py`
  (1,270 lines) and `main.py` (995 lines) — genuinely readable in full
  rather than a huge monorepo needing a narrower slice chosen up front.

## The central finding: a real, currently-shipping DNS-rebinding SSRF gap

`backend/src/shared/common_fn.py:110-163` implements the repo's own
named SSRF defense for its web-page ingestion source — read in full,
not summarized from a docstring:

```python
def is_public_ip(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    return not (ip.is_private or ip.is_loopback or ip.is_link_local
        or ip.is_multicast or ip.is_reserved or ip.is_unspecified)

def assert_public_http_url(url: str):
    p = urlparse(url)
    ...
    addrinfo = socket.getaddrinfo(p.hostname, None)
    resolved_ips = {sockaddr[0] for _, _, _, _, sockaddr in addrinfo}
    if not resolved_ips or not all(is_public_ip(ip) for ip in resolved_ips):
        raise ValueError(f"Access to internal addresses is blocked: {p.hostname}")

def fetch_public_url(url, session=None, max_redirects=5, **kwargs):
    for _ in range(max_redirects + 1):
        assert_public_http_url(current_url)             # validation-time lookup
        response = session.get(current_url, allow_redirects=False, **kwargs)  # connection-time lookup
        ...
```

This is a real, deliberate, well-intentioned SSRF guard — it correctly
blocks internal addresses, cloud metadata ranges, and loopback — but it
has the classic two-step **TOCTOU (time-of-check-to-time-of-use)
DNS-rebinding gap**: `assert_public_http_url` resolves the hostname
**once**, via its own fresh `socket.getaddrinfo()` call, to decide
whether the target is safe. It returns nothing a caller could connect
through — no pinned socket, no validated IP. The very next line,
`session.get(current_url, ...)`, is a plain `requests` call, which
performs its **own, completely independent** DNS resolution at connect
time (via `requests` → `urllib3` → `http.client` →
`socket.create_connection(host, port)` → a fresh
`socket.getaddrinfo(host, port)`), on every redirect hop including the
first. Two separate resolutions of the same hostname, with nothing
connecting them.

A real, malicious DNS server under an attacker's control can answer the
validation-time lookup with a genuine public IP (passing the check
cleanly) and the connection-time lookup — moments later — with an
internal/loopback/metadata address, routing the actual HTTP request
somewhere the validation step never saw. This is precisely the
DNS-rebinding attack class this project has already found and built
fixes for twice before, in two other real, unrelated codebases:

- Linkly's `src/oauth/ssrf.ts` (`/builds/surface-coverage-guard/`) —
  a correctly **pinned** implementation, credited.
- ArchFlow's `backend/archflow/codegraph/sources.py`
  (`/builds/pinned-ssrf-guard/`) — also a correctly pinned
  implementation, credited, and the direct source this project's
  `pinned_ssrf_guard.py` module was built from.

This is this project's **first real-world sighting of the actual
vulnerable pattern itself**, in a real, 5.4k-star, actively-maintained
production codebase — not a third correct implementation, but the
first broken one.

**Confirmed fully reachable, not a theoretical code path**:
`backend/src/document_sources/web_pages.py:19-45`'s
`get_documents_from_web_page(source_url)` passes a caller-supplied
`source_url` straight through to `fetch_public_url`. `backend/src/
main.py:185,370` wires this directly to `params.source_url` — a public
FastAPI request field read straight from the incoming request body in
`backend/score.py`, with no internal-only gate anywhere in front of it.
Grepped the whole backend for every call site of `fetch_public_url`:
exactly one real usage, confirming this isn't a one-off dead code path.

## A secondary finding, found with zero code changes: a stale "latest model" example

`README.md` tells a reader configuring Anthropic models:

> **Anthropic Models:** Use the latest Claude model in your config:
> `LLM_MODEL_CONFIG_ANTHROPIC_CLAUDE_4_7_OPUS="claude-opus-4-7,anthropic_api_key"`

Run through this project's own, already-built
`/builds/model-roster-staleness-checker/` with **zero code changes** —
its `litellm_extractor.extract_litellm_mentions()` already recognizes
the `provider/model`-shaped literal `"claude-opus-4-7,..."` string, and
`check_staleness()` against the tool's own dated catalog returns:

```
SUPERSEDED: 'claude-opus-4-7' (anthropic/opus (4, 7)) -- catalog records (5, 5) as
current as of 2026-11-03 (claude-api skill's cached model table).
```

`claude-opus-4-7` isn't just stale — it's two full generations behind
the real current Opus flagship (`claude-opus-5-5`), while the README's
own example sentence specifically labels it "the latest Claude model."
A real, checkable instance of exactly the staleness risk this project's
staleness checker was built to catch — the fourth or fifth real-world
confirmation of that tool working correctly on genuinely new material,
with no extension needed this round.

A related observation, not separately scored: the same README cites
**three different** Claude generations across its own examples in
different places (`claude-opus-4-7` labeled "latest" at line 127,
`anthropic_claude_4.5_haiku` in a table at lines 280/285, and
`_LLM_MODEL_CONFIG_ANTHROPIC_CLAUDE_4_5_SONNET`/`_HAIKU` in a full
env-var dump at line 330) — none of which is actually current. Likely
explained by the README's examples being written and updated
piecemeal across different rounds of edits rather than one single
inconsistency to fix, consistent with this project's prior "the repo
outgrew the article's/README's own snapshot" finding pattern
(`bytedance/deer-flow`, `morluto/rea`'s star counts).

## Credited

- The SSRF guard's **intent and most of its design are genuinely
  sound**: `is_public_ip()` correctly rejects the full set of unsafe
  address classes (private, loopback, link-local — which covers the
  cloud metadata address — multicast, reserved, unspecified);
  `assert_public_http_url` correctly checks **every** resolved address
  for a hostname, not just the first, closing the "mixed public/private
  DNS answer" variant of the attack; and `fetch_public_url` re-validates
  on **every redirect hop**, not just the initial URL — a real, correct
  defense against SSRF-via-redirect, a mistake many naive guards make.
  The gap found here is specifically the missing pin between validation
  and connection, not an absent or careless defense overall.
- The project's scope discipline is real: 11 named LLM providers, a
  real token-usage-tracking feature (`TRACK_USER_USAGE`,
  `get_remaining_token_limits`/`get_user_embedding_model` in
  `common_fn.py`), and multiple documented chat modes
  (`vector`/`graph_vector`/`graph`/`fulltext`/`graph_vector_fulltext`/
  `entity_vector`/`global_vector`) — a genuinely substantial, actively
  developed feature set behind the README's claims, not marketing over
  a thin implementation.

## Checked `/builds/` first

`/builds/kg-pipeline-toolkit/` (from an earlier, unrelated Fareed Khan
"KG-Pipeline" source) covers chunking/triple-extraction/graph
construction — a different domain from this round's finding, and not
duplicated. `/builds/pinned-ssrf-guard/` (from ArchFlow) and
`/builds/surface-coverage-guard/` (from Linkly) already implement and
test the fix for exactly this vulnerability class — the right move was
to **extend** `pinned-ssrf-guard` with a third, real-world case, not
build a fourth standalone SSRF module.

## Built: extended `/builds/pinned-ssrf-guard/`

`llm_graph_builder_repro.py` — a faithful, independently-written
reproduction of the real repo's own `is_public_ip`/
`assert_public_http_url` (the vulnerable validation logic, reproduced
in this project's own words per its standing convention even though
Apache-2.0 would permit literal copying) plus `fetch_public_url_naive_
get()`, a dependency-free stand-in for the real `fetch_public_url`'s
own two-step control flow (`requests`' internal connection path
reproduced with a direct `socket.create_connection(hostname, port)`
call — the same low-level primitive `requests`/`urllib3` itself calls
after its own internal `getaddrinfo`, so the reproduction is behaviorally
equivalent at the one layer that matters for this finding).

**Proven with the demonstration that actually matters**, extending the
existing test file rather than a new one: `socket.getaddrinfo` itself
is monkeypatched globally (the one function both the real
`assert_public_http_url` and the real `requests`/`urllib3` connection
path ultimately call), answering the first call (the validation-time
lookup) with a genuine-looking public address and the second call (the
connection-time lookup, triggered by `socket.create_connection`'s own
internal resolution) with a real local attacker server's address —
exactly what a rebinding DNS server does. The result:
`assert_public_http_url()` genuinely does not raise, and
`fetch_public_url_naive_get()` genuinely reaches the attacker's real
local TCP server, not a simulated one. A paired check immediately
after confirms the identical attack, run against this module's own
`validate_public_target()`/`pinned_connect()`, resolves the host
exactly once and pins to that single answer — the rebinding attacker
has no second lookup to exploit.

**The fix itself is wired in, not just proven**: `fetch_public_url_
fixed()` is a real, drop-in replacement for the real repo's vulnerable
`fetch_public_url` — built on `validate_public_target()`/
`pinned_http_get()`, re-validating and re-pinning fresh on every
redirect hop (matching the real function's own correct per-hop
re-check, credited above) rather than inheriting one pin across hops.
Run against the identical rebinding `socket.getaddrinfo` stub that
defeats the naive reproduction, it reaches the legit server every time,
making exactly one hostname lookup per hop.

39/39 checks pass, stable across 5 repeated runs. Three real bugs found
and fixed in this round's own test — not the module, not the source —
each caught by actually running it: (1) a standalone `assert_public_
http_url()` sanity check and the full `fetch_public_url_naive_get()`
demonstration initially shared one global call counter, so the
standalone check's own single call consumed what should have been the
full sequence's "call #1," making the full demonstration start on "call
#2" (the attacker answer) and fail validation immediately instead of
passing it and then being rebound at connect time — fixed by resetting
the counter between the isolated check and the full two-step sequence;
(2) proving `fetch_public_url_fixed()` resists the attack first landed
on the ATTACKER server and made TWO getaddrinfo calls, not one — not a
module bug, a test-mock bug: `pinned_connect()`'s own `socket.
create_connection((target.pinned_ip, target.port), ...)` call still
technically invokes `socket.getaddrinfo()` on the already-pinned,
literal numeric IP (CPython does this even for numeric addresses), and
the test's global monkeypatch counted that call the same as a real,
exploitable hostname lookup — fixed by making the mock host-aware: a
literal IP passes straight through to the real resolver (answered
instantly and locally, with no attacker DNS server ever consulted,
exactly as in a real deployment), and only a genuine hostname lookup
advances the rebinding sequence; (3) fixing (2) surfaced that a
`PinnedTarget`'s port always comes from the URL/scheme default, never
from whatever port a resolver's answer happens to carry (DNS resolves
addresses, not ports) — the test's two servers were each bound to their
own random ephemeral port, so even a correctly-rebound connection would
have hit the wrong port and failed with a plain
`ConnectionRefusedError` — fixed by binding both servers to the SAME
port on their own different loopback addresses (matching how a real
rebinding attack only ever varies the resolved address) and naming that
port explicitly in the request URL.

Full writeup and next moves: `/builds/pinned-ssrf-guard/README.md`.

## Deliberately not built this round

- A patch or PR against the REAL upstream repo — read-only clone/zip
  access only, consistent with this project's standing rule never to
  take that action unless explicitly asked. The fix itself is real and
  wired in (above), just not applied to the upstream file or
  submitted anywhere.
- A reimplementation of the token-usage-tracking or chat-mode features
  — both real and substantial, but neither has a checkable gap the
  README's own claims don't already accurately describe.
- Deeper verification of the "Neo4j 5.23+ required for `CALL (variable)
  { ... }` Cypher syntax" claim — plausible and specific, but checking
  it needs either a live Neo4j instance at two versions or a web search
  of Neo4j's own changelog, judged lower-value than the two findings
  already made this round.
