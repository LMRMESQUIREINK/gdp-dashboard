"""A real, default-deny egress destination allow-list, from "Karpathy's
Agentic Engineering Lifecycle Explained" (vijayasekhardeepak.com), via
Google Cloud's real Agent Gateway (see
/notes/karpathy-agentic-engineering-lifecycle-analysis.md). The article's
own worked example is reproduced literally: "an agent might be permitted
to communicate only with: api.example.com, docs.example.com. Requests to
other destinations can be blocked."

Checked directly against Google Cloud's own real documentation before
building this (not assumed from the article's prose): Agent Gateway's
real behavior is genuinely default-deny -- "by default, all connections
are blocked unless an explicit IAM policy grants access" -- the same
fail-toward-less-access discipline this build's own `write_tiers.py`/
`token_budget_gateway.py` already use elsewhere, arrived at independently
from a different real source.

This is a standalone reimplementation of the *concept* (a destination
check that runs before any outbound call, and blocks by default), not
Google Cloud's actual SPIFFE-based Agent Identity or Identity-Aware Proxy
machinery -- those need a real GCP project and are out of scope here.
Distinct from this build's own `policy/token_budget_gateway.py`, which
caps HOW MUCH an agent may spend, never WHERE it may send a request --
and from `/builds/html-ai-sanitizer/`, which conceals untrusted content
already in the conversation, never which network destination a tool is
permitted to reach in the first place.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, FrozenSet, TypeVar
from urllib.parse import urlparse


class EgressDenied(Exception):
    def __init__(self, host: str, policy: "EgressPolicy"):
        self.host = host
        self.policy = policy
        super().__init__(
            f"{host!r} is not on the egress allow-list "
            f"({sorted(policy.allowed_hosts) or 'empty -- default-deny'})"
        )


@dataclass(frozen=True)
class EgressPolicy:
    """`allowed_hosts` holds exact lowercase hostnames (`api.example.com`)
    and/or wildcard subdomain entries (`*.example.com`, matching any
    subdomain of example.com but never the bare apex `example.com`
    itself -- list that separately if it should also be reachable). An
    empty policy denies every destination, matching Google Cloud Agent
    Gateway's own confirmed default."""

    allowed_hosts: FrozenSet[str] = field(default_factory=frozenset)


def extract_host(destination: str) -> str:
    """Accepts either a bare hostname (`api.example.com`) or a full URL
    (`https://api.example.com/v1/users/42`) and returns the lowercase
    hostname either way."""
    candidate = destination
    if "://" not in candidate:
        candidate = "//" + candidate
    parsed = urlparse(candidate)
    host = parsed.hostname or destination
    return host.lower()


def is_allowed(host: str, policy: EgressPolicy) -> bool:
    host = host.lower()
    if host in policy.allowed_hosts:
        return True
    for entry in policy.allowed_hosts:
        if entry.startswith("*."):
            suffix = entry[1:]  # ".example.com"
            if host.endswith(suffix) and host != suffix.lstrip("."):
                return True
    return False


def check_destination(destination: str, policy: EgressPolicy) -> str:
    """Returns the resolved host on success; raises EgressDenied
    otherwise. Never makes a network call itself -- this is the
    decision point a caller runs BEFORE its own real fetch."""
    host = extract_host(destination)
    if not is_allowed(host, policy):
        raise EgressDenied(host, policy)
    return host


T = TypeVar("T")


def gated_fetch(fetch_fn: Callable[..., T], policy: EgressPolicy) -> Callable[..., T]:
    """Wraps a real network-call function so the destination is checked
    BEFORE `fetch_fn` is ever invoked. A denied destination never reaches
    the wrapped function at all -- proven by a call-counter test, not
    just documented as the intent."""

    def wrapped(destination: str, *args, **kwargs) -> T:
        check_destination(destination, policy)
        return fetch_fn(destination, *args, **kwargs)

    return wrapped
