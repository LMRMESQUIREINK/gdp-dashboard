"""
Tests for check_referent_resolution(), the fourth check added to
listicle_checker.py by wiring in /builds/label-referent-resolver/.

Fixtures reproduce real entries from "12 GitHub Skills That Turn Claude
Code Into an Entire Company" (Adarsh Subham) -- the exact source and
candidate data that motivated building label_referent_resolver.py in
the first place, not synthetic stand-ins -- plus discrimination cases
proving the check stays quiet on a clean, uniquely-resolved match.

Run with: python3 -m pytest tests/ -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from label_referent_resolver import Candidate, CountComparison, Verdict
from listicle_checker import Entry, Listicle, audit, check_referent_resolution


def _skills_listicle(entries: list[Entry]) -> Listicle:
    return Listicle(
        title="12 GitHub Skills That Turn Claude Code Into an Entire Company",
        publisher="Adarsh Subham",
        published_date="2026-12-14",
        total_count=12,
        entries=entries,
    )


class TestRealGstackCase(unittest.TestCase):
    """Co-founder / gstack: resolves uniquely, near-exact match -- no finding."""

    def test_clean_match_produces_no_finding(self):
        entry = Entry(
            name="Co-founder",
            rank=1,
            metric_value=144_000,
            candidates=[Candidate("garrytan/gstack", 142_958, note="GitRanks, Dec 14 2026")],
        )
        findings = check_referent_resolution(_skills_listicle([entry]))
        self.assertEqual(findings, [])


class TestRealUiUxProMaxMismatch(unittest.TestCase):
    """Designer / UI UX Pro Max: resolves uniquely, but claim understates
    the real count by ~36% -- the sharpest finding of that round."""

    def test_real_understatement_is_flagged(self):
        entry = Entry(
            name="Designer",
            rank=3,
            metric_value=104_000,
            candidates=[
                Candidate("nextlevelbuilder/ui-ux-pro-max-skill", 163_486, note="dated Dec 14 2026")
            ],
        )
        findings = check_referent_resolution(_skills_listicle([entry]))
        self.assertEqual(len(findings), 1)
        f = findings[0]
        self.assertIs(f.verdict, Verdict.UNIQUELY_IDENTIFIED)
        self.assertIs(f.count_comparison, CountComparison.CLAIM_UNDERSTATES)
        self.assertIn("understates", f.explanation)


class TestRealClaudeSeoAmbiguity(unittest.TestCase):
    """SEO agency / Claude SEO: at least 8 unrelated real repos share
    the concept, with no single one canonical."""

    def test_ambiguous_label_is_flagged(self):
        entry = Entry(
            name="SEO agency",
            rank=6,
            metric_value=36_000,
            candidates=[
                Candidate("davidamom/claude-seo"),
                Candidate("rudycelekli/claude-seo"),
                Candidate("dajiaohuang/claude-seo"),
                Candidate("AgriciDaniel/claude-seo"),
                Candidate("arnoldwender/claude-seo"),
                Candidate("threadali/claude-seo-agency"),
                Candidate("seranking/seo-skills"),
                Candidate("Bhanunamikaze/Agentic-SEO-Skill"),
            ],
        )
        findings = check_referent_resolution(_skills_listicle([entry]))
        self.assertEqual(len(findings), 1)
        self.assertIs(findings[0].verdict, Verdict.AMBIGUOUS_MANY_CANDIDATES)


class TestEntryWithNoCandidatesIsSkipped(unittest.TestCase):
    """candidates=None (the default) means "not researched yet" --
    a different, lighter condition from candidates=[] (researched,
    found nothing), and this check must not fabricate a verdict for it."""

    def test_unresearched_entry_produces_no_finding(self):
        entry = Entry(name="Company brain", rank=11, metric_value=59_000)
        findings = check_referent_resolution(_skills_listicle([entry]))
        self.assertEqual(findings, [])

    def test_researched_but_empty_is_a_real_finding(self):
        entry = Entry(name="Company brain", rank=11, metric_value=59_000, candidates=[])
        findings = check_referent_resolution(_skills_listicle([entry]))
        self.assertEqual(len(findings), 1)
        self.assertIs(findings[0].verdict, Verdict.NO_CANDIDATES_FOUND)


class TestWiredIntoFullAudit(unittest.TestCase):
    """The new check participates in audit()/Report alongside the three
    pre-existing checks, and a listicle mixing a clean self-reference
    case with an ambiguous referent case reports both."""

    def test_report_carries_referent_findings(self):
        listicle = Listicle(
            title="Top 2 Open-Source X on GitHub",
            publisher="Acme",
            total_count=2,
            entries=[
                Entry(
                    "Acme Widget",
                    rank=1,
                    title_link="https://acme.example/widget",
                    metric_value=5000,
                ),
                Entry(
                    "Generic SEO Tool",
                    rank=2,
                    metric_value=1000,
                    candidates=[
                        Candidate("a/generic-seo-tool"),
                        Candidate("b/generic-seo-tool-fork"),
                    ],
                ),
            ],
        )
        report = audit([listicle])
        self.assertFalse(report.is_clean)
        self.assertEqual(len(report.self_references), 1)
        self.assertEqual(len(report.referent_findings), 1)
        self.assertIs(
            report.referent_findings[0].verdict, Verdict.AMBIGUOUS_MANY_CANDIDATES
        )

    def test_clean_listicle_with_no_candidates_anywhere_stays_clean(self):
        listicle = Listicle(
            title="Top 1 Open-Source X on GitHub",
            publisher="Acme",
            total_count=1,
            entries=[
                Entry(
                    "Unrelated Tool",
                    rank=1,
                    title_link="https://unrelated.example/",
                    metric_value=5000,
                )
            ],
        )
        report = audit([listicle])
        self.assertTrue(report.is_clean)


if __name__ == "__main__":
    unittest.main()
