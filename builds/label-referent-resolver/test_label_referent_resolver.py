"""Tests for label_referent_resolver.py, built from real candidate data
gathered while auditing "12 GitHub Skills That Turn Claude Code Into an
Entire Company" (Adarsh Subham, Medium, infographic dated "stars checked
14 Dec 2026"). Every fixture below is this round's own real web-search
findings, not synthetic data -- see /notes/ for the full write-up.
"""

import sys

from label_referent_resolver import (
    Candidate,
    CountComparison,
    Verdict,
    find_cross_label_overlaps,
    resolve_label_referent,
)

PASSED = 0
FAILED = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if condition:
        PASSED += 1
    else:
        FAILED += 1
        print(f"FAIL: {name} {detail}")


# ---------------------------------------------------------------------------
# Case 1: "Co-founder" / gstack -- UNIQUELY_IDENTIFIED, near-exact match.
# Claimed 144,000 stars. Independently confirmed via GitRanks at 142,958
# stars dated Dec 14, 2026 -- the SAME date the infographic states it
# checked stars on. 0.7% gap, well within tolerance.
# ---------------------------------------------------------------------------

def test_gstack_resolves_and_matches():
    res = resolve_label_referent(
        "Co-founder",
        144_000,
        [Candidate("garrytan/gstack", 142_958, note="GitRanks, Dec 14 2026")],
    )
    check("gstack verdict", res.verdict is Verdict.UNIQUELY_IDENTIFIED)
    check("gstack matched", res.matched_candidate.name == "garrytan/gstack")
    check(
        "gstack within tolerance",
        res.count_comparison is CountComparison.MATCH_WITHIN_TOLERANCE,
        detail=str(res.count_comparison),
    )
    check("gstack gap small", abs(res.count_gap_pct) < 0.02, detail=str(res.count_gap_pct))


# ---------------------------------------------------------------------------
# Case 2: "Design director" / Impeccable -- UNIQUELY_IDENTIFIED, near-exact
# once back-calculated to the stated check date. Claimed 126,000. Star
# History reports 129.2k as of Dec 21 2026 with "~2.9k stars gained that
# week" -- subtracting that growth lands the Dec 14 figure at ~126.3k.
# ---------------------------------------------------------------------------

def test_impeccable_resolves_and_matches():
    res = resolve_label_referent(
        "Design director",
        126_000,
        [Candidate("pbakaus/impeccable", 126_300, note="back-calculated to Dec 14 2026")],
    )
    check("impeccable verdict", res.verdict is Verdict.UNIQUELY_IDENTIFIED)
    check(
        "impeccable within tolerance",
        res.count_comparison is CountComparison.MATCH_WITHIN_TOLERANCE,
        detail=str(res.count_comparison),
    )


# ---------------------------------------------------------------------------
# Case 3: "Marketing team" / Marketing Skills -- UNIQUELY_IDENTIFIED,
# near-exact. Claimed 66,000. GitRanks reports 67,017 as of Dec 18 2026,
# AFTER the infographic's own stated Dec 14 check date -- consistent with
# real organic growth, not a contradiction.
# ---------------------------------------------------------------------------

def test_marketingskills_resolves_and_matches():
    res = resolve_label_referent(
        "Marketing team",
        66_000,
        [Candidate("coreyhaines31/marketingskills", 67_017, note="GitRanks, Dec 18 2026")],
    )
    check("marketingskills verdict", res.verdict is Verdict.UNIQUELY_IDENTIFIED)
    check(
        "marketingskills within tolerance",
        res.count_comparison is CountComparison.MATCH_WITHIN_TOLERANCE,
        detail=str(res.count_comparison),
    )


# ---------------------------------------------------------------------------
# Case 4: "Designer" / UI UX Pro Max -- UNIQUELY_IDENTIFIED, but a REAL,
# substantial count mismatch. Claimed 104,000. A dated source puts the
# real count at 163,486 on Dec 14, 2026 -- the exact stated check date.
# This is the sharpest finding of the round: a ~36% understatement, not a
# coincidence of timing like the three cases above.
# ---------------------------------------------------------------------------

def test_ui_ux_pro_max_resolves_but_understates():
    res = resolve_label_referent(
        "Designer",
        104_000,
        [Candidate("nextlevelbuilder/ui-ux-pro-max-skill", 163_486, note="dated Dec 14 2026")],
    )
    check("ui-ux-pro-max verdict", res.verdict is Verdict.UNIQUELY_IDENTIFIED)
    check(
        "ui-ux-pro-max understates",
        res.count_comparison is CountComparison.CLAIM_UNDERSTATES,
        detail=str(res.count_comparison),
    )
    check(
        "ui-ux-pro-max gap direction and size",
        res.count_gap_pct < -0.30,
        detail=str(res.count_gap_pct),
    )


