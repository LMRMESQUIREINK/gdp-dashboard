import subprocess
import sys
import unittest
from pathlib import Path

from partial_capture_check import (
    CaptureEvidence,
    MetricClaim,
    Verdict,
    check_count_claim,
    check_item_list_claim,
    check_metric_value_consistency,
)

HERE = Path(__file__).parent
SCRIPT = HERE / "partial_capture_check.py"


class TestCaptureEvidence(unittest.TestCase):
    def test_partial_true_requires_a_reason(self):
        with self.assertRaises(ValueError):
            CaptureEvidence(is_partial=True, reason=None)

    def test_partial_true_requires_a_non_blank_reason(self):
        with self.assertRaises(ValueError):
            CaptureEvidence(is_partial=True, reason="   ")

    def test_partial_false_needs_no_reason(self):
        CaptureEvidence(is_partial=False)  # must not raise

    def test_partial_none_needs_no_reason(self):
        CaptureEvidence(is_partial=None)  # must not raise


class TestCheckCountClaimValidation(unittest.TestCase):
    def test_negative_claimed_count_rejected(self):
        with self.assertRaises(ValueError):
            check_count_claim(-1, 0, CaptureEvidence(is_partial=None))

    def test_negative_confirmed_count_rejected(self):
        with self.assertRaises(ValueError):
            check_count_claim(5, -1, CaptureEvidence(is_partial=None))


class TestCoreDirectionLogic(unittest.TestCase):
    """The central property this module generalizes: the identical
    (claimed, confirmed) pair reaches a DIFFERENT verdict purely from
    what `capture` says -- proving the tool discriminates rather than
    deriving a verdict from the counts alone."""

    def test_same_counts_partial_true_is_unconfirmed(self):
        r = check_count_claim(9, 6, CaptureEvidence(is_partial=True, reason="cutoff"))
        self.assertEqual(r.verdict, Verdict.CONSISTENT_BUT_UNCONFIRMED)

    def test_same_counts_partial_false_is_contradicted(self):
        r = check_count_claim(9, 6, CaptureEvidence(is_partial=False))
        self.assertEqual(r.verdict, Verdict.CONTRADICTED)

    def test_same_counts_partial_unknown_is_not_assessable(self):
        r = check_count_claim(9, 6, CaptureEvidence(is_partial=None))
        self.assertEqual(r.verdict, Verdict.NOT_ASSESSABLE)

    def test_gap_is_computed_consistently_across_all_three(self):
        for is_partial, reason in [(True, "cutoff"), (False, None), (None, None)]:
            r = check_count_claim(9, 6, CaptureEvidence(is_partial=is_partial, reason=reason))
            self.assertEqual(r.gap, 3)


class TestExactMatchAndOvershoot(unittest.TestCase):
    def test_exact_match_confirms_regardless_of_partial_capture(self):
        # Partial capture doesn't block a CONFIRMED verdict once the claim
        # is already fully satisfied by what was found -- there's nothing
        # left for the "might be more" uncertainty to threaten.
        r = check_count_claim(6, 6, CaptureEvidence(is_partial=True, reason="cutoff"))
        self.assertEqual(r.verdict, Verdict.CONFIRMED)
        self.assertEqual(r.gap, 0)

    def test_exceeding_the_claim_is_overshoot_not_a_bug(self):
        r = check_count_claim(5, 7, CaptureEvidence(is_partial=None))
        self.assertEqual(r.verdict, Verdict.OVERSHOOT)
        self.assertEqual(r.gap, -2)
        self.assertIn("understatement", r.explanation)

    def test_overshoot_even_under_affirmed_complete_capture(self):
        r = check_count_claim(5, 7, CaptureEvidence(is_partial=False))
        self.assertEqual(r.verdict, Verdict.OVERSHOOT)


class TestRealReStructureAICase(unittest.TestCase):
    """Reproduces the exact real finding (deepest-est-01) this module
    was built to generalize: six named department boxes read directly
    off the diagram, against the article's claimed nine, with the
    screenshot's own visible scroll cutoff as the partial-capture reason."""

    DEPARTMENTS = [
        "Marketing", "Sales", "Customer Success",
        "Operations", "Finance", "Risk & Legal",
    ]

    def test_real_case_is_unconfirmed_not_a_false_claim(self):
        capture = CaptureEvidence(
            is_partial=True,
            reason="visible scrollbar/fade at the screenshot's own bottom edge",
        )
        r = check_item_list_claim(9, self.DEPARTMENTS, capture)
        self.assertEqual(r.verdict, Verdict.CONSISTENT_BUT_UNCONFIRMED)
        self.assertEqual(r.gap, 3)
        self.assertIn("Marketing", r.explanation)
        self.assertIn("Risk & Legal", r.explanation)

    def test_same_real_numbers_under_a_hypothetical_full_capture_would_contradict(self):
        # Control case: if the screenshot had NOT shown a cutoff (i.e. the
        # full diagram really had been captured), six-of-nine would be a
        # genuine, real gap -- not a coverage limitation.
        r = check_item_list_claim(9, self.DEPARTMENTS, CaptureEvidence(is_partial=False))
        self.assertEqual(r.verdict, Verdict.CONTRADICTED)


