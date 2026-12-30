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

4. MODULE-DESCRIPTION OVERLAP (added from the "ReStructure AI"/Jev
   newsletter round, /notes/jev-restructure-marketing-system-analysis.md).
   The earlier /builds/restructure-ai-gate/ article's own "Module 1:
   Marketing" describes Jev scoring the BUSINESS'S OWN ad performance
   ("is this ad producing real leads, yes or no") to reallocate spend
   by lead quality. A later, separately-published piece from the same
   apparent source -- a newsletter walkthrough literally titled "Jev AI
   Inside a Marketing System" -- never once describes that mechanism.
   Instead it describes Jev tagging COMPETITOR ads for content-research
   angles, a pre-publish content gate, and inbox-message triage (which
   much more closely matches the earlier article's separate "Module 2:
   Sales," not Marketing). Two self-published descriptions of the same
   named module, from the same apparent source, sharing ZERO described
   mechanisms in common on the one thing ("ad lead-scoring for spend
   decisions") both would most need to agree on if describing the same
   system -- not proof either is fabricated, but a real, checkable gap
   worth surfacing rather than silently merged into one story.

5. ROADMAP SNAPSHOT DIFF (added from the same round's Addendum 2 --
   /notes/jev-restructure-marketing-system-analysis.md). The m1 page's
   own "lineup" status table (Marketing/Sales/Ops -> Available now/
   Next/Planned) is exactly the kind of claim that changes over time --
   a department can ship, a planned one can get cut. Rather than leave
   that to be re-checked by eye against a second screenshot someday,
   ``diff_roadmap_snapshots`` takes two timestamped status-table
   snapshots and reports exactly what changed: a status moving, an
   entry appearing for the first time, or one disappearing entirely
   (the sharper, more checkable version of "absent" than this round's
   one-shot completeness check alone could offer against a future
   update).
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


# ---------------------------------------------------------------------------
# 4. Module-description overlap across self-published surfaces
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ModuleMechanismClaim:
    surface: str
    module_name: str
    mechanisms: tuple
    evidence: str = ""


@dataclass(frozen=True)
class ModuleOverlapReport:
    module_name: str
    claims: tuple
    shared_mechanisms: tuple
    surface_only: dict
    any_overlap: bool
    explanation: str


def check_module_description_overlap(
    claims: Sequence[ModuleMechanismClaim],
) -> ModuleOverlapReport:
    """Given 2+ self-published descriptions of the SAME named module
    from (apparently) the same entity, check whether they describe any
    of the same mechanisms at all.

    Each claim's ``mechanisms`` is a tuple of short, caller-supplied
    tags naming what that surface says the module actually does (e.g.
    "scores own ad lead-quality for spend reallocation") -- never
    auto-extracted from prose, the same "the caller supplies what it
    already knows, the module never guesses" discipline every other
    check in this file follows.

    Zero overlap across ALL claims is the strongest, most checkable
    finding this surfaces: it means every surface nominally describing
    the same module names a completely disjoint set of what it does,
    not merely a difference in emphasis or level of detail. Partial
    overlap, or full overlap, are both reported plainly too -- this
    never inflates a real stylistic difference into a false
    contradiction.
    """
    if len(claims) < 2:
        raise ValueError("at least two claims are required to compare")
    names = {c.module_name for c in claims}
    if len(names) != 1:
        raise ValueError("all claims must describe the same module_name")

    mech_sets = [set(c.mechanisms) for c in claims]
    shared = set.intersection(*mech_sets)

    surface_only = {}
    for i, (claim, own) in enumerate(zip(claims, mech_sets)):
        others_union = set()
        for j, other in enumerate(mech_sets):
            if j != i:
                others_union |= other
        surface_only[claim.surface] = tuple(sorted(own - others_union))

    any_overlap = bool(shared)
    module_name = claims[0].module_name
    if any_overlap:
        explanation = (
            f"{len(claims)} surfaces describing '{module_name}' share "
            f"{sorted(shared)!r} in common."
        )
    else:
        explanation = (
            f"{len(claims)} surfaces all describing '{module_name}' "
            "share ZERO mechanisms in common -- each names a "
            "completely disjoint set of what the module actually "
            "does, not just a difference in emphasis or detail."
        )

    return ModuleOverlapReport(
        module_name=module_name,
        claims=tuple(claims),
        shared_mechanisms=tuple(sorted(shared)),
        surface_only=surface_only,
        any_overlap=any_overlap,
        explanation=explanation,
    )


# ---------------------------------------------------------------------------
# 5. Roadmap snapshot diff
# ---------------------------------------------------------------------------


class RoadmapChangeKind(str, Enum):
    STATUS_CHANGED = "STATUS_CHANGED"
    APPEARED = "APPEARED"
    DISAPPEARED = "DISAPPEARED"


@dataclass(frozen=True)
class RoadmapChange:
    name: str
    kind: RoadmapChangeKind
    old_status: Optional[str]
    new_status: Optional[str]


@dataclass(frozen=True)
class RoadmapDiffReport:
    changes: tuple
    unchanged: tuple
    any_changed: bool
    explanation: str


def diff_roadmap_snapshots(
    older: dict,
    newer: dict,
) -> RoadmapDiffReport:
    """Compare two timestamped snapshots of the same status table (e.g.
    the real-structure.ai m1 page's "lineup": {"Marketing": "Available
    now", "Sales": "Next", "Operations": "Planned"}) and report exactly
    what changed between them.

    Three kinds of change, each distinct rather than folded into one
    generic "different":

    - STATUS_CHANGED: present in both snapshots, but the status string
      moved (e.g. "Next" -> "Available now").
    - APPEARED: present in ``newer`` but not ``older`` -- a genuinely
      new entry, not a status change from nothing.
    - DISAPPEARED: present in ``older`` but not ``newer`` -- a
      previously-roadmapped entry that's been cut, distinct from an
      item that was simply never on the roadmap to begin with (that's
      what ``check_completeness_claims``'s NOT_IN_AUTHORITATIVE_SOURCE
      already covers for a single snapshot).

    Both snapshots are plain ``{name: status}`` dicts, the caller's own
    authoritative read of each page at the time it was captured -- this
    function never fetches or infers a snapshot itself, the same
    "caller supplies what it already knows" discipline as every other
    check in this file.
    """
    names = set(older) | set(newer)
    changes = []
    unchanged = []
    for name in sorted(names):
        old_status = older.get(name)
        new_status = newer.get(name)
        if old_status is None and new_status is not None:
            changes.append(
                RoadmapChange(
                    name=name,
                    kind=RoadmapChangeKind.APPEARED,
                    old_status=None,
                    new_status=new_status,
                )
            )
        elif old_status is not None and new_status is None:
            changes.append(
                RoadmapChange(
                    name=name,
                    kind=RoadmapChangeKind.DISAPPEARED,
                    old_status=old_status,
                    new_status=None,
                )
            )
        elif old_status != new_status:
            changes.append(
                RoadmapChange(
                    name=name,
                    kind=RoadmapChangeKind.STATUS_CHANGED,
                    old_status=old_status,
                    new_status=new_status,
                )
            )
        else:
            unchanged.append(name)

    any_changed = bool(changes)
    if any_changed:
        explanation = (
            f"{len(changes)} change(s) across {len(names)} tracked "
            f"entries: {[(c.name, c.kind.value) for c in changes]!r}."
        )
    else:
        explanation = (
            f"No change across {len(names)} tracked entries between "
            "the two snapshots."
        )

    return RoadmapDiffReport(
        changes=tuple(changes),
        unchanged=tuple(sorted(unchanged)),
        any_changed=any_changed,
        explanation=explanation,
    )
