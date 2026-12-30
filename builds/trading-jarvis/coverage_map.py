"""Generalized cross-surface coverage/drift checker.

Built from reading linkly-api-mcp-cli (vincanger/linkly-api-mcp-cli), a real
Wasp app that exposes one service layer through a dashboard, a REST API, an
MCP server, and a CLI. Its own test suite (src/mcp/parity.test.ts,
tests/cliParity.test.ts, tests/destructiveFlags.test.ts) hand-writes this exact
pattern three times, once per pair of adjacent surfaces: a source list of real
identifiers (grepped from source, not typed from memory), a hand-maintained
map from each source id to a target id or an explained exclusion
("dashboard-only: consent has to come from the human, not from the app
asking for access"), and three directional assertions - every source id is
mapped, every non-excluded mapped value really exists on the target side, and
every target id is accounted for by the map or a named exception.

This module is that pattern written once, so it doesn't need writing a third
time for a fourth pair of surfaces, in this project or any other repo that
exposes one layer of logic through several independently-maintained
interfaces (a Claude-tool list, a CLI's argparse flags, an MCP server's tool
registry, ...).

What's deliberately NOT generalized: the "excluded" syntax is a plain string
prefix, matching Linkly's own plain-English convention
("dashboard-only: ...", "no-cli: ...") rather than a typed exclusion object -
every project phrases its own escape hatch differently, and forcing one
vocabulary on all of them would be the wrong kind of generalization.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class Finding:
    kind: str
    identifier: str
    detail: str


def _is_excluded(value: str, exclusion_prefix: str) -> bool:
    return value.startswith(exclusion_prefix)


def _exclusion_reason(value: str, exclusion_prefix: str) -> str:
    return value[len(exclusion_prefix):]


def check_source_coverage(source_ids: Sequence[str], mapping: Mapping[str, str]) -> list[Finding]:
    """Every real source id must be mapped, and only real source ids may be mapped.

    Mirrors parity.test.ts's `expect(waspOperationNames()).toEqual(Object.keys(OPERATION_COVERAGE).sort())`:
    an exact-set comparison, not a subset check in either direction.
    """
    source_set = set(source_ids)
    mapped_set = set(mapping.keys())
    findings: list[Finding] = []
    for missing in sorted(source_set - mapped_set):
        findings.append(Finding("missing_source_mapping", missing, "a real source id has no entry in the coverage map"))
    for stale in sorted(mapped_set - source_set):
        findings.append(Finding("stale_source_mapping", stale, "the coverage map maps an id that no longer exists on the source side"))
    return findings


def check_mapped_targets_exist(
    mapping: Mapping[str, str],
    target_ids: Sequence[str],
    exclusion_prefix: str,
    min_reason_len: int = 10,
) -> list[Finding]:
    """Every non-excluded mapped value must be a real target id; every exclusion must carry a real reason."""
    target_set = set(target_ids)
    findings: list[Finding] = []
    for source_id, value in mapping.items():
        if _is_excluded(value, exclusion_prefix):
            reason = _exclusion_reason(value, exclusion_prefix)
            if len(reason.strip()) < min_reason_len:
                findings.append(Finding("thin_exclusion_reason", source_id, f"exclusion reason is only {len(reason.strip())} chars: {reason!r}"))
            continue
        if value not in target_set:
            findings.append(Finding("missing_target", source_id, f"maps to {value!r}, which doesn't exist on the target side"))
    return findings


def check_target_accounting(
    target_ids: Sequence[str],
    mapping: Mapping[str, str],
    exclusion_prefix: str,
    extra_exceptions: Mapping[str, str] | None = None,
    min_reason_len: int = 10,
) -> list[Finding]:
    """Every real target id must be reachable: mapped-to by a non-excluded source entry,
    or separately excepted with its own real reason (Linkly's MCP_ONLY_TOOLS / TOOL_TO_CLI's
    "no-cli:" entries - target-side items with no source-side counterpart at all).
    """
    extra_exceptions = extra_exceptions or {}
    target_set = set(target_ids)
    mapped_to = {v for v in mapping.values() if not _is_excluded(v, exclusion_prefix)}
    findings: list[Finding] = []

    for exc_id, reason in extra_exceptions.items():
        if exc_id not in target_set:
            findings.append(Finding("stale_exception", exc_id, "an exception names a target id that doesn't exist"))
        if len(reason.strip()) < min_reason_len:
            findings.append(Finding("thin_exclusion_reason", exc_id, f"exception reason is only {len(reason.strip())} chars: {reason!r}"))

    accounted = mapped_to | set(extra_exceptions.keys())
    for target_id in sorted(target_set):
        if target_id not in accounted:
            findings.append(Finding("unaccounted_target", target_id, "a real target id is covered by neither the coverage map nor an exception"))
    return findings


def audit_coverage(
    source_ids: Sequence[str],
    mapping: Mapping[str, str],
    target_ids: Sequence[str],
    exclusion_prefix: str,
    extra_exceptions: Mapping[str, str] | None = None,
    min_reason_len: int = 10,
) -> list[Finding]:
    """All three directional checks, in the order Linkly's own three `it()` blocks run them."""
    findings: list[Finding] = []
    findings += check_source_coverage(source_ids, mapping)
    findings += check_mapped_targets_exist(mapping, target_ids, exclusion_prefix, min_reason_len)
    findings += check_target_accounting(target_ids, mapping, exclusion_prefix, extra_exceptions, min_reason_len)
    return findings


def check_property_agreement(canonical_id: str, surfaces: Mapping[str, bool | None]) -> Finding | None:
    """Destructive-flags-style check: several surfaces each report a boolean safety property
    for the same logical operation (OpenAPI x-destructive, MCP destructiveHint, CLI --yes
    requirement, in Linkly's own case). A surface that doesn't define the operation at all
    passes None and is skipped, not treated as "false" - a tool missing from one surface is a
    coverage problem (caught by audit_coverage), not a disagreement about its destructiveness.
    """
    defined = {name: value for name, value in surfaces.items() if value is not None}
    if len(defined) < 2:
        return None
    values = set(defined.values())
    if len(values) > 1:
        detail = ", ".join(f"{name}={value}" for name, value in sorted(defined.items()))
        return Finding("property_mismatch", canonical_id, f"surfaces disagree: {detail}")
    return None


def check_property_agreement_batch(
    surfaces_by_operation: Mapping[str, Mapping[str, bool | None]],
) -> list[Finding]:
    """`check_property_agreement` over a whole operation→surfaces table."""
    findings: list[Finding] = []
    for canonical_id, surfaces in surfaces_by_operation.items():
        finding = check_property_agreement(canonical_id, surfaces)
        if finding:
            findings.append(finding)
    return findings
