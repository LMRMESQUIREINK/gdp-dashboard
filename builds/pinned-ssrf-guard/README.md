# pinned-ssrf-guard

A standalone, dependency-free Python reimplementation of one concrete
security mechanism read directly from **ArchFlow** -- "AI-Native System
Architecture Platform" (a real, substantial FastAPI/React/Yjs/LiteLLM
codebase, 426 files, confirmed real and actively maintained via live
`git ls-remote` against `narender-rk10/ArchFlow`, CC BY-NC-ND 4.0 --
**no code copied**: this reimplements the same security PATTERN from
reading and understanding it, in this module's own structure and
names, never ArchFlow's own expression of it, consistent with that
license's NoDerivatives term).

Full source analysis: `/notes/archflow-analysis.md`.

**Extended with a third real-world case**: `neo4j-labs/llm-graph-
builder` ("Knowledge Graph Builder," a real, 5.4k-star, actively
maintained Neo4j Labs project) ships a real, currently-shipping SSRF
guard (`backend/src/shared/common_fn.py`'s `assert_public_http_url`/
`fetch_public_url`) with the EXACT DNS-rebinding TOCTOU gap this
module's own `pinned_connect()` design exists to close -- the first
real-world sighting of the actual VULNERABLE pattern itself, after two
prior sightings (Linkly, ArchFlow) of correct, pinned implementations.
See `llm_graph_builder_repro.py` and the "THIRD real-world case"
section of `test_pinned_ssrf_guard.py`, and the full write-up at
`/notes/llm-graph-builder-analysis.md`.

## The gap this closes in this project's own portfolio

