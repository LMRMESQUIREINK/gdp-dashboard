"""Tests for eyebrow_detector.py.

Proves the port against the real, unmodified Hallmark fixtures first
(the strongest possible check: the real tool's own regression suite,
copied in verbatim), then proves it finds real, previously-undetected
instances in this project's own shipped sales pages."""

import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import eyebrow_detector as ed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.abspath(os.path.join(ROOT, "..", ".."))


def _load(rel_path: str) -> str:
    with open(os.path.join(ROOT, rel_path), encoding="utf-8") as f:
        return f.read()


class TestRealHallmarkFixtures(unittest.TestCase):
    """The two committed, real, unmodified Hallmark fixtures. Each
    carries its own header comment stating the exact expected count
    (`# expected: 6` / `# expected: 0`) and why every case in it was
    chosen — six geometries a weaker, pre-1.3 detector missed, and ten
    shapes a naive detector would wrongly flag."""

    def test_fail_fixture_finds_all_six(self) -> None:
        findings = ed.check54(_load("fixtures/hallmark/eyebrow-fail.html"))
        self.assertEqual(len(findings), 6, [f.text for f in findings])

    def test_fail_fixture_case_1_flex_column_stack(self) -> None:
        findings = ed.check54(_load("fixtures/hallmark/eyebrow-fail.html"))
        self.assertTrue(any("tour" in f.text.lower() for f in findings))

    def test_fail_fixture_case_2_css_signals_only(self) -> None:
        # The one case this port cannot catch via class name or announce
        # vocabulary alone -- it genuinely needs the CSS-lite resolver
        # (text-transform + letter-spacing + font-size signal count).
        findings = ed.check54(_load("fixtures/hallmark/eyebrow-fail.html"))
        self.assertTrue(any("weather and tides" in f.text.lower() for f in findings))

    def test_fail_fixture_case_3_side_by_side_grid(self) -> None:
        findings = ed.check54(_load("fixtures/hallmark/eyebrow-fail.html"))
        self.assertTrue(any("features" in f.text.lower() for f in findings))

    def test_fail_fixture_case_4_hidden_in_media_query(self) -> None:
        findings = ed.check54(_load("fixtures/hallmark/eyebrow-fail.html"))
        self.assertTrue(any("chapter three" in f.text.lower() for f in findings))

    def test_fail_fixture_case_5_classless_heading(self) -> None:
        findings = ed.check54(_load("fixtures/hallmark/eyebrow-fail.html"))
        self.assertTrue(any("introducing" in f.text.lower() for f in findings))

    def test_fail_fixture_case_6_overline_word(self) -> None:
        findings = ed.check54(_load("fixtures/hallmark/eyebrow-fail.html"))
        self.assertTrue(any("pricing" in f.text.lower() for f in findings))

    def test_pass_fixture_finds_nothing(self) -> None:
        findings = ed.check54(_load("fixtures/hallmark/eyebrow-pass.html"))
        self.assertEqual(len(findings), 0, [f.text for f in findings])


class TestDiscrimination(unittest.TestCase):
    """Planted counterexamples proving each exemption rule actually
    discriminates, not just that the two bundled fixtures happen to
    pass."""

    def test_figcaption_is_exempt_even_with_matching_vocabulary_class(self) -> None:
        html = """<!doctype html><html><body>
        <figure><figcaption class="label eyebrow">Plate 9</figcaption><h3>Title</h3></figure>
        </body></html>"""
        self.assertEqual(ed.check54(html), [])

    def test_form_label_bound_with_for_is_exempt(self) -> None:
        html = """<!doctype html><html><body>
        <div><label class="eyebrow" for="x">Email</label><h3>Where to send it</h3><input id="x"></div>
        </body></html>"""
        self.assertEqual(ed.check54(html), [])

    def test_nav_ancestor_skips_the_whole_container(self) -> None:
        html = """<!doctype html><html><body>
        <nav><div><span class="eyebrow">Sections</span><h2>Nav</h2></div></nav>
        </body></html>"""
        self.assertEqual(ed.check54(html), [])

    def test_real_destination_link_is_exempt(self) -> None:
        html = """<!doctype html><html><body>
        <div><a class="eyebrow" href="/changelog/v2">Read the launch post</a><h1>Ship it</h1></div>
        </body></html>"""
        self.assertEqual(ed.check54(html), [])

    def test_text_with_two_digits_is_exempt(self) -> None:
        html = """<!doctype html><html><body>
        <div><p class="eyebrow">Live &middot; 2,318 watching</p><h1>Winter capsule</h1></div>
        </body></html>"""
        self.assertEqual(ed.check54(html), [])

    def test_plain_eyebrow_class_before_a_real_heading_is_caught(self) -> None:
        html = """<!doctype html><html><body>
        <div><p class="eyebrow">Features</p><h2>What it does</h2></div>
        </body></html>"""
        findings = ed.check54(html)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].text, "Features")

    def test_announce_word_alone_with_no_class_is_caught(self) -> None:
        html = """<!doctype html><html><body>
        <div><p>Pricing</p><h2>Pay what you use</h2></div>
        </body></html>"""
        findings = ed.check54(html)
        self.assertEqual(len(findings), 1)

    def test_css_signals_alone_without_matching_class_name_is_caught(self) -> None:
        html = """<!doctype html><html><head><style>
        .odd-name { text-transform: uppercase; letter-spacing: 0.1em; font-size: 0.7rem; }
        </style></head><body>
        <div><p class="odd-name">Weather and tides</p><h2>Read the water</h2></div>
        </body></html>"""
        findings = ed.check54(html)
        self.assertEqual(len(findings), 1)

    def test_one_css_signal_alone_is_not_enough(self) -> None:
        # Only font-size <= 15px (one signal); needs at least two.
        html = """<!doctype html><html><head><style>
        .odd-name { font-size: 0.75rem; }
        </style></head><body>
        <div><p class="odd-name">Weather and tides</p><h2>Read the water</h2></div>
        </body></html>"""
        self.assertEqual(ed.check54(html), [])

    def test_no_heading_bearing_sibling_means_no_hit(self) -> None:
        html = """<!doctype html><html><body>
        <div><p class="eyebrow">Features</p><p>Just a plain paragraph, not a heading.</p></div>
        </body></html>"""
        self.assertEqual(ed.check54(html), [])


