"""Tests for policy/egress_gateway.py -- the real Google Cloud Agent
Gateway's default-deny destination allow-list, from "Karpathy's Agentic
Engineering Lifecycle Explained."""
from __future__ import annotations

import unittest

from policy.egress_gateway import (
    EgressDenied,
    EgressPolicy,
    check_destination,
    extract_host,
    gated_fetch,
    is_allowed,
)


class TestExtractHost(unittest.TestCase):
    def test_bare_hostname(self):
        self.assertEqual(extract_host("api.example.com"), "api.example.com")

    def test_full_url_with_path(self):
        self.assertEqual(extract_host("https://api.example.com/v1/users/42"), "api.example.com")

    def test_url_with_port(self):
        self.assertEqual(extract_host("https://api.example.com:8443/path"), "api.example.com")

    def test_case_normalized(self):
        self.assertEqual(extract_host("https://API.Example.COM/x"), "api.example.com")


class TestIsAllowed(unittest.TestCase):
    def test_exact_match(self):
        policy = EgressPolicy(allowed_hosts=frozenset({"api.example.com", "docs.example.com"}))
        self.assertTrue(is_allowed("api.example.com", policy))
        self.assertTrue(is_allowed("docs.example.com", policy))

    def test_unlisted_host_denied(self):
        policy = EgressPolicy(allowed_hosts=frozenset({"api.example.com"}))
        self.assertFalse(is_allowed("evil.example.net", policy))

    def test_case_insensitive_match(self):
        policy = EgressPolicy(allowed_hosts=frozenset({"api.example.com"}))
        self.assertTrue(is_allowed("API.EXAMPLE.COM", policy))

    def test_wildcard_matches_subdomain(self):
        policy = EgressPolicy(allowed_hosts=frozenset({"*.example.com"}))
        self.assertTrue(is_allowed("docs.example.com", policy))
        self.assertTrue(is_allowed("deep.sub.example.com", policy))

    def test_wildcard_does_not_match_bare_apex(self):
        policy = EgressPolicy(allowed_hosts=frozenset({"*.example.com"}))
        self.assertFalse(is_allowed("example.com", policy))

    def test_wildcard_does_not_match_unrelated_suffix(self):
        # "notexample.com" ends in "example.com" as a raw string, but is
        # not a subdomain of it -- must not false-positive.
        policy = EgressPolicy(allowed_hosts=frozenset({"*.example.com"}))
        self.assertFalse(is_allowed("notexample.com", policy))

    def test_empty_policy_denies_everything(self):
        policy = EgressPolicy()
        self.assertFalse(is_allowed("anything.com", policy))


class TestCheckDestinationArticleExample(unittest.TestCase):
    """Reproduces the source article's own exact worked example: an agent
    permitted to reach only api.example.com and docs.example.com."""

    def setUp(self):
        self.policy = EgressPolicy(allowed_hosts=frozenset({"api.example.com", "docs.example.com"}))

    def test_allowed_destinations_pass(self):
        self.assertEqual(check_destination("https://api.example.com/v1/orders", self.policy), "api.example.com")
        self.assertEqual(check_destination("docs.example.com", self.policy), "docs.example.com")

    def test_other_destinations_are_blocked(self):
        with self.assertRaises(EgressDenied) as ctx:
            check_destination("https://attacker.example.net/exfiltrate", self.policy)
        self.assertEqual(ctx.exception.host, "attacker.example.net")
        self.assertIn("attacker.example.net", str(ctx.exception))


class TestGatedFetchNeverCallsRealFunctionWhenDenied(unittest.TestCase):
    """The core structural proof: a denied destination never reaches the
    wrapped network function at all, checked with a call counter -- not
    just asserted as intent."""

    def test_denied_destination_never_invokes_the_real_fetch(self):
        calls = []

        def real_fetch(destination):
            calls.append(destination)
            return f"response from {destination}"

        policy = EgressPolicy(allowed_hosts=frozenset({"api.example.com"}))
        guarded = gated_fetch(real_fetch, policy)

        with self.assertRaises(EgressDenied):
            guarded("https://evil.example.net/steal")

        self.assertEqual(calls, [], "the real fetch function must never be called for a denied destination")

    def test_allowed_destination_invokes_the_real_fetch_exactly_once(self):
        calls = []

        def real_fetch(destination):
            calls.append(destination)
            return f"response from {destination}"

        policy = EgressPolicy(allowed_hosts=frozenset({"api.example.com"}))
        guarded = gated_fetch(real_fetch, policy)

        result = guarded("https://api.example.com/v1/orders")

        self.assertEqual(calls, ["https://api.example.com/v1/orders"])
        self.assertEqual(result, "response from https://api.example.com/v1/orders")

    def test_gated_fetch_passes_through_extra_args_and_kwargs(self):
        captured = {}

        def real_fetch(destination, method="GET", **kwargs):
            captured["destination"] = destination
            captured["method"] = method
            captured["kwargs"] = kwargs
            return "ok"

        policy = EgressPolicy(allowed_hosts=frozenset({"api.example.com"}))
        guarded = gated_fetch(real_fetch, policy)

        result = guarded("https://api.example.com/v1/orders", method="POST", timeout=5)

        self.assertEqual(result, "ok")
        self.assertEqual(captured["destination"], "https://api.example.com/v1/orders")
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["kwargs"], {"timeout": 5})


if __name__ == "__main__":
    unittest.main()