An earlier round
(`/builds/surface-coverage-guard/README.md`'s "SSRF guards" finding,
reading `vincanger/linkly-api-mcp-cli`'s real `src/oauth/ssrf.ts`)
already found and credited this exact security pattern once --
checking a DNS-resolved address at connect time, not pre-resolution,
specifically to defeat DNS-rebinding -- but explicitly left it unbuilt:
*"None of these three were reimplemented here."* ArchFlow's
`backend/archflow/codegraph/sources.py` gives a second, independently-
specified, even more concrete worked example of the same pattern (a
real repository-clone SSRF guard, read and verified in full before
writing anything), closing a gap this project's own portfolio had kept
open since that earlier finding.

## The problem

Validating that a hostname resolves to a public IP, then connecting by
**re-resolving** the same hostname a moment later, leaves a real window
for a DNS-rebinding attack: an attacker's own DNS server answers the
validation-time lookup with a public address (passes the check), then
answers the connection-time lookup with a private/loopback address --
most famously `169.254.169.254`, the cloud metadata service -- so the
real network request goes somewhere the validation never saw.

## What this reproduces, verified against the real source

- **`is_public_ip()`** -- rejects loopback, RFC1918/ULA private ranges,
  link-local (covers the metadata address), multicast, reserved and
  unspecified addresses, for IPv4 and IPv6 alike, with an IPv4-mapped-
  IPv6 unwrap for addresses like `::ffff:127.0.0.1`. **Checked directly,
  not assumed**: in this sandbox's Python 3.13, `ipaddress.IPv6Address
  ("::ffff:127.0.0.1").is_loopback` already correctly returns `True`
  even without the unwrap -- so this is a portability safeguard
  against a historically version-dependent stdlib inconsistency, not a
  live bug being fixed here. Stated plainly rather than overclaimed.
- **`validate_public_target()`** -- resolves the host ONCE, and rejects
  the whole host if **any** resolved address is non-public (a host with
  a mix of public and private DNS answers is exactly how a rebinding
  attack hides a bad address among good ones -- a real, tested
  property, not an incidental one).
- **`PinnedTarget`** / **`pinned_connect()`** -- the real point: the
  type that comes out of validation carries only an already-validated
  IP, never a resolver reference, and `pinned_connect()`'s own
  signature takes a `PinnedTarget` and nothing else -- there is no
  hostname parameter for it to re-resolve even if it tried. Checked
  directly via `inspect.signature()`, not just read from the source.
  This is the exact property ArchFlow's own `git -c
  http.curloptResolve=host:port:[ip]` gets for git's connection; this
  module gets it at the plain TCP/HTTP layer by construction instead.
- **`pinned_http_get()`** -- a minimal raw HTTP/1.1 GET over the pinned
  connection that still sends `Host: <the original hostname>`, so a
  virtual-hosted server answers correctly even though the TCP
  connection itself never touched a resolver for that host.
- **`build_pinned_clone_command()`** -- the same `git clone` flag
  construction and version gate ArchFlow documents (`http.
  curloptResolve` needs git 2.37+; a caller on an older git either gets
  refused outright or must explicitly accept the rebinding risk). git's
  own CLI flags are its documented public interface, not ArchFlow's
  creative expression -- reproducing correct git usage isn't
  reproducing ArchFlow's own code.

## Deliberate adaptation: more permissive than ArchFlow's own narrower rule

ArchFlow's real source restricts every clone to port 443 exactly
(`if port not in (None, 443): raise ...`) -- a correct rule for its own
single use case (git-over-https). This module is a **generalized**
SSRF guard, not a git-clone-only one, so it allows a non-default port
as long as the resolved address is still public: the port number isn't
itself what makes a target unsafe, the IP is. Stated and tested
directly, not silently narrowed to match the source.

## Proven -- including the demonstration that actually matters

`python3 test_pinned_ssrf_guard.py` -- 39/39 checks passing (up from
30, closing out the `neo4j-labs/llm-graph-builder` real-world case
above), stable across 5 repeated runs:

- `is_public_ip()` against 14 real addresses across loopback, RFC1918/
  ULA private, link-local (the metadata address specifically, IPv4 and
  IPv6-mapped), multicast, reserved, unspecified, and two genuinely
  public addresses (IPv4 and IPv6).
- `validate_public_target()` rejecting a non-https scheme, embedded
  credentials, `localhost` (never even resolved), a host resolving to
  loopback, and -- the property that matters most -- a host whose
  resolver answers with **one public and one private address**,
  correctly rejected as a whole rather than silently allowed through
  on its first "good" answer.
- **The real demonstration**: two genuine local TCP servers (one on
  `127.0.0.1`, one on `127.0.0.2`, each answering with a distinguishable
  body), and a resolver stub that answers the legit address on its
  first call and the attacker's address on any second call -- exactly
  what a rebinding DNS server would do. `pinned_http_get()` against an
  already-validated `PinnedTarget` reaches the legit server every time.
  Then, as a direct, real contrast built in the same test (not merely
  asserted): a **naive** re-resolving approach -- the mistake this
  module's design structurally avoids -- really does land on the
  attacker's server the moment it makes a second resolver call,
  reproducing the actual vulnerability this module exists to close.
- `build_pinned_clone_command()`'s exact pin-flag format, redirect
  disabling, and the version gate both failing closed on an old git and
  succeeding once a caller explicitly opts into the risk.
- **The third real-world case**: `llm_graph_builder_repro.py`'s
  faithful reproduction of `neo4j-labs/llm-graph-builder`'s real
  `assert_public_http_url`/`fetch_public_url`, with `socket.
  getaddrinfo` itself monkeypatched globally (the one function both the
  reproduced validation call and the reproduced connection call
  ultimately go through) to answer a public-looking address on the
  first (validation-time) call and a real local attacker server's
  address on the second (connection-time) call. The reproduced
  `assert_public_http_url()` genuinely does not raise, and
  `fetch_public_url_naive_get()` genuinely reaches the attacker's real
  local TCP server -- not a simulation of the vulnerability, the actual
  vulnerable code path executing end to end. A paired check immediately
  after runs the identical attack against this module's own
  `validate_public_target()`/`pinned_connect()` and confirms it resolves
  once and pins to that single answer, with no second lookup for a
  rebinding attacker to exploit. Full source analysis:
  `/notes/llm-graph-builder-analysis.md`.
- **The real fix, actually wired in, not just proven**:
  `fetch_public_url_fixed()` in `llm_graph_builder_repro.py` is a real,
  drop-in replacement for the vulnerable real repo's own `fetch_public_
  url` -- not a separate proof-of-concept, the actual function this
  repo's web-page ingestion calls, rebuilt on `validate_public_target()`/
  `pinned_http_get()` so every redirect hop is resolved, validated and
  pinned exactly once, with no second lookup anywhere in the path.
  Proven against the IDENTICAL rebinding `socket.getaddrinfo` stub that
  defeats `fetch_public_url_naive_get()`: `fetch_public_url_fixed()`
  reaches the LEGIT server every time, making exactly one hostname
  lookup per hop.

**Six real issues found and fixed across this build's three rounds,
not the module, each caught by actually running the tests**: (1) a first
draft asserted ArchFlow's own strict port==443-only rule, which this
module deliberately doesn't enforce -- fixed by asserting the module's
real, intended behavior instead of a rule it was never built to have;
(2) the rebinding demonstration first tried routing its own loopback
test-server address through `validate_public_target()` itself, which
correctly refused it (it has no way to tell a test fixture from a real
attack target) -- fixed by constructing the `PinnedTarget` directly for
the pinning-mechanism demonstration, kept separate from the (correctly
strict) full-validation path, which gets its own dedicated test instead;
(3) reusing the same single-accept test servers across both the
"pinned" and "naive" demonstrations produced a genuine
`ConnectionRefusedError` on the second round of connections -- fixed by
giving the naive-approach comparison its own fresh pair of servers;
(4) in this round's third-case addition, a standalone
`assert_public_http_url()` sanity check and the full `fetch_public_url_
naive_get()` demonstration initially shared one global rebinding-call
counter, so the standalone check's own single call consumed what should
have been the full sequence's first call, making the full demonstration
start on the attacker's answer and fail validation immediately instead
of passing it and then being rebound at connect time -- fixed by
resetting the counter between the isolated check and the full two-step
sequence, so the demonstration reproduces the real repo's own actual
call order; (5) proving `fetch_public_url_fixed()` resists the attack
first failed with the fixed function landing on the ATTACKER server
and making TWO getaddrinfo calls, not one -- not a module bug, a test
mock bug: `pinned_connect()`'s own `socket.create_connection((target.
pinned_ip, target.port), ...)` call still technically invokes `socket.
getaddrinfo()` on that already-pinned, literal numeric IP (CPython does
this even for numeric addresses), and the test's global monkeypatch
counted that call the same as a real, exploitable hostname lookup --
fixed by making the mock host-aware: a literal IP is passed straight
through to the real resolver (which answers it instantly and locally,
exactly as a real deployment would, with no attacker DNS server ever
consulted), and only an actual hostname lookup advances the rebinding
sequence; (6) fixing (5) surfaced a second test-design issue: a
`PinnedTarget`'s port always comes from the URL/scheme default, never
from whatever port a resolver's answer happens to carry (DNS resolves
addresses, not ports) -- the test's "legit" and "attacker" servers were
each bound to their own random ephemeral port, so even a correct
rebind-to-attacker connection would have hit the wrong port and failed
with a plain `ConnectionRefusedError` -- fixed by binding both test
servers to the SAME port (on their own different loopback addresses,
matching how a real rebinding attack only ever varies the resolved
address) and naming that port explicitly in the request URL.

## Deliberately not built

- TLS/SNI handling for `pinned_http_get()` -- the pinning property this
  module demonstrates is identical with or without TLS on top; a real
  TLS handshake (with its own hostname-vs-certificate verification) is
  a separate, additive concern this module doesn't need to prove its
  own point.
- A live, end-to-end pinned `git clone` through a real git-smart-HTTP
  server -- `build_pinned_clone_command()`'s command construction and
  version gate are proven directly; standing up a real
  `git-http-backend` server to clone through for real is a materially
  bigger effort than this round's scope, and this sandbox's own git
  (2.43.0) already confirms the version-gate's real-world branch
  passes cleanly.

## Three suggested next moves

- **Same-day** -- wire `validate_public_target()`/`pinned_connect()`
  into `/builds/linkly-api-mcp-cli`-style URL-mode elicitation (or any
  build in this project that fetches a caller-supplied URL), replacing
  an ad-hoc check-then-connect with the real pin-once-use-forever
  pattern this module proves closes the rebinding window. Done, in
  effect, for the llm-graph-builder case itself:
  `fetch_public_url_fixed()` is now a real, drop-in replacement wired
  into this build, proven against the identical attack that defeats the
  vulnerable original. What's still not done: applying that same fix to
  the real upstream file (`backend/src/shared/common_fn.py`) and
  submitting it -- read-only clone access only, same standing rule as
  every other third-party-repo round in this project (never take that
  action unless explicitly asked).
- **Within a week** -- a real `pinned_https_get()` using Python's
  `ssl` module with `server_hostname` set to the original host (for
  correct SNI/certificate verification) while the actual socket
  connects to the pinned IP -- the TLS half this round deliberately
  left out, tested against a real local TLS server with a self-signed
  cert.
- **2-3 weeks** -- a real end-to-end pinned git clone, standing up a
  minimal `git-http-backend` CGI server on loopback and actually
  running `build_pinned_clone_command()`'s output against it, closing
  the one honestly-named scope gap in this round.
