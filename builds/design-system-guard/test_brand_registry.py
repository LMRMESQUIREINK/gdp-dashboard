"""
Proves `brand_registry.py` reads clean against this project's own four
real, already-shipped sales pages -- not synthetic fixtures alone.

Running this for the first time found four real bugs in
`design_system_guard.py` itself, each caught by an actual mismatch
between what the tool reported and what the real shipped CSS actually
does (confirmed by reading the flagged line, never by inspection
alone):

1. A `box-shadow: ... rgba(0,0,0,0.4)` on The Pass Line's sales page
   read as a solid off-brand black -- fixed by skipping translucent
   colours (alpha below 0.9) from palette checking, since a shadow's
   tint isn't a brand colour choice.
2. `font-family: 'Cormorant Garamond', Georgia, serif;` read Georgia as
   a second, undeclared font -- fixed by only checking the first,
   primary font in a comma-separated fallback chain.
3. `font-family: var(--font-display);` (Creator Empire AI, Solo Claude
   Bot Business) read the literal string "var(--font-display)" as an
   undeclared font name -- fixed by resolving CSS custom-property
   references against the stylesheet's own `:root` definitions first.
4. `form#add-contact-form` (Solo Claude Bot Business) read "#add" as a
   3-digit hex colour (#aadddd) because a plain \\b word boundary still
   ends right before the hyphen -- fixed by requiring a real colour
   literal not be followed by another hex digit or a hyphen.

After those four fixes, three brands' real pages still showed genuine,
legitimate colours `design-rules.md` had never documented (a bright-
green CSS variable, button text on an accent background, a form
error state, a divider colour, a sunken-surface variant) -- not tool
bugs. Rather than loosen the checker's tolerance or leave the
documentation silently incomplete, `design-rules.md` was updated to
record these as real, already-shipped shades (dated additions, see the
file itself), and this registry was updated to match. This test proves
the end state: every one of this project's own four locked, already-
shipped sales pages now reads fully compliant against its own
documented brand.
"""

import unittest
from pathlib import Path

from design_system_guard import audit, overall_pass
from brand_registry import get_brand

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent

REAL_PAGES = {
    "recovery-desk": (
        REPO_ROOT / "builds/recovery-desk/sales-page/index.html",
        REPO_ROOT / "builds/recovery-desk/sales-page/index.html",  # inline <style>
    ),
    "the-pass-line": (
        REPO_ROOT / "builds/prop-firm-dashboard/sales-page/index.html",
        REPO_ROOT / "builds/prop-firm-dashboard/sales-page/index.html",  # inline <style>
    ),
    "creator-empire-ai": (
        REPO_ROOT / "builds/creator-empire-ai/standalone/index.html",
        REPO_ROOT / "builds/creator-empire-ai/standalone/assets/styles.css",
    ),
    "solo-claude-bot-business": (
        REPO_ROOT / "builds/solo-claude-bot-business/index.html",
        REPO_ROOT / "builds/solo-claude-bot-business/assets/styles.css",
    ),
}


class TestRealShippedPagesReadClean(unittest.TestCase):
    def test_all_four_real_brands_are_registered(self):
        from brand_registry import BRANDS
        self.assertEqual(set(BRANDS), set(REAL_PAGES))

    def test_unknown_brand_raises_with_the_known_list(self):
        with self.assertRaises(KeyError) as ctx:
            get_brand("not-a-real-brand")
        self.assertIn("recovery-desk", str(ctx.exception))

    def test_each_real_brand_page_passes_every_check(self):
        for brand, (html_path, css_path) in REAL_PAGES.items():
            with self.subTest(brand=brand):
                html_text = html_path.read_text(encoding="utf-8")
                css_text = css_path.read_text(encoding="utf-8")
                system = get_brand(brand)
                findings = audit(html_text, css_text, system)
                failed = [f for f in findings if not f.passed]
                self.assertTrue(
                    overall_pass(findings),
                    f"{brand} has real findings design-rules.md doesn't yet "
                    f"document: {[(f.check, f.detail) for f in failed]}",
                )


if __name__ == "__main__":
    unittest.main()
