"""
A small, caller-extensible registry mapping structural infrastructure
identifiers (domains, bundle IDs, HTTP header-name prefixes, local
app-support-path markers) to the real vendor they belong to.

Deliberately not auto-populated from any live lookup -- the caller supplies
what it has already confirmed, the same "caller supplies what it already
knows, the module never guesses" discipline this project's other checkers
follow (pitch_cost_disclosure_check's feature keyword,
assessment.AssessmentRequest.gate_declined_scopes). A registry entry here
should only be added once a human has actually confirmed the identifier
belongs to that vendor -- never inferred from the identifier's name alone.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class VendorRecord:
    """One vendor's known, confirmed structural identifiers.

    Every tuple is matched by substring/prefix, not exact equality, since
    real-world identifiers vary (e.g. multiple subdomains of one backend,
    several header names sharing one vendor prefix).
    """

    name: str
    domain_suffixes: tuple[str, ...] = ()
    bundle_id_prefixes: tuple[str, ...] = ()
    header_prefixes: tuple[str, ...] = ()
    path_markers: tuple[str, ...] = ()

    def matches(self, fp: "Fingerprint") -> bool:
        value = fp.value.lower()
        if fp.kind == "domain":
            return any(value == s or value.endswith("." + s) or s in value for s in self.domain_suffixes)
        if fp.kind == "bundle_id":
            return any(value.startswith(p.lower()) for p in self.bundle_id_prefixes)
        if fp.kind == "header_prefix":
            return any(value.startswith(p.lower()) for p in self.header_prefixes)
        if fp.kind == "local_path":
            return any(m.lower() in value for m in self.path_markers)
        return False


@dataclass(frozen=True)
class Fingerprint:
    """One extracted structural identifier."""

    kind: str  # "domain" | "bundle_id" | "header_prefix" | "local_path"
    value: str
    evidence: str  # where it was found (e.g. "server.mjs:24")

    def __post_init__(self) -> None:
        if self.kind not in {"domain", "bundle_id", "header_prefix", "local_path"}:
            raise ValueError(f"unknown fingerprint kind: {self.kind!r}")
        if not self.value.strip():
            raise ValueError("fingerprint value must not be empty")


@dataclass(frozen=True)
class Registry:
    """A caller-built collection of VendorRecords."""

    vendors: tuple[VendorRecord, ...] = field(default_factory=tuple)

    def resolve(self, fp: Fingerprint) -> str | None:
        """Return the first vendor name whose record matches this fingerprint,
        or None if no known vendor's identifiers match it."""
        for vendor in self.vendors:
            if vendor.matches(fp):
                return vendor.name
        return None


def default_registry() -> Registry:
    """A starter registry seeded only with vendor identifiers this project
    has itself directly confirmed (not guessed from a name) while analyzing
    real sources. Callers should extend this with their own confirmed
    entries rather than relying on this list growing to cover every vendor.
    """
    return Registry(
        vendors=(
            VendorRecord(
                name="Anysphere (Cursor)",
                # Confirmed 2026-12: api2.cursor.sh is Cursor's real backend
                # domain, independently corroborated by multiple third-party
                # Cursor-API reverse-engineering projects
                # (zhx47/cursor-api, eisbaw/cursor_api_demo, and others).
                domain_suffixes=("cursor.sh",),
                # Confirmed via a real "Extracted from ... (com.anysphere.sand)"
                # provenance comment found in grokbot-notch's own
                # public/motion-lab.js.
                bundle_id_prefixes=("com.anysphere.",),
                # Confirmed real via two independent codebases
                # (grokbot-notch/server.mjs and akitaonrails/ai-usagebar)
                # sending/expecting the identical header set against the
                # same real backend.
                header_prefixes=("x-cursor-",),
                # Cursor's real local Electron app-support directory name.
                path_markers=("Application Support/Cursor",),
            ),
        )
    )
