"""
Given a tool's claimed vendor/product and the structural infrastructure
fingerprints found in its own source, report where those fingerprints
consistently resolve to a DIFFERENT, specific, named vendor than the one
claimed -- without asserting fraud or confusion. The finding is a prompt
for a human to check whether the project's own docs explain the
dependency (a real, disclosed architectural fact, as this project found
to be the case for grokbot-notch/"Grok Bot" running on Cursor's real
acquired infrastructure after the SpaceX/Anysphere deal) rather than a
verdict that the dependency is wrong.

Severity scales with how many INDEPENDENT fingerprint categories
(domain, bundle_id, header_prefix, local_path) agree on the same other
vendor -- a single matching category is a weak, possibly coincidental
signal; three or more independent categories all pointing the same way
is the kind of concentration that is very unlikely to be an accident,
exactly the pattern this round found in grokbot-notch/server.mjs.
"""

from __future__ import annotations

from dataclasses import dataclass

from vendor_registry import Fingerprint, Registry


@dataclass(frozen=True)
class MismatchFinding:
    claimed_vendor: str
    resolved_vendor: str
    matched_categories: tuple[str, ...]
    fingerprints: tuple[Fingerprint, ...]
    severity: str  # "weak" | "moderate" | "strong"
    note: str


def _severity_for(category_count: int) -> str:
    if category_count >= 3:
        return "strong"
    if category_count == 2:
        return "moderate"
    return "weak"


def check_vendor_consistency(
    claimed_vendor: str,
    fingerprints: list[Fingerprint],
    registry: Registry,
) -> list[MismatchFinding]:
    """Group fingerprints by resolved vendor, excluding ones that resolve
    to `claimed_vendor` itself or to nothing known, and report a finding
    per OTHER resolved vendor.

    `claimed_vendor` is matched case-insensitively against each
    registry vendor's own `name`, so a registry entry literally named
    the claimed vendor is correctly excluded from mismatch findings.
    """
    by_vendor: dict[str, list[Fingerprint]] = {}
    for fp in fingerprints:
        resolved = registry.resolve(fp)
        if resolved is None:
            continue
        if resolved.strip().lower() == claimed_vendor.strip().lower():
            continue
        by_vendor.setdefault(resolved, []).append(fp)

    findings: list[MismatchFinding] = []
    for vendor, fps in by_vendor.items():
        categories = tuple(sorted({fp.kind for fp in fps}))
        severity = _severity_for(len(categories))
        findings.append(
            MismatchFinding(
                claimed_vendor=claimed_vendor,
                resolved_vendor=vendor,
                matched_categories=categories,
                fingerprints=tuple(fps),
                severity=severity,
                note=(
                    f"{len(categories)} independent fingerprint categories "
                    f"({', '.join(categories)}) resolve to {vendor!r}, not the "
                    f"claimed vendor {claimed_vendor!r}. This may be a real, "
                    f"undisclosed architectural dependency rather than an error -- "
                    f"check whether the project's own docs explain it."
                ),
            )
        )

    # Deterministic order: strongest finding first, then by vendor name.
    order = {"strong": 0, "moderate": 1, "weak": 2}
    findings.sort(key=lambda f: (order[f.severity], f.resolved_vendor))
    return findings
