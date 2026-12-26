import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from pitch_fact_check import (
    ArchitectureVerdict,
    CompletenessVerdict,
    ModuleMechanismClaim,
    RoadmapChangeKind,
    SurfaceClaim,
    check_architecture_claim,
    check_completeness_claims,
    check_cross_surface_counts,
    check_module_description_overlap,
    diff_roadmap_snapshots,
)
from fixtures import (
    AKAUNTING_AUTHORITATIVE_TEXT,
    AKAUNTING_PITCH_TEXT,
    AUTHORITATIVE_README_EXCERPT,
    AUTHORITATIVE_VERTICAL_STATUS,
    CLEAN_FINANCE_SURFACE_A_MECHANISMS,
    CLEAN_FINANCE_SURFACE_B_MECHANISMS,
    COPILOT_PRO_CLAIMED_FEATURES,
    COPILOT_PRO_TABLE_STATUS,
    DEEPSEEK_R1_CLAIMED_REWARD_FUNCTIONS,
    DEEPSEEK_R1_PAPER_REWARD_STATUS,
    JEV_NEWSLETTER_MARKETING_MECHANISMS,
    PITCH_14_VERTICALS,
    PITCH_TEXT,
    RESTRUCTURE_COMPANY_WIDE_AGENT_COUNT_CLAIMS,
    RESTRUCTURE_GATE_CLAIMED_DEPARTMENTS,
    RESTRUCTURE_GATE_MARKETING_MECHANISMS,
    RESTRUCTURE_M1_LINEUP_LATER_SNAPSHOT_SYNTHETIC,
    RESTRUCTURE_M1_LINEUP_STATUS,
    RESTRUCTURE_REESE_MARKETING_AGENT_COUNT_CLAIMS,
)


class TestArchitectureClaimRealCase(unittest.TestCase):
    """Reproduces the round's central finding: the pitch's 'self-hosted
    LLaMA model' claim is directly contradicted by the real SARA
    README's documented Groq->Cerebras->SambaNova->Mistral chain."""

    def test_real_pitch_contradicts_real_readme(self):
        r = check_architecture_claim(
            pitch_text=PITCH_TEXT,
            claimed_terms=["self-hosted", "llama"],
            authoritative_text=AUTHORITATIVE_README_EXCERPT,
            contradicting_terms=["Groq", "Cerebras", "SambaNova", "Mistral"],
        )
        self.assertEqual(r.verdict, ArchitectureVerdict.CONTRADICTED)
        self.assertIn("self-hosted", r.matched_claim_terms)
        self.assertIn("llama", r.matched_claim_terms)
        self.assertIn("Groq", r.matched_contradicting_terms)

    def test_ollama_mention_in_readme_is_for_embeddings_not_the_contradiction(self):
        # The README DOES mention Ollama -- but only for local embeddings,
        # never as the primary chat/reasoning engine. The contradicting
        # terms are the real provider chain, not "ollama" itself, so this
        # confirms the check isn't accidentally keying off the wrong term.
        self.assertIn("OLLAMA_BASE_URL", AUTHORITATIVE_README_EXCERPT)
        self.assertIn("local embeddings", AUTHORITATIVE_README_EXCERPT)


class TestArchitectureClaimDiscrimination(unittest.TestCase):
    """Proves the check discriminates: a claim never made isn't flagged,
    and a claim that IS corroborated by the authoritative source reads
    as consistent, not as a false alarm."""

    def test_no_claim_made_is_not_mentioned(self):
        r = check_architecture_claim(
            pitch_text="We built a great dashboard for small businesses.",
            claimed_terms=["self-hosted", "llama"],
            authoritative_text=AUTHORITATIVE_README_EXCERPT,
            contradicting_terms=["Groq", "Cerebras"],
        )
        self.assertEqual(r.verdict, ArchitectureVerdict.NOT_MENTIONED)

    def test_claim_corroborated_by_confirming_terms(self):
        r = check_architecture_claim(
            pitch_text="Our AI runs on Groq's free tier for fast inference.",
            claimed_terms=["groq"],
            authoritative_text=AUTHORITATIVE_README_EXCERPT,
            contradicting_terms=["ollama primary engine"],  # won't hit
            confirming_terms=["Groq"],
        )
        self.assertEqual(r.verdict, ArchitectureVerdict.CONSISTENT)

    def test_claim_with_no_evidence_either_way_is_not_assessable(self):
        r = check_architecture_claim(
            pitch_text="Our AI is extremely fast and private.",
            claimed_terms=["extremely fast"],
            authoritative_text="This system has 40 unit tests.",
            contradicting_terms=["slow", "sluggish"],
            confirming_terms=["benchmarked at"],
        )
        self.assertEqual(r.verdict, ArchitectureVerdict.NOT_ASSESSABLE)


