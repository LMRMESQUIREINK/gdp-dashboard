"""Resolve whether a bare descriptive label (no repo URL) names one real,
uniquely-identifiable project, or is genuinely ambiguous across several
independently-authored real projects that happen to share the label.

Built from a round auditing an infographic ("12 GitHub Skills That Turn
Claude Code Into an Entire Company") that attaches a specific GitHub star
count to each of 12 one-or-two-word role labels (e.g. "PM Skills",
"Claude SEO", "Google Workspace CLI") with no owner/repo given. Checking
those claims surfaced a real, generalizable gap: a label like "Claude SEO"
matches at least 8 independently-authored real repos with no single
canonical one, while a label like "Co-founder / gstack - Garry Tan" names
exactly one real, singular, famous-author project. Treating both cases
the same way -- either trusting every star-count claim, or disputing every
one as "wrong" -- misses the real distinction: an ambiguous label makes a
numeric claim unverifiable by construction, which is a different finding
from a uniquely-identified claim that is simply inaccurate.

This module never calls a search engine itself. The caller supplies the
candidates it already found (same discipline as this project's other
caller-supplies-what-it-knows modules, e.g. pitch_cost_disclosure_check's
feature keyword or orchestrator-evaluator-primitives' evaluate_fn) -- an
automatic "is this the same project" judgment would require semantic
understanding this module doesn't have and shouldn't fake.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Verdict(Enum):
    NO_CANDIDATES_FOUND = "no_candidates_found"
    UNIQUELY_IDENTIFIED = "uniquely_identified"
    AMBIGUOUS_MANY_CANDIDATES = "ambiguous_many_candidates"


class CountComparison(Enum):
    NOT_COMPARABLE = "not_comparable"  # the matched candidate has no known star count
    MATCH_WITHIN_TOLERANCE = "match_within_tolerance"
    CLAIM_OVERSTATES = "claim_overstates"
    CLAIM_UNDERSTATES = "claim_understates"


@dataclass(frozen=True)
class Candidate:
    """One real, independently-found project that could plausibly be what
    a bare label refers to.

    `same_entity_as`: set by the caller when this candidate is a mirror,
    fork, or alternate listing of ANOTHER candidate already in the same
    call -- e.g. two aggregator pages reporting different star counts for
    the literal same repo. Reference the other candidate's `name` exactly.
    Leave unset when the candidate is a genuinely distinct project, even
    if it shares the same label or concept.

    `subset_of`: set by the caller when this candidate's own description
    states it is a curated subset, fork, or part of a DIFFERENT named
    project (which may be the matched candidate for a different label
    entirely) -- the mechanism this project's own `self-pitch-fact-check`
    build would call a cross-surface claim, surfaced here as a cross-label
    overlap risk instead.
    """

    name: str  # e.g. "garrytan/gstack"
    stars: int | None = None
    note: str = ""
    same_entity_as: str | None = None
    subset_of: str | None = None


@dataclass(frozen=True)
class ReferentResolution:
    verdict: Verdict
    label: str
    claimed_stars: int | None
    candidates: tuple[Candidate, ...]
    matched_candidate: Candidate | None = None
    count_comparison: CountComparison | None = None
    count_gap_pct: float | None = None  # signed: positive = claim overstates
    explanation: str = ""


def _collapse_duplicates(candidates: list[Candidate]) -> list[Candidate]:
    """Merge candidates the caller has explicitly marked as the same
    underlying project (same_entity_as), keeping the one with the highest
    star count as the representative -- a later, more complete aggregator
    reading is not "more correct" by assumption, but a higher star count
    for the same entity is never spuriously lower than reality, so it is
    the safer representative to report."""
    by_name = {c.name: c for c in candidates}
    groups: dict[str, list[Candidate]] = {}
    for c in candidates:
        root = c.same_entity_as if c.same_entity_as in by_name else c.name
        groups.setdefault(root, []).append(c)
        if c.same_entity_as in by_name and c.same_entity_as != root:
            groups.setdefault(root, []).append(by_name[c.same_entity_as])

    seen: set[str] = set()
    distinct: list[Candidate] = []
    for root, members in groups.items():
        key = root
        if key in seen:
            continue
        seen.add(key)
        with_stars = [m for m in members if m.stars is not None]
        rep = max(with_stars, key=lambda m: m.stars) if with_stars else members[0]  # type: ignore[arg-type]
        distinct.append(rep)
    return distinct


def resolve_label_referent(
    label: str,
    claimed_stars: int | None,
    candidates: list[Candidate],
    *,
    tolerance_pct: float = 0.15,
) -> ReferentResolution:
    """Classify whether `label` (plus its attached `claimed_stars` figure,
    if any) can be matched to one real project, or is genuinely ambiguous.

    `tolerance_pct`: how far claimed_stars may differ from a uniquely
    identified candidate's real count before it's flagged as a mismatch
    rather than a match -- default 15%, loose enough to absorb ordinary
    day-to-day organic growth between when a claim was "checked" and when
    it was independently re-verified, without absorbing a real, substantial
    discrepancy.
    """
    cands = tuple(candidates)
    if not cands:
        return ReferentResolution(
            verdict=Verdict.NO_CANDIDATES_FOUND,
            label=label,
            claimed_stars=claimed_stars,
            candidates=cands,
            explanation=(
                f"No real project was found matching the label {label!r}. "
                "The claim cannot be verified or disputed -- there is nothing "
                "to check it against."
            ),
        )

    distinct = _collapse_duplicates(list(cands))

    if len(distinct) > 1:
        with_stars = [c for c in distinct if c.stars is not None]
        spread = ""
        if len(with_stars) >= 2:
            lo = min(c.stars for c in with_stars)  # type: ignore[arg-type]
            hi = max(c.stars for c in with_stars)  # type: ignore[arg-type]
            spread = f" Candidates with known counts span {lo:,} to {hi:,} stars."
        names = ", ".join(sorted(c.name for c in distinct))
        return ReferentResolution(
            verdict=Verdict.AMBIGUOUS_MANY_CANDIDATES,
            label=label,
            claimed_stars=claimed_stars,
            candidates=tuple(distinct),
            explanation=(
                f"The label {label!r} matches {len(distinct)} independently-"
                f"authored real projects ({names}), with no single one "
                f"confirmed canonical.{spread} A star-count claim attached "
                "to this label is unverifiable by construction -- it cannot "
                "be matched to one specific project, which is a different "
                "finding from the claim being wrong."
            ),
        )

    matched = distinct[0]
    if matched.stars is None:
        return ReferentResolution(
            verdict=Verdict.UNIQUELY_IDENTIFIED,
            label=label,
            claimed_stars=claimed_stars,
            candidates=cands,
            matched_candidate=matched,
            count_comparison=CountComparison.NOT_COMPARABLE,
            explanation=(
                f"The label {label!r} resolves to one real project "
                f"({matched.name}), but no star count is available for it "
                "to check the claim against."
            ),
        )

    if claimed_stars is None:
        return ReferentResolution(
            verdict=Verdict.UNIQUELY_IDENTIFIED,
            label=label,
            claimed_stars=None,
            candidates=cands,
            matched_candidate=matched,
            count_comparison=CountComparison.NOT_COMPARABLE,
            explanation=(
                f"The label {label!r} resolves to one real project "
                f"({matched.name}, {matched.stars:,} stars), and no claim "
                "was given to check."
            ),
        )

    gap_pct = (claimed_stars - matched.stars) / matched.stars
    if abs(gap_pct) <= tolerance_pct:
        comparison = CountComparison.MATCH_WITHIN_TOLERANCE
        explanation = (
            f"The label {label!r} resolves to one real project "
            f"({matched.name}), and the claimed {claimed_stars:,} stars is "
            f"within {tolerance_pct:.0%} of the independently-verified "
            f"{matched.stars:,} -- a match, not a coincidence."
        )
    elif gap_pct > 0:
        comparison = CountComparison.CLAIM_OVERSTATES
        explanation = (
            f"The label {label!r} resolves to one real project "
            f"({matched.name}), but the claimed {claimed_stars:,} stars "
            f"overstates its independently-verified {matched.stars:,} by "
            f"{gap_pct:.0%}."
        )
    else:
        comparison = CountComparison.CLAIM_UNDERSTATES
        explanation = (
            f"The label {label!r} resolves to one real project "
            f"({matched.name}), but the claimed {claimed_stars:,} stars "
            f"understates its independently-verified {matched.stars:,} by "
            f"{abs(gap_pct):.0%}."
        )

    return ReferentResolution(
        verdict=Verdict.UNIQUELY_IDENTIFIED,
        label=label,
        claimed_stars=claimed_stars,
        candidates=cands,
        matched_candidate=matched,
        count_comparison=comparison,
        count_gap_pct=gap_pct,
        explanation=explanation,
    )


@dataclass(frozen=True)
class OverlapFinding:
    label_a: str
    label_b: str
    shared_project: str
    # "subset_of" (a separate, smaller project explicitly described as a
    # curated subset/fork of the other), "same_entity_as" (not a
    # separate project at all -- the identical real repository, just
    # found and listed under a different descriptive name, per one
    # label's own candidate annotation), or "shares_matched_project"
    # (no candidate annotation needed at all -- two labels' own
    # UNIQUELY_IDENTIFIED resolutions landed on the literal identical
    # repo, found directly from the resolutions themselves). Kept
    # distinct because they're different claims about the source
    # material, not just different field names.
    relationship: str
    explanation: str


def find_cross_label_overlaps(
    resolutions: dict[str, ReferentResolution],
) -> list[OverlapFinding]:
    """Scan several labels' resolutions for a shared-project overlap, two
    ways:

    1. A candidate under one label that the caller has marked -- via
       `subset_of` OR `same_entity_as` -- as connected to the SAME real
       project matched for a DIFFERENT label. The two relationship kinds
       are checked identically but reported distinctly: `subset_of` says
       a separate, smaller project is a curated subset of the other;
       `same_entity_as` says there is no second project at all -- it is
       the identical repository, just listed under a different
       descriptive name in this label's own candidate search. A
       within-label `same_entity_as` reference (used elsewhere by
       `_collapse_duplicates` to merge two aggregator readings of the
       same repo before judging ambiguity) is not reported here -- only
       a reference crossing into a DIFFERENT label's own matched project
       counts as an overlap.
    2. Two (or more) labels whose own `matched_candidate.name` is
       literally identical -- e.g. three different org-chart roles that
       each resolve, independently and without any candidate annotation,
       to the exact same single repo (a monorepo bundling several
       named sub-products under one shared star count). Reported as
       `shares_matched_project`, deduplicated so an unordered pair is
       reported once, not twice.

    A cross-label overlap is a real risk worth surfacing either way: two
    roles in one org chart or table potentially drawing from one shared
    underlying source without saying so, each given its own separate,
    unreconciled star-count claim (or, for case 2, the SAME star count
    silently backing several different claimed roles at once).
    """
    findings: list[OverlapFinding] = []
    by_label_matched = {
        label: res.matched_candidate.name
        for label, res in resolutions.items()
        if res.matched_candidate is not None
    }

    # Case 2: direct shared-match detection, no candidate annotation needed.
    matched_to_labels: dict[str, list[str]] = {}
    for label, matched_name in by_label_matched.items():
        matched_to_labels.setdefault(matched_name, []).append(label)
    for matched_name, labels_sharing_it in matched_to_labels.items():
        if len(labels_sharing_it) < 2:
            continue
        for i, label_a in enumerate(labels_sharing_it):
            for label_b in labels_sharing_it[i + 1 :]:
                findings.append(
                    OverlapFinding(
                        label_a=label_a,
                        label_b=label_b,
                        shared_project=matched_name,
                        relationship="shares_matched_project",
                        explanation=(
                            f"{label_a!r} and {label_b!r} both resolve, "
                            f"independently, to the exact same project "
                            f"({matched_name!r}) -- the same real star "
                            "count backs both claimed roles at once, with "
                            "no cross-reference between them stated."
                        ),
                    )
                )

    # Case 1: candidate-field (subset_of / same_entity_as) cross-reference.
    relation_phrases = {
        "subset_of": "is explicitly described as a subset of {target!r}",
        "same_entity_as": (
            "is the same real repository as {target!r}, just listed under "
            "a different descriptive name"
        ),
    }
    for label, res in resolutions.items():
        for cand in res.candidates:
            for relationship, target_name in (
                ("subset_of", cand.subset_of),
                ("same_entity_as", cand.same_entity_as),
            ):
                if target_name is None:
                    continue
                for other_label, other_matched in by_label_matched.items():
                    if other_label == label:
                        continue
                    if target_name != other_matched:
                        continue
                    phrase = relation_phrases[relationship].format(target=other_matched)
                    findings.append(
                        OverlapFinding(
                            label_a=label,
                            label_b=other_label,
                            shared_project=other_matched,
                            relationship=relationship,
                            explanation=(
                                f"{label!r} includes a candidate ({cand.name}) "
                                f"that {phrase}, which is also the matched "
                                f"project for {other_label!r}. The two labels "
                                "may draw from one shared underlying project, "
                                "each carrying its own separate, unreconciled "
                                "star-count claim."
                            ),
                        )
                    )
    return findings
