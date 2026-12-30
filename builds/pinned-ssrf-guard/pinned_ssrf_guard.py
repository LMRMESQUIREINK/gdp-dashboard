"""A DNS-rebinding-safe SSRF guard: independently reimplemented from
reading ArchFlow's real `backend/archflow/codegraph/sources.py` in full
(ArchFlow, CC BY-NC-ND 4.0 -- see /notes/archflow-analysis.md; no code
copied, this reimplements the same security PATTERN from understanding
it, in this module's own structure and names, not ArchFlow's own
expression of it).

The problem: validating a hostname resolves to a public IP, then
connecting by RE-RESOLVING the same hostname a moment later, leaves a
real window for a DNS-rebinding attack -- the attacker's own DNS server
answers the validation-time lookup with a public address (passes the
check), then answers the connection-time lookup with a private/loopback
address (e.g. the cloud metadata service, 169.254.169.254), so the
actual network request goes somewhere the validation never saw.

The fix this module reproduces: resolve ONCE, validate every resolved
address, then PIN the real connection to that one validated IP so it is
structurally impossible to re-resolve -- the exact property ArchFlow's
own git clone gets from `-c http.curloptResolve=host:port:[ip]`, done
here at the plain TCP/HTTP layer instead of through git's own flag.

This project had already found and credited this exact security PATTERN
once before, in a different real source
(/builds/surface-coverage-guard/README.md's own "SSRF guards" finding,
from Linkly's `src/oauth/ssrf.ts`), but explicitly left it unbuilt there
("None of these three were reimplemented here"). ArchFlow gives a
second, independently-specified, fully concrete worked example of the
same pattern -- this module is the standalone, tested implementation
this project's own portfolio was still missing.
"""

from __future__ import annotations

import ipaddress
import re
import socket
import subprocess
from dataclasses import dataclass
from typing import Callable
from urllib.parse import urlsplit


class SSRFGuardError(ValueError):
    """The target is not an acceptable, safely-connectable endpoint."""


_HOST_RE = re.compile(r"^[A-Za-z0-9.-]{1,253}$")


def is_public_ip(ip: str) -> bool:
    """True only for a real, routable public address -- rejects
    loopback, RFC1918/ULA private ranges, link-local (which covers the
    169.254.169.254 cloud-metadata address), multicast, reserved and
    unspecified addresses, for both IPv4 and IPv6. An IPv4-mapped IPv6
    address (``::ffff:127.0.0.1``) is unwrapped and checked as its real
    IPv4 address first -- a defensive, portable safeguard: checked
    directly against this project's own Python 3.13 sandbox, the
    unwrapped and non-unwrapped checks already agree here, so this is
    not fixing a live bug in THIS environment, but it is cheap, correct,
    and guards against the Python-version-dependent inconsistency this
    exact edge case has historically had."""
    addr = ipaddress.ip_address(ip)
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    return bool(addr.is_global) and not (
        addr.is_private or addr.is_loopback or addr.is_link_local
        or addr.is_multicast or addr.is_reserved or addr.is_unspecified
    )


def default_resolver(host: str, port: int) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SSRFGuardError(f"cannot resolve host '{host}'") from exc
    return sorted({info[4][0] for info in infos})


@dataclass(frozen=True)
class PinnedTarget:
    """The result of a successful validation: a normalized host/port/path
    and exactly one already-validated public IP. Everything downstream
    must connect to `pinned_ip`, never re-resolve `host` -- this type
    intentionally carries no resolver reference at all, so a function
    that only accepts a PinnedTarget has no way to re-resolve even if it
    wanted to."""

    scheme: str
    host: str
    port: int
    path: str
    pinned_ip: str


def validate_public_target(
    url: str,
    *,
    allowed_schemes: frozenset[str] = frozenset({"https"}),
    default_port: int = 443,
    resolver: Callable[[str, int], list[str]] = default_resolver,
) -> PinnedTarget:
    """Validate a URL as a safe target to connect to: an allow-listed
    scheme, no embedded credentials, and a host that resolves (or, if
    given as a literal IP, IS) a PUBLIC address ONLY -- if ANY resolved
    address for the host is non-public, the whole host is rejected, not
    just that one address (a host with mixed public/private DNS answers
    is exactly how a rebinding attack can hide a bad address among good
    ones). Returns a `PinnedTarget` whose `pinned_ip` is the one address
    every later connection must use."""
    url = (url or "").strip()
    if len(url) > 2000:
        raise SSRFGuardError("URL is too long")
    parts = urlsplit(url)
    if parts.scheme not in allowed_schemes:
        raise SSRFGuardError(f"scheme must be one of {sorted(allowed_schemes)}")
    if parts.username or parts.password or "@" in parts.netloc:
        raise SSRFGuardError("credentials in the URL are not allowed")
    host = (parts.hostname or "").lower()
    try:
        port = parts.port
    except ValueError as exc:
        raise SSRFGuardError("invalid port") from exc
    port = port if port is not None else default_port
    try:
        ipaddress.ip_address(host)
        literal = True
    except ValueError:
        literal = False
    if not literal and (
        not host or not _HOST_RE.match(host) or host == "localhost"
        or host.endswith((".localhost", ".local", ".internal"))
    ):
        raise SSRFGuardError("host is not allowed")
    addrs = [host] if literal else resolver(host, port)
    if not addrs:
        raise SSRFGuardError(f"cannot resolve host '{host}'")
    bad = [a for a in addrs if not is_public_ip(a)]
    if bad:
        raise SSRFGuardError("host resolves to a private, loopback, link-local or reserved address")
    return PinnedTarget(scheme=parts.scheme, host=host, port=port, path=parts.path or "/", pinned_ip=addrs[0])