class TestRealOssAgentStackArticleTitleCount(unittest.TestCase):
    """A second real-world use of this module, from a different source:
    "The Open-Source Stack for AI Agents: 25+ Projects Worth Exploring
    in 2027" (rumeshprasanga66, Medium) titles itself "25+ Projects,"
    but its own body names exactly 24 distinct projects/tools across its
    nine categories (23 with a github.com link, plus Hugging Face
    Speech-to-Speech, a task page rather than a repo) -- confirmed by
    reading the complete pasted article text, not a partial excerpt, so
    `is_partial=False` here is itself a real fact about the evidence,
    not a default."""

    def test_the_title_s_25_plus_claim_is_contradicted_by_the_full_body(self):
        r = check_count_claim(
            claimed_count=25,
            confirmed_count=24,
            capture=CaptureEvidence(is_partial=False),
        )
        self.assertEqual(r.verdict, Verdict.CONTRADICTED)
        self.assertEqual(r.gap, 1)


class TestRealDevopsLearningHubGuideCount(unittest.TestCase):
    """A fourth real-world use: "The Complete DevOps Learning Hub --
    200+ Practical Guides for Cloud, Infrastructure, Automation &
    Databases" (devopslesson.com, Medium, Aug 15 2026) headlines "200+
    Practical Guides," but a direct count of every unique
    devopslesson.com/tutorials/... link in the complete pasted article
    text -- the actual guide pages the hub itself distinguishes from
    its separate, smaller "Cheat Sheets" section -- finds 128 unique
    pages (133 if the 5 cheat sheets are folded in too). Both are well
    short of 200. The full article was pasted and saved, not excerpted,
    so `is_partial=False` is a fact about the evidence, not a default,
    same as the OSS Agent Stack case above."""

    def test_the_200_plus_headline_is_contradicted_by_the_full_body(self):
        r = check_count_claim(
            claimed_count=200,
            confirmed_count=128,
            capture=CaptureEvidence(is_partial=False),
        )
        self.assertEqual(r.verdict, Verdict.CONTRADICTED)
        self.assertEqual(r.gap, 72)

    def test_still_contradicted_even_counting_the_cheat_sheets_too(self):
        """The more generous reading (every devopslesson.com page, not
        just /tutorials/... guides) still falls short of the headline."""
        r = check_count_claim(
            claimed_count=200,
            confirmed_count=133,
            capture=CaptureEvidence(is_partial=False),
        )
        self.assertEqual(r.verdict, Verdict.CONTRADICTED)


class TestCLI(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=HERE, capture_output=True, text=True,
        )

    def test_cli_partial_true_reports_unconfirmed(self):
        p = self._run("9", "6", "--partial", "true", "--reason", "cutoff")
        self.assertEqual(p.returncode, 0)
        self.assertIn("CONSISTENT_BUT_UNCONFIRMED", p.stdout)

    def test_cli_partial_false_reports_contradicted(self):
        p = self._run("9", "6", "--partial", "false")
        self.assertEqual(p.returncode, 0)
        self.assertIn("CONTRADICTED", p.stdout)

    def test_cli_default_unknown_reports_not_assessable(self):
        p = self._run("9", "6")
        self.assertEqual(p.returncode, 0)
        self.assertIn("NOT_ASSESSABLE", p.stdout)

    def test_cli_partial_true_without_reason_errors_cleanly(self):
        p = self._run("9", "6", "--partial", "true")
        self.assertEqual(p.returncode, 1)
        self.assertIn("Error:", p.stdout)
        self.assertNotIn("Traceback", p.stdout)

    def test_cli_negative_count_errors_cleanly(self):
        p = self._run("-1", "6")
        self.assertEqual(p.returncode, 1)
        self.assertIn("Error:", p.stdout)
        self.assertNotIn("Traceback", p.stdout)

    def test_cli_exact_match(self):
        p = self._run("6", "6")
        self.assertEqual(p.returncode, 0)
        self.assertIn("CONFIRMED", p.stdout)
        self.assertNotIn("CONSISTENT_BUT_UNCONFIRMED", p.stdout)

    def test_cli_overshoot(self):
        p = self._run("5", "7")
        self.assertEqual(p.returncode, 0)
        self.assertIn("OVERSHOOT", p.stdout)


