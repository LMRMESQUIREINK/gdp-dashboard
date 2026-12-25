"""
Tests for build_full_verdict_table.py -- the real, complete 12-role
verdict table (the "2-3 weeks" suggested next-move), plus the new
`shares_matched_project` overlap relationship in
label_referent_resolver.py it depends on.

Run with: python3 test_build_full_verdict_table.py
"""

import sys

from label_referent_resolver import Candidate, Verdict, find_cross_label_overlaps, resolve_label_referent
from build_full_verdict_table import ROLES, build_table

PASSED = 0
FAILED = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if condition:
        PASSED += 1
    else:
        FAILED += 1
        print(f"FAIL: {name}" + (f" ({detail})" if detail else ""))


# ---------------------------------------------------------------------
# The complete table: all 12 roles, real verdicts
# ---------------------------------------------------------------------


def test_all_twelve_roles_present():
    check("exactly 12 roles defined", len(ROLES) == 12, str(len(ROLES)))
    resolutions, _ = build_table()
    check("exactly 12 resolutions produced", len(resolutions) == 12, str(len(resolutions)))
    expected_roles = {
        "Co-founder", "Product manager", "Designer", "Design director",
        "Marketing team", "SEO agency", "Executive assistant", "The C-suite",
        "Sales team", "Support desk", "Legal desk", "Company brain",
    }
    check("all 12 infographic roles covered", set(resolutions) == expected_roles)


def test_eight_previously_researched_roles_unchanged():
    resolutions, _ = build_table()
    check("Co-founder still matches", resolutions["Co-founder"].verdict is Verdict.UNIQUELY_IDENTIFIED)
    check("Product manager still ambiguous", resolutions["Product manager"].verdict is Verdict.AMBIGUOUS_MANY_CANDIDATES)
    check("Designer still understates", resolutions["Designer"].count_comparison.value == "claim_understates")
    check("SEO agency still ambiguous", resolutions["SEO agency"].verdict is Verdict.AMBIGUOUS_MANY_CANDIDATES)
    check("Executive assistant still ambiguous", resolutions["Executive assistant"].verdict is Verdict.AMBIGUOUS_MANY_CANDIDATES)
    check("The C-suite still resolves uniquely", resolutions["The C-suite"].verdict is Verdict.UNIQUELY_IDENTIFIED)


# ---------------------------------------------------------------------
# The 4 newly-researched roles
# ---------------------------------------------------------------------


def test_sales_support_legal_resolve_to_the_same_single_repo():
    resolutions, _ = build_table()
    for role in ("Sales team", "Support desk", "Legal desk"):
        res = resolutions[role]
        check(
            f"{role} resolves uniquely",
            res.verdict is Verdict.UNIQUELY_IDENTIFIED,
            detail=str(res.verdict),
        )
        check(
            f"{role} matches anthropics/knowledge-work-plugins",
            res.matched_candidate.name == "anthropics/knowledge-work-plugins",
        )
        check(
            f"{role} has no claimed count (OFFICIAL tag, not a number)",
            res.claimed_stars is None,
        )
        check(
            f"{role} comparison is not_comparable",
            res.count_comparison.value == "not_comparable",
        )


def test_company_brain_is_genuinely_ambiguous_despite_near_exact_official_match():
    resolutions, _ = build_table()
    res = resolutions["Company brain"]
    check(
        "Company brain stays ambiguous despite obsidianmd being a near-exact match",
        res.verdict is Verdict.AMBIGUOUS_MANY_CANDIDATES,
        detail=str(res.verdict),
    )
    check("5 distinct Obsidian Skills candidates kept", len(res.candidates) == 5)


# ---------------------------------------------------------------------
# The new shares_matched_project overlap relationship
# ---------------------------------------------------------------------


def test_sales_support_legal_overlap_detected_and_deduplicated():
    resolutions, overlaps = build_table()
    shared = [f for f in overlaps if f.relationship == "shares_matched_project"]
    check("exactly 3 shares_matched_project findings (3 roles -> C(3,2)=3 pairs)", len(shared) == 3, detail=str(len(shared)))
    pairs = {frozenset((f.label_a, f.label_b)) for f in shared}
    check(
        "all 3 pairs are among Sales/Support/Legal, no duplicate pair",
        pairs == {
            frozenset({"Sales team", "Support desk"}),
            frozenset({"Sales team", "Legal desk"}),
            frozenset({"Support desk", "Legal desk"}),
        },
        detail=str(pairs),
    )
    for f in shared:
        check(
            f"{f.label_a}/{f.label_b} names the shared repo correctly",
            f.shared_project == "anthropics/knowledge-work-plugins",
        )


def test_full_overlap_count_is_exactly_five():
    _, overlaps = build_table()
    check("exactly 5 total overlap findings across all 12 roles", len(overlaps) == 5, detail=str(len(overlaps)))
    by_relationship = {}
    for f in overlaps:
        by_relationship.setdefault(f.relationship, 0)
        by_relationship[f.relationship] += 1
    check(
        "3 shares_matched_project + 1 subset_of + 1 same_entity_as",
        by_relationship == {"shares_matched_project": 3, "subset_of": 1, "same_entity_as": 1},
        detail=str(by_relationship),
    )


def test_two_labels_sharing_a_match_produce_exactly_one_pair():
    res_a = resolve_label_referent("Role A", 1_000, [Candidate("shared/repo", 1_000)])
    res_b = resolve_label_referent("Role B", 2_000, [Candidate("shared/repo", 1_000)])
    res_c = resolve_label_referent("Role C", 3_000, [Candidate("unrelated/repo", 3_000)])
    overlaps = find_cross_label_overlaps({"Role A": res_a, "Role B": res_b, "Role C": res_c})
    shared = [f for f in overlaps if f.relationship == "shares_matched_project"]
    check("exactly 1 pair found for 2 labels sharing a match", len(shared) == 1, detail=str(len(shared)))
    check("Role C (unrelated match) not involved", "Role C" not in (shared[0].label_a, shared[0].label_b))


def test_no_shared_match_overlap_when_every_label_resolves_differently():
    res_a = resolve_label_referent("Role A", 1_000, [Candidate("a/a", 1_000)])
    res_b = resolve_label_referent("Role B", 2_000, [Candidate("b/b", 2_000)])
    overlaps = find_cross_label_overlaps({"Role A": res_a, "Role B": res_b})
    shared = [f for f in overlaps if f.relationship == "shares_matched_project"]
    check("no false-positive shares_matched_project overlap", shared == [])


if __name__ == "__main__":
    test_all_twelve_roles_present()
    test_eight_previously_researched_roles_unchanged()
    test_sales_support_legal_resolve_to_the_same_single_repo()
    test_company_brain_is_genuinely_ambiguous_despite_near_exact_official_match()
    test_sales_support_legal_overlap_detected_and_deduplicated()
    test_full_overlap_count_is_exactly_five()
    test_two_labels_sharing_a_match_produce_exactly_one_pair()
    test_no_shared_match_overlap_when_every_label_resolves_differently()

    print(f"\n{PASSED} passed, {FAILED} failed")
    sys.exit(1 if FAILED else 0)