class TestCompletenessClaimsRealCase(unittest.TestCase):
    """Reproduces the round's second finding: 3 of the pitch's 14 claimed
    'pre-configured, out of the box' modules (ShopOS, WellnessOS,
    ServiceOS) are marked 'Definition only' in the real repo's own
    vertical table -- not actually complete."""

    def test_real_14_verticals_against_real_table(self):
        results = check_completeness_claims(
            PITCH_14_VERTICALS, AUTHORITATIVE_VERTICAL_STATUS
        )
        by_item = {r.item: r for r in results}

        overstated = {"ShopOS", "WellnessOS", "ServiceOS"}
        for item in overstated:
            self.assertEqual(
                by_item[item].verdict, CompletenessVerdict.OVERSTATED,
                f"{item} should be flagged overstated",
            )
            self.assertEqual(by_item[item].authoritative_status, "Definition only")

        matched = set(PITCH_14_VERTICALS) - overstated
        for item in matched:
            self.assertEqual(
                by_item[item].verdict, CompletenessVerdict.MATCHES_CLAIM,
                f"{item} should match the claim",
            )

    def test_exactly_three_of_fourteen_are_overstated(self):
        results = check_completeness_claims(
            PITCH_14_VERTICALS, AUTHORITATIVE_VERTICAL_STATUS
        )
        overstated = [r for r in results if r.verdict == CompletenessVerdict.OVERSTATED]
        self.assertEqual(len(overstated), 3)


class TestCompletenessClaimsDiscrimination(unittest.TestCase):
    def test_item_not_in_authoritative_source_at_all(self):
        results = check_completeness_claims(
            ["GhostOS"], {"DineOS": "Yes"}
        )
        self.assertEqual(
            results[0].verdict, CompletenessVerdict.NOT_IN_AUTHORITATIVE_SOURCE
        )

    def test_all_claimed_complete_matches_clean(self):
        results = check_completeness_claims(
            ["A", "B"], {"A": "Yes", "B": "Yes"}
        )
        self.assertTrue(all(r.verdict == CompletenessVerdict.MATCHES_CLAIM for r in results))

    def test_custom_complete_tier_values(self):
        results = check_completeness_claims(
            ["A"], {"A": "Shipped"}, complete_tier_values=("Shipped", "Yes")
        )
        self.assertEqual(results[0].verdict, CompletenessVerdict.MATCHES_CLAIM)


class TestCompletenessClaimsDeepSeekR1RewardFunctions(unittest.TestCase):
    """A second real-world application of check_completeness_claims(),
    on a different axis entirely: not a pitch's claimed modules, but a
    reproduction's claimed reward-function set checked against the real
    primary DeepSeek-AI paper's own documented reward mechanisms.
    Confirms 3 of 5 claimed reward functions (reasoning_steps,
    cosine_scaled, repetition_penalty) are not documented anywhere in
    the real paper, while the other 2 (accuracy, format) are."""

    def test_three_of_five_claimed_rewards_are_not_in_the_real_paper(self):
        results = check_completeness_claims(
            DEEPSEEK_R1_CLAIMED_REWARD_FUNCTIONS,
            DEEPSEEK_R1_PAPER_REWARD_STATUS,
        )
        by_item = {r.item: r for r in results}

        undocumented = {"reasoning_steps", "cosine_scaled", "repetition_penalty"}
        for item in undocumented:
            self.assertEqual(
                by_item[item].verdict,
                CompletenessVerdict.NOT_IN_AUTHORITATIVE_SOURCE,
                f"{item} should be flagged as not in the real paper",
            )

        documented = {"accuracy", "format"}
        for item in documented:
            self.assertEqual(
                by_item[item].verdict, CompletenessVerdict.MATCHES_CLAIM,
                f"{item} should match the real paper",
            )

    def test_the_real_papers_third_reward_type_is_not_claimed_by_the_reproduction(self):
        # A finding in the other direction: the real paper's own third
        # reward mechanism, language_consistency (R1's RL stage only),
        # is never one of the reproduction's five claimed functions at
        # all -- the reproduction doesn't just add extra rewards beyond
        # the paper, it also omits a real one the paper does document.
        self.assertNotIn(
            "language_consistency", DEEPSEEK_R1_CLAIMED_REWARD_FUNCTIONS
        )
        self.assertEqual(
            DEEPSEEK_R1_PAPER_REWARD_STATUS["language_consistency"], "Yes"
        )