# ---------------------------------------------------------------------------
# Case 5: "SEO agency" / Claude SEO -- AMBIGUOUS. At least 8 independently
# -authored real repos share the concept with no single canonical one;
# none of them had a confirmed star count matching the claimed 36,000.
# ---------------------------------------------------------------------------

def test_claude_seo_is_ambiguous():
    candidates = [
        Candidate("davidamom/claude-seo"),
        Candidate("rudycelekli/claude-seo"),
        Candidate("dajiaohuang/claude-seo"),
        Candidate("AgriciDaniel/claude-seo"),
        Candidate("arnoldwender/claude-seo"),
        Candidate("threadali/claude-seo-agency"),
        Candidate("seranking/seo-skills"),
        Candidate("Bhanunamikaze/Agentic-SEO-Skill"),
    ]
    res = resolve_label_referent("SEO agency", 36_000, candidates)
    check("claude-seo verdict", res.verdict is Verdict.AMBIGUOUS_MANY_CANDIDATES)
    check("claude-seo keeps all 8 distinct", len(res.candidates) == 8)
    check("claude-seo explanation names count", "8" in res.explanation)


# ---------------------------------------------------------------------------
# Case 6: "Executive assistant" / Google Workspace CLI -- AMBIGUOUS, the
# sharpest demonstration that a close numeric match to ONE candidate does
# NOT by itself resolve a label when other structurally different real
# candidates exist. The official googleworkspace/cli repo's reported
# 32,894 stars is very close to the claimed 33,000 -- but a skill inside a
# completely separate, unrelated 435-skill marketplace
# (alirezarezvani/claude-skills) also legitimately matches the bare label,
# and a third, tiny, genuinely unrelated project (13 stars) does too.
# ---------------------------------------------------------------------------

def test_google_workspace_cli_is_ambiguous_despite_close_match():
    candidates = [
        Candidate("googleworkspace/cli", 32_894, note="SkillsLLM"),
        Candidate(
            "alirezarezvani/claude-skills (google-workspace-cli subdir)",
            None,
            note="one skill inside a 435-skill marketplace",
        ),
        Candidate("andmarios/google-workspace-skill", 13),
    ]
    res = resolve_label_referent("Executive assistant", 33_000, candidates)
    check(
        "google-workspace-cli verdict stays ambiguous",
        res.verdict is Verdict.AMBIGUOUS_MANY_CANDIDATES,
        detail=str(res.verdict),
    )
    check("google-workspace-cli keeps all 3 distinct", len(res.candidates) == 3)


# ---------------------------------------------------------------------------
# Case 7: "The C-suite" / Claude Skills * 435 -- UNIQUELY_IDENTIFIED. The
# distinctive "435" qualifier (not just "Claude Skills" alone) narrows this
# to exactly one real repo, alirezarezvani/claude-skills, whose own
# CLAUDE.md states "435 production-ready skills" -- even though that same
# repo's own GitHub title/description is stale at "410". That cross-
# surface mismatch is a DIFFERENT, secondary finding (what the matched
# repo says about itself, not whether the label resolves), already covered
# by this project's existing self-pitch-fact-check build.
# ---------------------------------------------------------------------------

def test_claude_skills_435_resolves_uniquely():
    res = resolve_label_referent(
        "The C-suite",
        31_000,
        [Candidate("alirezarezvani/claude-skills", None, note="435 skills per its own CLAUDE.md, 410 in its stale GitHub title")],
    )
    check("claude-skills-435 verdict", res.verdict is Verdict.UNIQUELY_IDENTIFIED)
    check(
        "claude-skills-435 not comparable (no confirmed star count)",
        res.count_comparison is CountComparison.NOT_COMPARABLE,
    )


# ---------------------------------------------------------------------------
# Case 8: cross-label overlap -- "PM Skills" (claimed 29,000) and "Claude
# Skills * 435" (claimed 31,000) are presented as two separate, unrelated
# roles with two separate star-count claims. But rampstackco/claude-
# skills-pm describes itself, in its own real GitHub description, as "a
# PM-focused 12-skill curated subset of claude-skills" -- i.e. a subset of
# the SAME alirezarezvani/claude-skills matched for "The C-suite" above.
# ---------------------------------------------------------------------------

