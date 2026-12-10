"""
Generalizes two real findings from this project's SARA/S.C.A.L.A. round
(/notes/scala-sara-pitch-analysis.md), both of the same shape: a
commercial PITCH makes a specific, checkable claim about a system that
has its own, more-authoritative technical documentation elsewhere --
and the pitch's claim can be checked directly against that
documentation instead of just read on its own word.

1. ARCHITECTURE CLAIM vs. DOCUMENTED MECHANISM. The S.C.A.L.A. pitch
   states its AI "runs on a self-hosted LLaMA model -- no per-token API
   costs, no data leaving our servers." The same author's own
   open-source repo (already cloned and read in an earlier round,
   /builds/restructure-ai-gate/) documents the real primary LLM chain
   as Groq -> Cerebras -> SambaNova -> Mistral -- third-party cloud
   APIs, with Ollama appearing only as an optional LOCAL EMBEDDING
   provider, never the primary chat/reasoning engine. This is a direct,
   checkable contradiction, not merely an unverifiable claim.

2. COMPLETENESS CLAIM vs. AUTHORITATIVE PER-ITEM STATUS. The pitch
   presents "14 vertical modules, each pre-configured for its
   industry... Vertical tools work out of the box" as if all 14 are
   equally complete. The same repo's own vertical table marks each
   vertical's status explicitly ("Yes" = has a dedicated brain,
   "Definition only" = schema only, no brain) -- and 3 of the pitch's
   14 claimed modules (ShopOS, WellnessOS, ServiceOS) are marked
   "Definition only" there.

Both checks compare a pitch's claim against a NAMED, AUTHORITATIVE
source's own documented facts -- never against web opinion, inference,
or a guess at what "should" be true. The caller supplies the
authoritative facts; this module only applies the correct comparison
logic to them, the same "the caller supplies what it already knows,
the module never guesses" discipline this project applies elsewhere
(assessment.AssessmentRequest.gate_declined_scopes,
pitch_cost_disclosure_check's caller-supplied feature keyword).

A third, smaller mechanism closes a related gap: when the SAME entity
states a different headline count for the same thing across several of
its own self-published surfaces (a GitHub README, a Medium post, a
Product Hunt listing, a freelance profile), with none of them
cross-referencing another, that disagreement is itself worth
surfacing -- not because any one figure is provably wrong, but because
nothing reconciles them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Sequence


# ---------------------------------------------------------------------------
# 1. Architecture claim vs. documented mechanism
# ---------------------------------------------------------------------------


class ArchitectureVerdict(str, Enum):
    CONTRADICTED = "CONTRADICTED"
    CONSISTENT = "CONSISTENT"
    NOT_MENTIONED = "NOT_MENTIONED"
    NOT_ASSESSABLE = "NOT_ASSESSABLE"


@dataclass(frozen=True)
class ArchitectureCheckResult:
    verdict: ArchitectureVerdict
    matched_claim_terms: tuple
    matched_contradicting_terms: tuple
    explanation: str


def _find_hits(text: str, terms: Sequence[str]) -> tuple:
    lowered = text.lower()
    return tuple(t for t in terms if t.lower() in lowered)


def check_architecture_claim(
    pitch_text: str,
    claimed_terms: Sequence[str],
    authoritative_text: str,
    contradicting_terms: Sequence[str],
    confirming_terms: Sequence[str] = (),
) -> ArchitectureCheckResult:
    """Check whether a pitch's architecture/infra claim (named by
    ``claimed_terms``, e.g. ["self-hosted", "llama"]) is contradicted by
    what the authoritative source actually documents.

    ``contradicting_terms`` names the REAL documented mechanism that
    would make the pitch's claim false if present (e.g. the real cloud
    provider chain). ``confirming_terms`` optionally names terms that
    would instead corroborate the pitch's claim if found.

    Never infers a contradiction from absence alone -- only a positive
    hit on ``contradicting_terms`` in the authoritative source counts.
    """
    claim_hits = _find_hits(pitch_text, claimed_terms)
    if not claim_hits:
        return ArchitectureCheckResult(
            verdict=ArchitectureVerdict.NOT_MENTIONED,
            matched_claim_terms=(),
            matched_contradicting_terms=(),
            explanation="The pitch never makes this claim; nothing to check.",
        )

    contradicting_hits = _find_hits(authoritative_text, contradicting_terms)
    confirming_hits = _find_hits(authoritative_text, confirming_terms)

    if contradicting_hits:
        return ArchitectureCheckResult(
            verdict=ArchitectureVerdict.CONTRADICTED,
            matched_claim_terms=claim_hits,
            matched_contradicting_terms=contradicting_hits,
            explanation=(
                f"The pitch claims {claim_hits!r}, but the authoritative "
                f"source documents {contradicting_hits!r} as the real "
                "mechanism -- a direct contradiction, not merely "
                "unverifiable."
            ),
        )

    if confirming_hits:
        return ArchitectureCheckResult(
            verdict=ArchitectureVerdict.CONSISTENT,
            matched_claim_terms=claim_hits,
            matched_contradicting_terms=(),
            explanation=(
                f"The pitch's claim {claim_hits!r} is corroborated by "
                f"{confirming_hits!r} in the authoritative source."
            ),
        )

    return ArchitectureCheckResult(
        verdict=ArchitectureVerdict.NOT_ASSESSABLE,
        matched_claim_terms=claim_hits,
        matched_contradicting_terms=(),
        explanation=(
            "The pitch makes this claim, but the authoritative source "
            "neither confirms nor contradicts it from the terms given."
        ),
    )


# ---------------------------------------------------------------------------
# 2. Completeness claim vs. authoritative per-item status
# ---------------------------------------------------------------------------


class CompletenessVerdict(str, Enum):
    MATCHES_CLAIM = "MATCHES_CLAIM"
    OVERSTATED = "OVERSTATED"
    NOT_IN_AUTHORITATIVE_SOURCE = "NOT_IN_AUTHORITATIVE_SOURCE"


@dataclass(frozen=True)
class CompletenessCheckResult:
    item: str
    verdict: CompletenessVerdict
    authoritative_status: Optional[str]
    explanation: str


def check_completeness_claims(
    claimed_items: Sequence[str],
    authoritative_status: dict,
    complete_tier_values: Sequence[str] = ("Yes",),
) -> list:
    """For each item the pitch presents as uniformly complete, check its
    real status in an authoritative per-item table.

    ``authoritative_status`` maps item name -> its documented status
    string (e.g. "Yes" or "Definition only"). ``complete_tier_values``
    names which status strings count as "actually complete" -- anything
    else is an overstatement if the pitch claims it's complete.
    """
    results = []
    for item in claimed_items:
        status = authoritative_status.get(item)
        if status is None:
            results.append(
                CompletenessCheckResult(
                    item=item,
                    verdict=CompletenessVerdict.NOT_IN_AUTHORITATIVE_SOURCE,
                    authoritative_status=None,
                    explanation=(
                        f"'{item}' is claimed in the pitch but doesn't "
                        "appear in the authoritative source at all."
                    ),
                )
            )
        elif status in complete_tier_values:
            results.append(
                CompletenessCheckResult(
                    item=item,
                    verdict=CompletenessVerdict.MATCHES_CLAIM,
                    authoritative_status=status,
                    explanation=(
                        f"'{item}' is documented as '{status}', matching "
                        "the pitch's claim of completeness."
                    ),
                )
            )
        else:
            results.append(
                CompletenessCheckResult(
                    item=item,
                    verdict=CompletenessVerdict.OVERSTATED,
                    authoritative_status=status,
                    explanation=(
                        f"'{item}' is presented in the pitch as a "
                        "fully pre-configured module, but the "
                        f"authoritative source documents it as "
                        f"'{status}' -- a real gap between the pitch "
                        "and its own more-authoritative source."
                    ),
                )
            )
    return results


# ---------------------------------------------------------------------------
# 3. Cross-surface count reconciliation
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SurfaceClaim:
    surface: str
    count: int
    evidence: str
    cross_references: tuple = field(default_factory=tuple)


@dataclass(frozen=True)
class CrossSurfaceReport:
    claims: tuple
    all_agree: bool
    min_count: int
    max_count: int
    spread: int
    any_cross_referenced: bool
    explanation: str


def check_cross_surface_counts(claims: Sequence[SurfaceClaim]) -> CrossSurfaceReport:
    """Report whether several of an entity's own self-published surfaces
    state the same headline count for the same thing.

    Doesn't accuse any single figure of being wrong -- only reports the
    spread and whether any surface explicitly cross-references another
    (via ``cross_references`` naming the other surface by name), which
    would explain an apparent disagreement rather than leaving it
    unreconciled.
    """
    if not claims:
        raise ValueError("at least one claim is required")

    counts = [c.count for c in claims]
    min_count, max_count = min(counts), max(counts)
    all_agree = min_count == max_count
    any_cross_referenced = any(c.cross_references for c in claims)

    if all_agree:
        explanation = (
            f"All {len(claims)} surfaces agree on {min_count}."
        )
    elif any_cross_referenced:
        explanation = (
            f"Surfaces disagree ({min_count}-{max_count}), but at least "
            "one explicitly cross-references another, which may explain "
            "the difference rather than leave it unreconciled."
        )
    else:
        explanation = (
            f"{len(claims)} self-published surfaces state counts "
            f"ranging from {min_count} to {max_count} for the same "
            "thing, with none cross-referencing another -- a real, "
            "unreconciled disagreement, not necessarily a lie on any "
            "one surface."
        )

    return CrossSurfaceReport(
        claims=tuple(claims),
        all_agree=all_agree,
        min_count=min_count,
        max_count=max_count,
        spread=max_count - min_count,
        any_cross_referenced=any_cross_referenced,
        explanation=explanation,
    )