class TestCompletenessClaimsGitHubCopilotPlans(unittest.TestCase):
    """A third real-world application of check_completeness_claims(),
    on yet another different axis: not a pitch vs. a separate repo, and
    not a reproduction vs. a primary paper, but a SAME-PAGE internal
    contradiction. GitHub's own github.com/features/copilot/plans page
    claims, in its Pro-tier summary bullet, that Pro includes "Access
    to 3rd party agents (Claude Code and Codex)" -- but the SAME page's
    own detailed feature-comparison table marks the identical
    capability "Not included" for Pro (only Pro+ and Max show
    "Included"), confirmed by a direct, targeted fetch of the live page
    specifically to rule out a secondary-source summarization
    artifact. check_completeness_claims() generalizes to this case with
    no modification: the "pitch" and the "authoritative source" are
    just two different sections of one page instead of two different
    documents."""

    def test_pro_tier_claim_is_overstated_against_the_pages_own_table(self):
        results = check_completeness_claims(
            COPILOT_PRO_CLAIMED_FEATURES,
            COPILOT_PRO_TABLE_STATUS,
            complete_tier_values=("Included",),
        )
        self.assertEqual(len(results), 1)
        result = results[0]
        self.assertEqual(result.verdict, CompletenessVerdict.OVERSTATED)
        self.assertEqual(result.authoritative_status, "Not included")

    def test_pro_plus_and_max_would_correctly_match_the_same_claim(self):
        # The discrimination half: the identical claimed feature, checked
        # against Pro+/Max's own real table value ("Included"), must NOT
        # be flagged -- proving this is a real Pro-specific finding, not
        # an artifact of how the check itself is wired.
        results = check_completeness_claims(
            COPILOT_PRO_CLAIMED_FEATURES,
            {"3rd party agents (Claude Code and Codex)": "Included"},
            complete_tier_values=("Included",),
        )
        self.assertEqual(results[0].verdict, CompletenessVerdict.MATCHES_CLAIM)


class TestArchitectureClaimAkaunting(unittest.TestCase):
    """A fourth, different domain entirely for check_architecture_claim()
    -- not an AI-system pitch, a self-hosted accounting application's
    own README/manifest.json, read against the real PHP source rather
    than trusted on the "free" framing alone (/notes/akaunting-analysis.md).
    The README/manifest describe Akaunting as simply "free invoicing
    and accounting software... released under the BSL license" with no
    mention of a network dependency -- but the real enforcement
    mechanism for the license's own production-use cap is a mandatory,
    hourly-cached call to api.akaunting.com that FAILS CLOSED (blocks
    the create action) when it can't complete, confirmed by reading
    app/Traits/Plans.php and app/Traits/SiteApi.php directly.
    check_architecture_claim() generalizes to this case with zero code
    changes -- the same function built from an unrelated AI-system
    pitch applies unmodified to a PHP accounting app's licensing
    claim."""

    def test_free_framing_is_contradicted_by_the_real_phone_home_requirement(self):
        r = check_architecture_claim(
            pitch_text=AKAUNTING_PITCH_TEXT,
            claimed_terms=["free"],
            authoritative_text=AKAUNTING_AUTHORITATIVE_TEXT,
            contradicting_terms=["api.akaunting.com", "NotAllowed", "action_status = false"],
        )
        self.assertEqual(r.verdict, ArchitectureVerdict.CONTRADICTED)
        self.assertIn("free", r.matched_claim_terms)
        self.assertIn("api.akaunting.com", r.matched_contradicting_terms)

    def test_the_contradicting_terms_are_not_present_in_the_pitch_itself(self):
        # Confirms the README/manifest text really doesn't disclose any
        # of this on its own -- the contradiction comes only from
        # reading the separate, authoritative source, never from the
        # pitch quietly admitting it somewhere this check missed.
        for term in ("api.akaunting.com", "NotAllowed", "plans/limits"):
            self.assertNotIn(term, AKAUNTING_PITCH_TEXT)


