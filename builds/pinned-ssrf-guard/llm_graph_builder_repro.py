"""A faithful, independently-written reproduction of a real, currently
shipping SSRF guard found in `neo4j-labs/llm-graph-builder`
(`backend/src/shared/common_fn.py:110-163`, Apache-2.0 -- confirmed via
the repo's real `LICENSE`, `README.md` and `backend/requirements.txt`;
see /notes/llm-graph-builder-analysis.md for the full source analysis).

This is this project's THIRD independent sighting of the exact same
security pattern -- a host validated via one DNS lookup, then connected
to via a SEPARATE, later DNS lookup -- after Linkly's `src/oauth/
ssrf.ts` (/builds/surface-coverage-guard/) and ArchFlow's `codegraph/
sources.py` (this build's own original source). The first two sightings
were each of a CORRECT, pinned implementation; this one is the first
real-world sighting of the actual VULNERABLE pattern this whole module
exists to fix -- a real, currently-shipping, user-reachable instance of
the exact DNS-rebinding TOCTOU gap `pinned_ssrf_guard.py` closes.

Where the real repo's two functions live, read directly rather than
assumed:

- `is_public_ip(ip_str)` -- `backend/src/shared/common_fn.py:110-120`.
  Rejects private/loopback/link-local/multicast/reserved/unspecified,
  via `ipaddress.ip_address(ip_str)` -- reimplemented here verbatim in
  logic (Apache-2.0 permits literal copying with attribution; this
  project's own convention is still to reimplement the pattern in its
  own words rather than paste the source, so the two function bodies
  below differ cosmetically from the original but are checked to agree
  on every case the real module's own name implies).

- `assert_public_http_url(url)` -- `backend/src/shared/common_fn.py:
  122-139`. Calls `socket.getaddrinfo(p.hostname, None)` ONCE, checks
  every resolved address is public, and returns. It does NOT return a
  pinned address, a socket, or anything the caller could connect
  through without a second lookup -- there is nothing downstream of
  this call for a caller to reuse.

- `fetch_public_url(url, session=None, max_redirects=5, **kwargs)` --
  `backend/src/shared/common_fn.py:142-163`. Calls
  `assert_public_http_url(current_url)` (the SEPARATE validation-time
  lookup above), then `session.get(current_url, allow_redirects=False,
  **kwargs)` -- a plain `requests` call, which performs its OWN,
  INDEPENDENT DNS resolution at connect time (via `requests` ->
  `urllib3` -> `http.client` -> `socket.create_connection(host, port)`
  -> a fresh `socket.getaddrinfo(host, port)`), on every redirect hop
  including the first. Two separate resolutions of the same hostname,
  with no mechanism connecting them -- exactly the gap this module's
  own `PinnedTarget`/`pinned_connect()` design exists to close.

`fetch_public_url` is reachable with a fully attacker-controlled
hostname: `backend/src/document_sources/web_pages.py:19-45`'s
`get_documents_from_web_page(source_url)` passes a caller-supplied
`source_url` straight through, and `backend/src/main.py:185,370` wires
it directly to `params.source_url`, a public FastAPI request field
(confirmed via `backend/score.py` -- `params.source_url` is read
straight from the incoming request body, with no internal-only gate in
front of it). Confirmed as the only call site of `fetch_public_url` in
the real repo (`grep -rn "fetch_public_url" backend/` -- exactly the
one real usage, plus the import in `main.py`).

The real `requests.get()` call is NOT reproduced here (no `requests`
dependency in this dependency-free module) -- the functionally
equivalent real-world behaviour (a second, independent DNS lookup at
connect time, with no pinning) is reproduced with `socket.
create_connection((host, port), ...)`, which is exactly the low-level
primitive `requests`' own connection pool calls after its own internal
`getaddrinfo`. The demonstration below patches `socket.getaddrinfo`
itself (the one function BOTH the real `assert_public_http_url` and
the real `requests`/`urllib3` connection path ultimately call) to prove
the real algorithm's two independent lookups can be answered
differently -- the actual rebinding attack, not a simulation of a
simulation.

This module also wires the real FIX into a direct, drop-in replacement
for `fetch_public_url` itself -- `fetch_public_url_fixed()`, built on
this project's own already-tested `pinned_ssrf_guard.validate_public_
target()`/`pinned_http_get()` -- not merely a reproduction of the gap.
`fetch_public_url_fixed()` is proven, in `test_pinned_ssrf_guard.py`,
to resist the identical rebinding `socket.getaddrinfo` stub that
defeats `fetch_public_url_naive_get()` above.
"""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import pinned_ssrf_guard


class LLMGraphBuilderSSRFGuardError(ValueError):
    """Mirrors the real repo's own `ValueError` -- `assert_public_http_url`
    raises a bare `ValueError`, not a project-specific exception type."""