class TestRealCodexArticleSkillCountMismatch(unittest.TestCase):
    """A second, independent real-world regression for check_item_list_claim:
    the same article's body text says 'Here are the ten skills you can also
    install', the title says '9 Must-Have Skills', and exactly 9 items are
    numbered -- one of which (#9, Codex Security) the article itself states
    explicitly is 'not a skill. This is a feature baked into Codex Cloud!',
    so at most 8 of the 9 numbered items are even candidates for being a
    real skill. The whole document was read in full, so the capture is
    affirmed complete (is_partial=False)."""

    def test_the_claimed_ten_against_the_real_nine_numbered_items(self):
        numbered_items = [
            "WarpGrep", "Valyu", "create-plan", "gh-fix-ci",
            "gh-address-comments", "frontend-skill", "stop-slop",
            "Superpowers", "Codex Security",
        ]
        result = check_item_list_claim(
            claimed_count=10,
            confirmed_items=numbered_items,
            capture=CaptureEvidence(is_partial=False),
        )
        self.assertEqual(result.verdict, Verdict.CONTRADICTED)
        self.assertEqual(result.gap, 1)

    def test_excluding_the_articles_own_disqualified_ninth_item_widens_the_gap(self):
        actual_skills = [
            "WarpGrep", "Valyu", "create-plan", "gh-fix-ci",
            "gh-address-comments", "frontend-skill", "stop-slop",
            "Superpowers",
        ]  # Codex Security excluded -- the article's own text says it isn't one
        result = check_item_list_claim(
            claimed_count=10,
            confirmed_items=actual_skills,
            capture=CaptureEvidence(is_partial=False),
        )
        self.assertEqual(result.verdict, Verdict.CONTRADICTED)
        self.assertEqual(result.gap, 2)


class TestRealCodexArticleWeeklyActiveUsersContradiction(unittest.TestCase):
    """The real finding from '9 Must-Have Skills for Codex in 2026'
    (unicodeveloper, Medium): the body text states '~4 million weekly
    active users... confirmed by Sam Altman on April 8, 2026', and the
    article's own FAQ states '3 million weekly active users as of April
    2026' -- same metric, same stated reference point, two numbers,
    within one document."""

    def test_the_real_4_million_vs_3_million_contradiction_is_caught(self):
        claims = [
            MetricClaim(
                value=4_000_000,
                label="confirmed by Sam Altman on April 8, 2026",
                location="body text, intro section",
            ),
            MetricClaim(
                value=3_000_000,
                label="as of April 2026",
                location="FAQ: 'What is OpenAI Codex CLI?'",
            ),
        ]
        result = check_metric_value_consistency(claims)
        self.assertFalse(result.consistent)
        self.assertEqual(result.distinct_values, (3_000_000, 4_000_000))
        self.assertIn("Sam Altman", result.explanation)
        self.assertIn("FAQ", result.explanation)

    def test_two_claims_that_actually_agree_are_not_flagged(self):
        """Discrimination check: the same article's launch date (April
        16, 2025) is stated identically in both the body text and the
        FAQ -- a genuine agreement, which must NOT be flagged."""
        claims = [
            MetricClaim(value=2025.0, label="launch year, body text", location="intro"),
            MetricClaim(value=2025.0, label="launch year, FAQ", location="FAQ"),
        ]
        result = check_metric_value_consistency(claims)
        self.assertTrue(result.consistent)

    def test_three_or_more_claims_are_supported_not_just_pairs(self):
        claims = [
            MetricClaim(value=100, label="a", location="section 1"),
            MetricClaim(value=100, label="b", location="section 2"),
            MetricClaim(value=150, label="c", location="section 3"),
        ]
        result = check_metric_value_consistency(claims)
        self.assertFalse(result.consistent)
        self.assertEqual(result.distinct_values, (100, 150))

    def test_fewer_than_two_claims_raises_rather_than_trivially_passing(self):
        with self.assertRaises(ValueError):
            check_metric_value_consistency([MetricClaim(1, "x", "y")])


if __name__ == "__main__":
    unittest.main()