class TestCrossSurfaceCountsRealCase(unittest.TestCase):
    """Reproduces the real four-way vertical/module count discrepancy
    found across Alessandro Binda's own self-published surfaces: the
    GitHub README (20), this Medium article (14), a Product Hunt
    listing ('roughly 20'), and a Malt freelance profile (11) -- found
    via web search this round, reported here as what each surface
    states, not independently re-fetched in full."""

    def test_real_four_surface_disagreement(self):
        claims = [
            SurfaceClaim("GitHub README (sara repo)", 20,
                         "'Industry Verticals (20)' table header, confirmed by direct clone"),
            SurfaceClaim("Medium article (this round's pitch)", 14,
                         "'we built 14 vertical modules', fully enumerated"),
            SurfaceClaim("Product Hunt listing", 20,
                         "web-search summary: 'roughly 20 tools'"),
            SurfaceClaim("Malt freelance profile", 11,
                         "web-search summary: '11 vertical AI deployments'"),
        ]
        report = check_cross_surface_counts(claims)
        self.assertFalse(report.all_agree)
        self.assertEqual(report.min_count, 11)
        self.assertEqual(report.max_count, 20)
        self.assertEqual(report.spread, 9)
        self.assertFalse(report.any_cross_referenced)
        self.assertIn("unreconciled", report.explanation)


class TestCrossSurfaceCountsDiscrimination(unittest.TestCase):
    def test_all_agree_is_clean(self):
        claims = [
            SurfaceClaim("A", 5, "ev1"),
            SurfaceClaim("B", 5, "ev2"),
        ]
        report = check_cross_surface_counts(claims)
        self.assertTrue(report.all_agree)
        self.assertEqual(report.spread, 0)

    def test_disagreement_with_cross_reference_is_not_called_unreconciled(self):
        claims = [
            SurfaceClaim("A", 20, "primary count"),
            SurfaceClaim("B", 14, "subset of A's 20, see A",
                         cross_references=("A",)),
        ]
        report = check_cross_surface_counts(claims)
        self.assertFalse(report.all_agree)
        self.assertTrue(report.any_cross_referenced)
        # The stronger "a real, unreconciled disagreement" framing is
        # reserved for the no-cross-reference case; here the softer
        # "may explain" framing applies instead. Checking for the literal
        # word "unreconciled" alone would false-positive on this
        # sentence's own negated clause ("rather than leave it
        # unreconciled") -- the same false-positive class this project
        # has hit before (Recovery Desk's "diagnose"/"treat").
        self.assertIn("may explain", report.explanation)
        self.assertNotIn("a real, unreconciled disagreement", report.explanation)

    def test_single_claim_trivially_agrees(self):
        report = check_cross_surface_counts([SurfaceClaim("A", 7, "ev")])
        self.assertTrue(report.all_agree)

    def test_empty_claims_rejected(self):
        with self.assertRaises(ValueError):
            check_cross_surface_counts([])