class TestAgainstThisProjectsOwnRealPages(unittest.TestCase):
    """Run against this project's own already-shipped sales pages --
    not synthetic fixtures. Both of the two findings this round found
    for real have already been fixed in place (the label removed, per
    Hallmark's own prescribed remedy: 'Cut it; the heading already says
    this'); these tests lock the clean result in as a permanent
    regression check, plus one genuine, honestly-disclosed limitation
    of the gate's own generality that was found at the same time and
    deliberately left as a finding, not a page edit (see README)."""

    def test_recovery_desk_sales_page_clean_except_the_borderline_hero_tag(self) -> None:
        path = os.path.join(REPO_ROOT, "builds/recovery-desk/sales-page/index.html")
        findings = ed.check54(_load(path))
        self.assertEqual(len(findings), 1, [f.text for f in findings])
        self.assertEqual(findings[0].text, "For Oura & Whoop owners")

    def test_prop_firm_dashboard_clean_except_the_gate_limitation_case(self) -> None:
        path = os.path.join(REPO_ROOT, "builds/prop-firm-dashboard/sales-page/index.html")
        findings = ed.check54(_load(path))
        self.assertEqual(len(findings), 1, [f.text for f in findings])
        self.assertEqual(findings[0].text, "Questions")
        self.assertEqual(findings[0].heading_tag, "div")


class TestCssLiteResolver(unittest.TestCase):
    def test_root_tokens_parsed_past_comments(self) -> None:
        css = """
        /* a comment with a colon: and braces are never here */
        :root { --x: 12px; --y: 0.1em; }
        .a { font-size: var(--x); letter-spacing: var(--y); }
        """
        tokens, entries = ed.parse_css(css)
        self.assertEqual(tokens.get("--x"), "12px")
        a = next(e for e in entries if e.classes == ("a",))
        self.assertEqual(ed.decl_value(a.decls, "font-size", tokens), "12px")

    def test_media_query_wrapper_does_not_hide_the_inner_rule(self) -> None:
        css = """
        @media (max-width: 48rem) { .d { display: grid; } }
        """
        _, entries = ed.parse_css(css)
        self.assertTrue(any(e.classes == ("d",) for e in entries))

    def test_px_of_rem_and_em_use_a_16px_root(self) -> None:
        self.assertEqual(ed.px_of("1rem"), 16)
        self.assertEqual(ed.px_of("0.75rem"), 12.0)
        self.assertEqual(ed.px_of("10px"), 10.0)
        self.assertIsNone(ed.px_of("50%"))


class TestCli(unittest.TestCase):
    def test_runs_as_a_real_subprocess_against_both_real_fixtures(self) -> None:
        script = os.path.join(ROOT, "cli.py")
        result = subprocess.run(
            [sys.executable, script,
             os.path.join(ROOT, "fixtures/hallmark/eyebrow-fail.html"),
             os.path.join(ROOT, "fixtures/hallmark/eyebrow-pass.html")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 1)  # the fail fixture has real hits
        self.assertIn("eyebrow-fail.html: 6 finding(s)", result.stdout)
        self.assertIn("eyebrow-pass.html: 0 finding(s)", result.stdout)

    def test_exit_code_zero_when_nothing_found(self) -> None:
        script = os.path.join(ROOT, "cli.py")
        result = subprocess.run(
            [sys.executable, script, os.path.join(ROOT, "fixtures/hallmark/eyebrow-pass.html")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