def pinned_connect(target: PinnedTarget, timeout: float = 10.0) -> socket.socket:
    """Open a real TCP connection to `target.pinned_ip`:`target.port` --
    NEVER to `target.host`. There is no hostname parameter here at all:
    re-resolving is structurally impossible from this function's own
    signature, the same property ArchFlow's `git -c
    http.curloptResolve=...` gets for git's own connection."""
    return socket.create_connection((target.pinned_ip, target.port), timeout=timeout)


def _parse_http_response(raw: bytes) -> tuple[int, dict[str, str], bytes]:
    head, _, body = raw.partition(b"\r\n\r\n")
    lines = head.decode("iso-8859-1").split("\r\n")
    status_line = lines[0] if lines else ""
    m = re.match(r"HTTP/\d\.\d\s+(\d+)", status_line)
    status = int(m.group(1)) if m else 0
    headers: dict[str, str] = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return status, headers, body


def pinned_http_get(
    target: PinnedTarget,
    path: str | None = None,
    timeout: float = 10.0,
    extra_headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    """A minimal raw HTTP/1.1 GET over the pinned connection, sending
    ``Host: target.host`` (so a virtual-hosted server still answers
    correctly) even though the TCP connection itself never re-resolved
    that host. Plain HTTP, not TLS -- the pinning property this module
    demonstrates is identical with or without TLS on top; adding a real
    TLS handshake (with its own hostname-vs-certificate check) would be
    a separate, additive concern, not part of what this function proves."""
    sock = pinned_connect(target, timeout=timeout)
    try:
        headers = {"Host": target.host, "Connection": "close", "User-Agent": "pinned-ssrf-guard/1.0"}
        if extra_headers:
            headers.update(extra_headers)
        request_path = path if path is not None else target.path
        request_lines = [f"GET {request_path} HTTP/1.1"] + [f"{k}: {v}" for k, v in headers.items()] + ["", ""]
        sock.sendall("\r\n".join(request_lines).encode("ascii"))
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
    return _parse_http_response(raw)


# --------------------------------------------------------------------------
# A second application of the same pattern: pinning a real `git clone`,
# matching ArchFlow's own documented git-flag construction (git's own
# CLI flags and `http.curloptResolve` option are git's documented public
# interface, not ArchFlow's creative expression -- reproducing correct
# git usage is not reproducing ArchFlow's own code).
# --------------------------------------------------------------------------

PINNING_GIT = (2, 37)  # first git release with http.curloptResolve; older versions silently ignore it


def git_version() -> tuple[int, int]:
    out = subprocess.run(["git", "--version"], capture_output=True, text=True, timeout=10).stdout
    m = re.search(r"(\d+)\.(\d+)", out)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def build_pinned_clone_command(
    target: PinnedTarget, dest: str, *, allow_unpinned: bool = False, version: tuple[int, int] | None = None
) -> list[str]:
    """The exact git command for a pinned, safety-restricted shallow
    clone of `target`. Fails closed (raises, builds no command at all)
    on a git older than `PINNING_GIT` unless `allow_unpinned=True` --
    without pinning support, `http.curloptResolve` is silently ignored
    by git itself, which would silently reopen the exact rebinding
    window this whole module exists to close."""
    git_ver = version if version is not None else git_version()
    if git_ver < PINNING_GIT and not allow_unpinned:
        raise SSRFGuardError(
            f"pinned cloning needs git {PINNING_GIT[0]}.{PINNING_GIT[1]}+ (http.curloptResolve); "
            f"found {git_ver[0]}.{git_ver[1]}. Pass allow_unpinned=True to accept the rebinding risk."
        )
    pin = f"{target.host}:{target.port}:[{target.pinned_ip}]" if ":" in target.pinned_ip \
        else f"{target.host}:{target.port}:{target.pinned_ip}"
    url = f"{target.scheme}://{target.host}{target.path.rstrip('/')}"
    return [
        "git", "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
        "-c", "http.followRedirects=false", "-c", f"http.curloptResolve={pin}",
        "-c", "core.symlinks=false", "-c", "core.hooksPath=/dev/null", "-c", "credential.helper=",
        "-c", "submodule.recurse=false",
        "clone", "--depth", "1", "--single-branch", "--no-tags", "--quiet", url, dest,
    ]