def test_pm_skills_is_ambiguous_and_overlaps_claude_skills_435():
    pm_candidates = [
        Candidate("product-on-purpose/pm-skills", note="68 skills, Apache 2.0"),
        Candidate("aroyburman-codes/pm-skills", note="17 frameworks"),
        Candidate("pratikshadake/claude-product-management-skills"),
        Candidate("Mehdibargach/claude-code-pm-skills", note="20 skills"),
        Candidate("Digidai/product-manager-skills"),
        Candidate(
            "rampstackco/claude-skills-pm",
            note="a PM-focused 12-skill curated subset of claude-skills",
            subset_of="alirezarezvani/claude-skills",
        ),
        Candidate("aminerhanemi/pm-skills"),
    ]
    pm_res = resolve_label_referent("Product manager", 29_000, pm_candidates)
    check("pm-skills verdict", pm_res.verdict is Verdict.AMBIGUOUS_MANY_CANDIDATES)

    csuite_res = resolve_label_referent(
        "The C-suite",
        31_000,
        [Candidate("alirezarezvani/claude-skills", None)],
    )

    overlaps = find_cross_label_overlaps(
        {"Product manager": pm_res, "The C-suite": csuite_res}
    )
    check("overlap detected", len(overlaps) == 1, detail=str(overlaps))
    if overlaps:
        check("overlap names the right pair", overlaps[0].label_a == "Product manager")
        check(
            "overlap names the shared project",
            overlaps[0].shared_project == "alirezarezvani/claude-skills",
        )
        check(
            "overlap relationship is subset_of",
            overlaps[0].relationship == "subset_of",
            detail=overlaps[0].relationship,
        )


# ---------------------------------------------------------------------------
# Case 9: a SECOND, distinct cross-label overlap via `same_entity_as`
# rather than `subset_of` -- "Executive assistant" / Google Workspace CLI
# (claimed 33,000) surfaces a real candidate that is not a separate
# project at all: a `google-workspace-cli` sub-skill folder living
# *inside* the exact same `alirezarezvani/claude-skills` marketplace
# repo independently matched for "The C-suite" above. Generalizes
# find_cross_label_overlaps to catch this shape too, not just subset_of.
# ---------------------------------------------------------------------------

def test_google_workspace_cli_overlaps_claude_skills_435_via_same_entity_as():
    exec_candidates = [
        Candidate("googleworkspace/cli", 32_894, note="official, near-exact match"),
        Candidate(
            "google-workspace-cli (sub-skill folder)",
            note="a sub-skill folder inside alirezarezvani/claude-skills, not a separate repo",
            same_entity_as="alirezarezvani/claude-skills",
        ),
        Candidate("andmarios/google-workspace-skill", 13, note="genuinely unrelated, tiny"),
    ]
    exec_res = resolve_label_referent("Executive assistant", 33_000, exec_candidates)
    check(
        "google-workspace-cli stays ambiguous despite a close match",
        exec_res.verdict is Verdict.AMBIGUOUS_MANY_CANDIDATES,
        detail=str(exec_res.verdict),
    )

    csuite_res = resolve_label_referent(
        "The C-suite", 31_000, [Candidate("alirezarezvani/claude-skills", None)]
    )

    overlaps = find_cross_label_overlaps(
        {"Executive assistant": exec_res, "The C-suite": csuite_res}
    )
    check("same_entity_as overlap detected", len(overlaps) == 1, detail=str(overlaps))
    if overlaps:
        check(
            "overlap names the right pair",
            overlaps[0].label_a == "Executive assistant"
            and overlaps[0].label_b == "The C-suite",
        )
        check(
            "overlap names the shared project",
            overlaps[0].shared_project == "alirezarezvani/claude-skills",
        )
        check(
            "overlap relationship is same_entity_as, not subset_of",
            overlaps[0].relationship == "same_entity_as",
            detail=overlaps[0].relationship,
        )


def test_within_label_same_entity_as_is_not_reported_as_a_cross_label_overlap():
    # same_entity_as used WITHIN one label's own candidate list (to
    # collapse two aggregator readings of the identical repo, per
    # test_same_entity_collapse_resolves_to_one above) must not also be
    # reported as a cross-label overlap just because it happens to name
    # a project string -- only a reference crossing into a DIFFERENT
    # label's own matched project counts.
    candidates = [
        Candidate("owner/repo", 50_000, note="aggregator A"),
        Candidate(
            "owner/repo (mirror listing)",
            48_000,
            note="aggregator B",
            same_entity_as="owner/repo",
        ),
    ]
    res = resolve_label_referent("Solo role", 50_500, candidates)
    overlaps = find_cross_label_overlaps({"Solo role": res})
    check("no spurious within-label overlap", overlaps == [], detail=str(overlaps))


# ---------------------------------------------------------------------------
# Discrimination / structural tests
# ---------------------------------------------------------------------------