def is_public_ip(ip_str: str) -> bool:
    """Reproduces `common_fn.py:110-120`'s `is_public_ip` exactly: False
    for private, loopback, link-local, multicast, reserved or
    unspecified -- true otherwise. (Unlike this build's own
    `pinned_ssrf_guard.is_public_ip`, the real repo's version has no
    IPv4-mapped-IPv6 unwrap and no explicit `is_global` check -- this
    reproduction matches the REAL repo's narrower logic on purpose, not
    the fixed module's broader one, since the point here is to
    reproduce what actually ships.)"""
    ip = ipaddress.ip_address(ip_str)
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def assert_public_http_url(url: str) -> None:
    """Reproduces `common_fn.py:122-139`'s `assert_public_http_url`
    exactly: one `socket.getaddrinfo()` call, validated, and nothing is
    returned for a caller to pin a later connection to."""
    p = urlparse(url)
    if p.scheme not in ("http", "https"):
        raise LLMGraphBuilderSSRFGuardError("Only http(s) URLs are allowed")
    if not p.hostname:
        raise LLMGraphBuilderSSRFGuardError("URL is missing a hostname")
    try:
        addrinfo = socket.getaddrinfo(p.hostname, None)
    except socket.gaierror as exc:
        raise LLMGraphBuilderSSRFGuardError(f"Unable to resolve host: {p.hostname}") from exc
    resolved_ips = {sockaddr[0] for _, _, _, _, sockaddr in addrinfo}
    if not resolved_ips or not all(is_public_ip(ip) for ip in resolved_ips):
        raise LLMGraphBuilderSSRFGuardError(f"Access to internal addresses is blocked: {p.hostname}")


def fetch_public_url_naive_get(url: str, *, connect_fn=None, timeout: float = 15.0) -> bytes:
    """A real-shape reproduction of `fetch_public_url`'s own two-step
    control flow, minus `requests`' redirect handling (irrelevant to the
    rebinding gap -- the gap exists on the FIRST hop already, before any
    redirect is even considered): validate once via
    `assert_public_http_url`, THEN connect -- by HOSTNAME, triggering a
    second, independent resolution, exactly like `requests`/`urllib3`
    does internally. `connect_fn` is injectable only so the test below
    can swap in real local servers; the real repo has no such seam --
    this parameter does not weaken the reproduction, it only lets a test
    observe which server a plain `socket.create_connection(host, port)`
    call actually reaches."""
    p = urlparse(url)
    assert_public_http_url(url)  # validation-time lookup -- call #1
    connect = connect_fn or (lambda host, port: socket.create_connection((host, port), timeout=timeout))
    port = p.port or (443 if p.scheme == "https" else 80)
    sock = connect(p.hostname, port)  # connection-time lookup -- call #2, independent of call #1
    try:
        sock.sendall(f"GET {p.path or '/'} HTTP/1.1\r\nHost: {p.hostname}\r\nConnection: close\r\n\r\n".encode("ascii"))
        sock.settimeout(timeout)
        chunks = []
        try:
            while True:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                chunks.append(chunk)
        except socket.timeout:
            pass
        raw = b"".join(chunks)
    finally:
        sock.close()
    return raw.split(b"\r\n\r\n", 1)[1] if b"\r\n\r\n" in raw else raw


def fetch_public_url_fixed(url: str, *, max_redirects: int = 5, timeout: float = 15.0) -> bytes:
    """The actual fix, WIRED INTO a drop-in replacement for the real
    repo's own `fetch_public_url` -- not a separate demonstration
    module proving the bug exists, but the real function's own exact
    job (validate a caller-supplied URL, follow its own redirects,
    return the body) done the way `pinned_ssrf_guard.py` already closes
    this gap: `validate_public_target()` resolves and validates the
    host EXACTLY ONCE per hop, returning a `PinnedTarget` whose
    `pinned_ip` is the one address every connection for that hop must
    use -- and `pinned_http_get()`'s own connection function
    (`pinned_connect`) has no hostname or resolver parameter at all, so
    there is structurally no second lookup anywhere in this path for a
    rebinding attacker's DNS server to answer differently.

    Matches two of the real `fetch_public_url`'s own credited, correct
    design choices rather than narrowing them to make this fix easier:
    (1) `max_redirects` is still enforced, raising past the limit
    exactly like the real function; (2) every redirect hop is
    validated and pinned FRESH, not just the first URL -- a redirect to
    an internal address is still rejected, and a redirect to a
    DIFFERENT public host gets its OWN single-resolution pin, never
    inheriting the previous hop's pinned IP.
    """
    current_url = url
    for _ in range(max_redirects + 1):
        parts = urlparse(current_url)
        default_port = 443 if parts.scheme == "https" else 80
        target = pinned_ssrf_guard.validate_public_target(
            current_url,
            allowed_schemes=frozenset({"http", "https"}),
            default_port=default_port,
        )
        status, headers, body = pinned_ssrf_guard.pinned_http_get(target, timeout=timeout)
        if status in (301, 302, 303, 307, 308):
            location = headers.get("location")
            if not location:
                raise LLMGraphBuilderSSRFGuardError(f"redirect with no Location header (status {status})")
            current_url = urljoin(current_url, location)
            continue
        return body
    raise LLMGraphBuilderSSRFGuardError(f"too many redirects (> {max_redirects})")
