"""
Extract candidate structural infrastructure fingerprints from source text:
domain literals, reverse-DNS-shaped bundle identifiers, HTTP header-name
literals, and local app-support-path literals.

Deliberately narrow and structural. A one-off prose mention of a
competitor's name ("unlike Cursor, we...") is NOT a fingerprint -- only
string literals that look like they'd have to match a real external
system to function (a URL host, a CFBundleIdentifier-shaped token, a
header name passed to a real HTTP call, a path under a real OS support
directory) count. This is what lets the checker tell "the code is wired
to someone else's real infrastructure" apart from "the docs just mention
a competitor," the same distinction this project's gate-building rounds
have repeatedly had to draw by hand when a regex hit turned out to be a
negated statement or a passing comparison rather than a real finding.
"""

from __future__ import annotations

import re

from vendor_registry import Fingerprint

# A domain-looking token: at least two dot-separated labels, a plausible
# TLD, found either after "://" or standing alone quoted. Deliberately
# requires a known-shape TLD list rather than "any two labels" to avoid
# matching ordinary dotted identifiers (e.g. "node:sqlite", "os.homedir").
_TLD_PATTERN = r"(?:com|sh|io|net|org|ai|dev|app|co)"
_DOMAIN_RE = re.compile(
    rf"(?:https?://)?([a-zA-Z0-9][a-zA-Z0-9-]*(?:\.[a-zA-Z0-9][a-zA-Z0-9-]*)+\.{_TLD_PATTERN})\b"
)

# A reverse-DNS bundle-identifier-shaped literal: 3+ dot-separated lowercase
# segments starting with a known reverse-DNS TLD-like first label
# (com/org/net/io) -- the shape Apple's CFBundleIdentifier and Android's
# applicationId both use. Deliberately NOT restricted to quoted string
# literals: a real provenance comment (e.g. "Extracted from X
# (com.anysphere.sand) ...") can carry one bare, delimited only by
# parentheses or plain whitespace, not quotes -- the first version of
# this regex required quotes and missed exactly that real case.
_BUNDLE_ID_RE = re.compile(
    r"\b((?:com|org|net|io)(?:\.[a-z0-9][a-z0-9-]*){2,})\b"
)

# A literal HTTP header name: quoted, hyphenated, lowercase-or-mixed-case
# token with at least one internal hyphen, appearing as a dict/object key
# or as the first argument to a `.header(` / `.headers[...]`-shaped call.
_HEADER_RE = re.compile(
    r"['\"`]([a-zA-Z][a-zA-Z0-9]*(?:-[a-zA-Z0-9]+){2,})['\"`]\s*[:=,)]"
)

# A local app-support-style path literal naming a real third-party app's
# support directory, e.g. "Library/Application Support/<Name>".
_PATH_RE = re.compile(r"((?:[A-Za-z0-9_.]+/)*Application Support/[A-Za-z0-9 _.-]+)")


def extract_fingerprints(text: str, source_label: str) -> list[Fingerprint]:
    """Extract all candidate fingerprints from `text`.

    `source_label` is used to build each fingerprint's evidence string
    (e.g. the file name); callers wanting a line number should split the
    text by line and call this per-line with a labeled source_label.
    """
    found: list[Fingerprint] = []

    for m in _DOMAIN_RE.finditer(text):
        found.append(Fingerprint(kind="domain", value=m.group(1), evidence=source_label))

    for m in _BUNDLE_ID_RE.finditer(text):
        found.append(Fingerprint(kind="bundle_id", value=m.group(1), evidence=source_label))

    for m in _HEADER_RE.finditer(text):
        value = m.group(1)
        # A header name must contain a hyphen to be header-shaped at all;
        # the regex already requires 2+, but guard explicitly for clarity
        # and to reject anything that slipped through without one.
        if "-" not in value:
            continue
        found.append(Fingerprint(kind="header_prefix", value=value, evidence=source_label))

    for m in _PATH_RE.finditer(text):
        found.append(Fingerprint(kind="local_path", value=m.group(1), evidence=source_label))

    return found


def extract_fingerprints_per_line(text: str, source_label: str) -> list[Fingerprint]:
    """Same extraction, but each fingerprint's evidence carries a line
    number (source_label:N) instead of the whole file -- useful when the
    caller wants to show exactly where a finding came from."""
    found: list[Fingerprint] = []
    for i, line in enumerate(text.splitlines(), start=1):
        found.extend(extract_fingerprints(line, f"{source_label}:{i}"))
    return found
