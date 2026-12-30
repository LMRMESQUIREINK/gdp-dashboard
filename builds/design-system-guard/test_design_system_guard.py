import unittest

from design_system_guard import (
    DesignSystem,
    audit,
    check_emoji_rule,
    check_font_compliance,
    check_logo_untouched,
    check_max_text_sizes,
    check_palette_compliance,
    extract_colors,
    extract_font_families,
    extract_font_sizes,
    overall_pass,
)

NAVY_SYSTEM = DesignSystem(
    palette=("#0B2545", "#1C3F6E", "#FFFFFF"),
    shade_tolerance=40.0,
    fonts=("Playfair Display", "Source Sans Pro"),
    no_emoji=True,
    max_text_sizes=4,
    min_edge_margin_px=24,
    logo_src_hint="logo.svg",
)

COMPLIANT_HTML = """
<html><body>
<header><img src="/assets/logo.svg" class="brand-logo" alt="Brand"></header>
<h1 class="headline">Weekly Update</h1>
<p class="body-text">Here is the summary for the team this week.</p>
<div class="agenda"><span class="label">Agenda</span></div>
</body></html>
"""

COMPLIANT_CSS = """
.headline { font-family: "Playfair Display", serif; font-size: 48px; color: #0B2545; }
.body-text { font-family: "Source Sans Pro", sans-serif; font-size: 16px; color: #1C3F6E; }
.label { font-size: 14px; color: #0B2545; }
.agenda { font-size: 18px; background: #FFFFFF; padding: 32px; }
.brand-logo { width: 120px; }
"""

OFFBRAND_HTML = """
<html><body>
<header><img src="/assets/logo.svg" class="brand-logo" alt="Brand"></header>
<h1 class="headline">Weekly Update 🚀</h1>
<p class="body-text">Great news this week! ✨</p>
<div class="agenda"><span class="label">Agenda</span></div>
</body></html>
"""

OFFBRAND_CSS = """
.headline { font-family: Inter, sans-serif; font-size: 48px; color: #3B82F6; }
.body-text { font-family: Inter, sans-serif; font-size: 16px; color: #FF00AA; }
.label { font-size: 14px; color: #E5E5E5; }
.agenda { font-size: 18px; font-weight: bold; background: #F4F1EA; padding: 2px; }
.caption { font-size: 10px; }
.tag { font-size: 22px; }
.brand-logo { filter: grayscale(100%) hue-rotate(90deg); }
"""


class TestExtractors(unittest.TestCase):
    def test_extract_colors_hex_and_rgb(self):
        css = ".a { color: #0B2545; } .b { background: rgb(255, 0, 170); }"
        colors = extract_colors(css)
        self.assertIn((0x0B, 0x25, 0x45), colors)
        self.assertIn((255, 0, 170), colors)

    def test_extract_colors_shorthand_and_opaque_alpha(self):
        css = ".a { color: #fff; } .b { color: #0B2545FF; }"
        colors = extract_colors(css)
        self.assertIn((255, 255, 255), colors)
        self.assertIn((0x0B, 0x25, 0x45), colors)

    def test_translucent_hex_alpha_skipped_as_an_effect_not_a_brand_colour(self):
        # #0B254580 has alpha 0x80/255 ~= 0.50 -- a shadow/overlay tint,
        # not a solid colour choice. Caught against a real shipped page
        # this project already has: prop-firm-dashboard's sales page
        # uses rgba(0,0,0,0.4) for box-shadow depth, and treating that
        # as a solid off-brand black was a real false positive the
        # first draft of this module produced.
        css = ".a { color: #0B254580; } .b { box-shadow: 0 2px 4px rgba(0,0,0,0.4); }"
        colors = extract_colors(css)
        self.assertNotIn((0x0B, 0x25, 0x45), colors)
        self.assertNotIn((0, 0, 0), colors)

    def test_opaque_rgba_still_checked(self):
        css = ".a { color: rgba(255, 0, 170, 1); }"
        colors = extract_colors(css)
        self.assertIn((255, 0, 170), colors)

    def test_hyphenated_id_selector_not_misread_as_a_hex_colour(self):
        # A real bug found while testing against this project's own
        # shipped pages: form#add-contact-form's "#add" is three valid
        # hex digits, and a bare \b still ends right before the
        # hyphen -- so the unfixed pattern misread this selector as the
        # colour #aadddd. A real colour is always terminated by
        # whitespace or CSS punctuation, never a hyphen.
        css = "form#add-contact-form { display: flex; } .x { color: #1C7C74; }"
        colors = extract_colors(css)
        self.assertNotIn((0xAA, 0xDD, 0xDD), colors)
        self.assertIn((0x1C, 0x7C, 0x74), colors)

    def test_font_family_fallback_chain_not_flagged(self):
        # Only the first, primary font is a brand decision -- a system-
        # font fallback chain after it is normal CSS, not a second one.
        css = ".a { font-family: 'Source Sans 3', 'Segoe UI', sans-serif; }"
        names = extract_font_families(css)
        self.assertEqual(names, ["source sans 3"])

    def test_font_family_resolves_css_custom_property(self):
        css = ":root { --font-display: 'Sora', 'Segoe UI', sans-serif; } .h { font-family: var(--font-display); }"
        names = extract_font_families(css)
        self.assertEqual(names, ["sora"])

    def test_font_family_unresolvable_var_is_skipped_not_flagged(self):
        css = ".h { font-family: var(--never-defined); }"
        names = extract_font_families(css)
        self.assertEqual(names, [])

    def test_extract_font_families_drops_generics(self):
        css = '.a { font-family: "Playfair Display", serif; } .b { font-family: sans-serif; }'
        names = extract_font_families(css)
        self.assertIn("playfair display", names)
        self.assertNotIn("serif", names)
        self.assertNotIn("sans-serif", names)

    def test_extract_font_sizes_distinct(self):
        css = ".a{font-size:16px;} .b{font-size:16px;} .c{font-size:24px;}"
        sizes = extract_font_sizes(css)
        self.assertEqual(sizes, ["16px", "24px"])