class TestModuleDescriptionOverlapRealCase(unittest.TestCase):
    """Reproduces this round's real finding: /builds/restructure-ai-gate/'s
    own Module 1 (Marketing) and the separately-published Jev newsletter
    walkthrough of "the marketing module" describe ZERO mechanisms in
    common, despite both nominally covering the same named module from
    (apparently) the same source."""

    def test_real_marketing_module_descriptions_share_nothing(self):
        claims = [
            ModuleMechanismClaim(
                surface="restructure-ai-gate source article, Module 1",
                module_name="Marketing",
                mechanisms=RESTRUCTURE_GATE_MARKETING_MECHANISMS,
            ),
            ModuleMechanismClaim(
                surface="Jev newsletter, 'Jev AI Inside a Marketing System'",
                module_name="Marketing",
                mechanisms=JEV_NEWSLETTER_MARKETING_MECHANISMS,
            ),
        ]
        report = check_module_description_overlap(claims)
        self.assertFalse(report.any_overlap)
        self.assertEqual(report.shared_mechanisms, ())
        self.assertIn("ZERO mechanisms in common", report.explanation)
        # The one mechanism both pieces would most need to agree on --
        # scoring the business's OWN ad performance for spend decisions
        # -- appears only on the earlier article's side.
        self.assertIn(
            "jev scores own-ad lead quality yes/no",
            report.surface_only["restructure-ai-gate source article, Module 1"],
        )
        self.assertNotIn(
            "jev scores own-ad lead quality yes/no",
            report.surface_only[
                "Jev newsletter, 'Jev AI Inside a Marketing System'"
            ],
        )


class TestModuleDescriptionOverlapDiscrimination(unittest.TestCase):
    """Proves the check doesn't always report zero overlap by
    construction -- a genuinely overlapping pair reports the real
    shared mechanism."""

    def test_overlapping_pair_reports_shared_mechanism(self):
        claims = [
            ModuleMechanismClaim(
                surface="A",
                module_name="Finance",
                mechanisms=CLEAN_FINANCE_SURFACE_A_MECHANISMS,
            ),
            ModuleMechanismClaim(
                surface="B",
                module_name="Finance",
                mechanisms=CLEAN_FINANCE_SURFACE_B_MECHANISMS,
            ),
        ]
        report = check_module_description_overlap(claims)
        self.assertTrue(report.any_overlap)
        self.assertEqual(report.shared_mechanisms, ("jev flags anomalous spend",))
        self.assertIn("share", report.explanation)
        self.assertNotIn("ZERO mechanisms", report.explanation)
        # Each surface still has its own unique mechanism reported too.
        self.assertEqual(
            report.surface_only["A"], ("claude writes the daily one-page summary",)
        )
        self.assertEqual(
            report.surface_only["B"], ("dunning reminders fire automatically",)
        )

    def test_full_overlap_leaves_no_surface_only_mechanisms(self):
        claims = [
            ModuleMechanismClaim(surface="A", module_name="X", mechanisms=("m1", "m2")),
            ModuleMechanismClaim(surface="B", module_name="X", mechanisms=("m1", "m2")),
        ]
        report = check_module_description_overlap(claims)
        self.assertEqual(report.shared_mechanisms, ("m1", "m2"))
        self.assertEqual(report.surface_only["A"], ())
        self.assertEqual(report.surface_only["B"], ())

    def test_three_way_comparison(self):
        claims = [
            ModuleMechanismClaim(surface="A", module_name="X", mechanisms=("m1", "m2")),
            ModuleMechanismClaim(surface="B", module_name="X", mechanisms=("m2", "m3")),
            ModuleMechanismClaim(surface="C", module_name="X", mechanisms=("m2",)),
        ]
        report = check_module_description_overlap(claims)
        # Only m2 is common to all three.
        self.assertEqual(report.shared_mechanisms, ("m2",))
        self.assertTrue(report.any_overlap)

    def test_fewer_than_two_claims_rejected(self):
        with self.assertRaises(ValueError):
            check_module_description_overlap(
                [ModuleMechanismClaim(surface="A", module_name="X", mechanisms=("m1",))]
            )

    def test_mismatched_module_names_rejected(self):
        with self.assertRaises(ValueError):
            check_module_description_overlap(
                [
                    ModuleMechanismClaim(surface="A", module_name="X", mechanisms=("m1",)),
                    ModuleMechanismClaim(surface="B", module_name="Y", mechanisms=("m1",)),
                ]
            )