def test_no_candidates_found():
    res = resolve_label_referent("Totally made-up label", 5_000, [])
    check("no-candidates verdict", res.verdict is Verdict.NO_CANDIDATES_FOUND)
    check("no-candidates has no match", res.matched_candidate is None)


def test_no_claim_given_still_resolves():
    res = resolve_label_referent(
        "Design director", None, [Candidate("pbakaus/impeccable", 126_300)]
    )
    check("no-claim verdict", res.verdict is Verdict.UNIQUELY_IDENTIFIED)
    check("no-claim not comparable", res.count_comparison is CountComparison.NOT_COMPARABLE)


def test_overstatement_direction():
    res = resolve_label_referent(
        "Test role", 200_000, [Candidate("someone/real-repo", 100_000)]
    )
    check(
        "overstatement detected",
        res.count_comparison is CountComparison.CLAIM_OVERSTATES,
        detail=str(res.count_comparison),
    )
    check("overstatement gap positive", res.count_gap_pct > 0)


def test_same_entity_collapse_resolves_to_one():
    # Two aggregator pages reporting the literal same repo under
    # different numbers must collapse to ONE distinct entity, not be
    # treated as ambiguity between "two projects."
    candidates = [
        Candidate("owner/repo", 50_000, note="aggregator A"),
        Candidate("owner/repo (mirror listing)", 48_000, note="aggregator B", same_entity_as="owner/repo"),
    ]
    res = resolve_label_referent("Test role", 50_500, candidates)
    check(
        "duplicate collapse resolves uniquely",
        res.verdict is Verdict.UNIQUELY_IDENTIFIED,
        detail=str(res.verdict),
    )
    check("duplicate collapse picks higher count", res.matched_candidate.stars == 50_000)


def test_tolerance_boundary_is_configurable():
    # Exactly at the 15% boundary should still read as a match; just past
    # it should flip to a mismatch -- proves the threshold is real, not
    # cosmetic.
    at_boundary = resolve_label_referent(
        "Test role", 115_000, [Candidate("owner/repo", 100_000)], tolerance_pct=0.15
    )
    check(
        "exactly at tolerance boundary still matches",
        at_boundary.count_comparison is CountComparison.MATCH_WITHIN_TOLERANCE,
        detail=str(at_boundary.count_comparison),
    )
    past_boundary = resolve_label_referent(
        "Test role", 115_001, [Candidate("owner/repo", 100_000)], tolerance_pct=0.15
    )
    check(
        "just past tolerance boundary flips to mismatch",
        past_boundary.count_comparison is CountComparison.CLAIM_OVERSTATES,
        detail=str(past_boundary.count_comparison),
    )


def test_three_or_more_distinct_candidates_still_ambiguous():
    candidates = [Candidate(f"owner{i}/repo{i}", 1000 * i) for i in range(1, 6)]
    res = resolve_label_referent("Wide field", 3_000, candidates)
    check("5-candidate spread stays ambiguous", res.verdict is Verdict.AMBIGUOUS_MANY_CANDIDATES)
    check("5 distinct candidates kept", len(res.candidates) == 5)


def test_overlap_finder_reports_nothing_when_no_subset_relationship():
    res_a = resolve_label_referent("Role A", 1_000, [Candidate("a/a", 1_000)])
    res_b = resolve_label_referent("Role B", 2_000, [Candidate("b/b", 2_000)])
    overlaps = find_cross_label_overlaps({"Role A": res_a, "Role B": res_b})
    check("no false-positive overlap", overlaps == [])


if __name__ == "__main__":
    test_gstack_resolves_and_matches()
    test_impeccable_resolves_and_matches()
    test_marketingskills_resolves_and_matches()
    test_ui_ux_pro_max_resolves_but_understates()
    test_claude_seo_is_ambiguous()
    test_google_workspace_cli_is_ambiguous_despite_close_match()
    test_claude_skills_435_resolves_uniquely()
    test_pm_skills_is_ambiguous_and_overlaps_claude_skills_435()
    test_google_workspace_cli_overlaps_claude_skills_435_via_same_entity_as()
    test_within_label_same_entity_as_is_not_reported_as_a_cross_label_overlap()
    test_no_candidates_found()
    test_no_claim_given_still_resolves()
    test_overstatement_direction()
    test_same_entity_collapse_resolves_to_one()
    test_tolerance_boundary_is_configurable()
    test_three_or_more_distinct_candidates_still_ambiguous()
    test_overlap_finder_reports_nothing_when_no_subset_relationship()

    print(f"\n{PASSED} passed, {FAILED} failed")
    sys.exit(1 if FAILED else 0)