class TestPaletteCompliance(unittest.TestCase):
    def test_exact_palette_match_passes(self):
        finding = check_palette_compliance(COMPLIANT_CSS, NAVY_SYSTEM)
        self.assertTrue(finding.passed)

    def test_nearby_shade_within_tolerance_passes(self):
        # A colour a few RGB units off the declared navy, well within the
        # guide's own "a few nearby shades Claude is allowed to use" idea.
        css = ".x { color: #0C2748; }"  # ~5 units from #0B2545
        finding = check_palette_compliance(css, NAVY_SYSTEM)
        self.assertTrue(finding.passed)

    def test_far_color_fails(self):
        css = ".x { color: #FF00AA; }"
        finding = check_palette_compliance(css, NAVY_SYSTEM)
        self.assertFalse(finding.passed)
        self.assertIn("ff00aa", finding.detail.lower())

    def test_offbrand_fixture_fails(self):
        finding = check_palette_compliance(OFFBRAND_CSS, NAVY_SYSTEM)
        self.assertFalse(finding.passed)


class TestFontCompliance(unittest.TestCase):
    def test_declared_fonts_pass(self):
        finding = check_font_compliance(COMPLIANT_CSS, NAVY_SYSTEM)
        self.assertTrue(finding.passed)

    def test_undeclared_font_fails(self):
        finding = check_font_compliance(OFFBRAND_CSS, NAVY_SYSTEM)
        self.assertFalse(finding.passed)
        self.assertIn("inter", finding.detail.lower())


class TestEmojiRule(unittest.TestCase):
    def test_rule_off_always_passes(self):
        system = DesignSystem(palette=("#000000",), no_emoji=False)
        finding = check_emoji_rule(OFFBRAND_HTML, system)
        self.assertTrue(finding.passed)

    def test_clean_text_passes(self):
        finding = check_emoji_rule(COMPLIANT_HTML, NAVY_SYSTEM)
        self.assertTrue(finding.passed)

    def test_emoji_in_text_fails(self):
        finding = check_emoji_rule(OFFBRAND_HTML, NAVY_SYSTEM)
        self.assertFalse(finding.passed)
        self.assertIn("2", finding.detail)  # two emoji planted in the fixture


class TestMaxTextSizes(unittest.TestCase):
    def test_within_max_passes(self):
        finding = check_max_text_sizes(COMPLIANT_CSS, NAVY_SYSTEM)
        self.assertTrue(finding.passed)

    def test_over_max_fails(self):
        finding = check_max_text_sizes(OFFBRAND_CSS, NAVY_SYSTEM)
        self.assertFalse(finding.passed)

    def test_rule_not_declared_skips(self):
        system = DesignSystem(palette=("#000000",), max_text_sizes=None)
        finding = check_max_text_sizes(OFFBRAND_CSS, system)
        self.assertTrue(finding.passed)


class TestLogoUntouched(unittest.TestCase):
    def test_no_filter_passes(self):
        finding = check_logo_untouched(COMPLIANT_HTML, COMPLIANT_CSS, NAVY_SYSTEM)
        self.assertTrue(finding.passed)

    def test_filter_on_logo_fails(self):
        finding = check_logo_untouched(OFFBRAND_HTML, OFFBRAND_CSS, NAVY_SYSTEM)
        self.assertFalse(finding.passed)
        self.assertIn("filter", finding.detail.lower())

    def test_no_logo_hint_skips(self):
        system = DesignSystem(palette=("#000000",), logo_src_hint=None)
        finding = check_logo_untouched(OFFBRAND_HTML, OFFBRAND_CSS, system)
        self.assertTrue(finding.passed)

    def test_no_matching_img_tag_skips_cleanly(self):
        html = "<html><body><p>No logo here.</p></body></html>"
        finding = check_logo_untouched(html, "", NAVY_SYSTEM)
        self.assertTrue(finding.passed)
        self.assertIn("nothing to check", finding.detail)


class TestFullAudit(unittest.TestCase):
    def test_compliant_fixture_passes_every_check(self):
        findings = audit(COMPLIANT_HTML, COMPLIANT_CSS, NAVY_SYSTEM)
        self.assertTrue(overall_pass(findings))
        self.assertEqual(len(findings), 5)

    def test_offbrand_fixture_fails_every_real_check(self):
        # A genuine discrimination pair: the same brand spec, a page
        # deliberately built to violate every declared rule at once.
        findings = audit(OFFBRAND_HTML, OFFBRAND_CSS, NAVY_SYSTEM)
        self.assertFalse(overall_pass(findings))
        failed = {f.check for f in findings if not f.passed}
        self.assertEqual(
            failed,
            {"palette_compliance", "font_compliance", "emoji_rule",
             "max_text_sizes", "logo_untouched"},
        )


if __name__ == "__main__":
    unittest.main()