class TestCompletenessClaimsRestructureRoadmapRealCase(unittest.TestCase):
    """Reproduces this round's finding: of the six department boxes the
    earlier restructure-ai-gate round read directly off a secondary
    article's own diagram (Marketing, Sales, Customer Success,
    Operations, Finance, Risk & Legal), only Marketing is documented
    as actually shipped on the same apparent operator's own real,
    current product roadmap page (re-structure.ai/capabilities/m1) --
    Sales and Operations are only "Next"/"Planned", and Customer
    Success, Finance, and Risk & Legal don't appear on that roadmap at
    all, not even as a fourth "Planned" row."""

    def test_marketing_matches_the_real_shipped_status(self):
        results = check_completeness_claims(
            RESTRUCTURE_GATE_CLAIMED_DEPARTMENTS,
            RESTRUCTURE_M1_LINEUP_STATUS,
            complete_tier_values=("Available now",),
        )
        by_item = {r.item: r for r in results}
        self.assertEqual(
            by_item["Marketing"].verdict, CompletenessVerdict.MATCHES_CLAIM
        )
        self.assertEqual(by_item["Marketing"].authoritative_status, "Available now")

    def test_sales_and_operations_are_overstated_not_shipped(self):
        results = check_completeness_claims(
            RESTRUCTURE_GATE_CLAIMED_DEPARTMENTS,
            RESTRUCTURE_M1_LINEUP_STATUS,
            complete_tier_values=("Available now",),
        )
        by_item = {r.item: r for r in results}
        self.assertEqual(by_item["Sales"].verdict, CompletenessVerdict.OVERSTATED)
        self.assertEqual(by_item["Sales"].authoritative_status, "Next")
        self.assertEqual(
            by_item["Operations"].verdict, CompletenessVerdict.OVERSTATED
        )
        self.assertEqual(by_item["Operations"].authoritative_status, "Planned")

    def test_three_departments_absent_from_the_real_roadmap_entirely(self):
        results = check_completeness_claims(
            RESTRUCTURE_GATE_CLAIMED_DEPARTMENTS,
            RESTRUCTURE_M1_LINEUP_STATUS,
            complete_tier_values=("Available now",),
        )
        by_item = {r.item: r for r in results}
        for missing in ("Customer Success", "Finance", "Risk & Legal"):
            self.assertEqual(
                by_item[missing].verdict,
                CompletenessVerdict.NOT_IN_AUTHORITATIVE_SOURCE,
                f"{missing} should be reported as absent, not overstated",
            )
            self.assertIsNone(by_item[missing].authoritative_status)

    def test_overall_tally_is_one_matches_two_overstated_three_absent(self):
        results = check_completeness_claims(
            RESTRUCTURE_GATE_CLAIMED_DEPARTMENTS,
            RESTRUCTURE_M1_LINEUP_STATUS,
            complete_tier_values=("Available now",),
        )
        verdicts = [r.verdict for r in results]
        self.assertEqual(verdicts.count(CompletenessVerdict.MATCHES_CLAIM), 1)
        self.assertEqual(verdicts.count(CompletenessVerdict.OVERSTATED), 2)
        self.assertEqual(
            verdicts.count(CompletenessVerdict.NOT_IN_AUTHORITATIVE_SOURCE), 3
        )


class TestCrossSurfaceCountsRestructureAddendum2(unittest.TestCase):
    """Addendum 2: two genuinely clean same-claim count disagreements
    found via web search while chasing the "Reese" vs. "ReStructure
    AI" naming question -- both from a web-search-generated summary,
    not an independently fetched copy of the newsletter pages (WebFetch
    also failed with a DNS error against this domain this round)."""

    def test_reese_marketing_agent_count_disagrees_36_vs_4(self):
        claims = [
            SurfaceClaim(surface, count, evidence)
            for surface, count, evidence in RESTRUCTURE_REESE_MARKETING_AGENT_COUNT_CLAIMS
        ]
        report = check_cross_surface_counts(claims)
        self.assertFalse(report.all_agree)
        self.assertEqual(report.min_count, 4)
        self.assertEqual(report.max_count, 36)
        self.assertEqual(report.spread, 32)
        self.assertFalse(report.any_cross_referenced)
        self.assertIn("unreconciled", report.explanation)

    def test_company_wide_total_disagrees_41_vs_137(self):
        claims = [
            SurfaceClaim(surface, count, evidence)
            for surface, count, evidence in RESTRUCTURE_COMPANY_WIDE_AGENT_COUNT_CLAIMS
        ]
        report = check_cross_surface_counts(claims)
        self.assertFalse(report.all_agree)
        self.assertEqual(report.min_count, 41)
        self.assertEqual(report.max_count, 137)
        self.assertEqual(report.spread, 96)
        self.assertFalse(report.any_cross_referenced)
        self.assertIn("unreconciled", report.explanation)


class TestCrossSurfaceCountsDevopsLearningHub(unittest.TestCase):
    """A real cross-surface spread found in "The Complete DevOps
    Learning Hub" round (/notes/devops-learning-hub-analysis.md):
    this Medium article itself headlines "200+ Practical Guides" (Aug
    15, 2026, dated) while the real devopslesson.com homepage is
    reported (via a web-search summary, not an independently fetched
    primary page -- the domain itself is blocked from this sandbox,
    403 connect_rejected, confirmed both by direct curl and a
    dedicated WebFetch agent dispatch that failed with
    getaddrinfo ENOTFOUND) to state "250+ in-depth guides," undated.
    Deliberately excludes a third figure the same search surfaced (the
    site's own /tutorials index page showing "8 tutorials - 6 in
    progress") -- that reads as a different content type (a
    structured course/tutorial-series count, not the flat guide-count
    this article and the homepage both describe), and forcing a
    metric mismatch into this check would misuse it; the caller's own
    judgment that two claims describe the same thing is what this
    module relies on."""

    def test_this_articles_200_plus_vs_the_sites_own_250_plus(self):
        claims = [
            SurfaceClaim(
                "this Medium article (Aug 15, 2026, dated)", 200,
                "headline: '200+ Practical Guides'",
            ),
            SurfaceClaim(
                "devopslesson.com homepage (undated)", 250,
                "web-search summary: site lists 'free tutorials 250+ "
                "in-depth guides'",
            ),
        ]
        report = check_cross_surface_counts(claims)
        self.assertFalse(report.all_agree)
        self.assertEqual(report.min_count, 200)
        self.assertEqual(report.max_count, 250)
        self.assertEqual(report.spread, 50)
        self.assertFalse(report.any_cross_referenced)
        self.assertIn("unreconciled", report.explanation)


class TestDiffRoadmapSnapshots(unittest.TestCase):
    """Proves diff_roadmap_snapshots distinguishes all three change
    kinds, using this round's real m1 snapshot as "older" against a
    synthetic "newer" snapshot (no second real paste exists yet)."""

    def test_identical_snapshots_report_no_change(self):
        report = diff_roadmap_snapshots(
            RESTRUCTURE_M1_LINEUP_STATUS, dict(RESTRUCTURE_M1_LINEUP_STATUS)
        )
        self.assertFalse(report.any_changed)
        self.assertEqual(report.changes, ())
        self.assertEqual(
            set(report.unchanged), set(RESTRUCTURE_M1_LINEUP_STATUS)
        )

    def test_status_change_appearance_and_disappearance_all_detected(self):
        report = diff_roadmap_snapshots(
            RESTRUCTURE_M1_LINEUP_STATUS,
            RESTRUCTURE_M1_LINEUP_LATER_SNAPSHOT_SYNTHETIC,
        )
        by_name = {c.name: c for c in report.changes}

        self.assertEqual(
            by_name["Sales"].kind, RoadmapChangeKind.STATUS_CHANGED
        )
        self.assertEqual(by_name["Sales"].old_status, "Next")
        self.assertEqual(by_name["Sales"].new_status, "Available now")

        self.assertEqual(
            by_name["Operations"].kind, RoadmapChangeKind.DISAPPEARED
        )
        self.assertEqual(by_name["Operations"].old_status, "Planned")
        self.assertIsNone(by_name["Operations"].new_status)

        self.assertEqual(by_name["Finance"].kind, RoadmapChangeKind.APPEARED)
        self.assertIsNone(by_name["Finance"].old_status)
        self.assertEqual(by_name["Finance"].new_status, "Planned")

        self.assertEqual(report.unchanged, ("Marketing",))
        self.assertTrue(report.any_changed)

    def test_both_empty_snapshots_report_no_change(self):
        report = diff_roadmap_snapshots({}, {})
        self.assertFalse(report.any_changed)
        self.assertEqual(report.changes, ())
        self.assertEqual(report.unchanged, ())


if __name__ == "__main__":
    unittest.main()
