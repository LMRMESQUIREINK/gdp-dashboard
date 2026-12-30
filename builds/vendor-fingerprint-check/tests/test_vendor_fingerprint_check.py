import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from vendor_registry import Fingerprint, Registry, VendorRecord, default_registry
from extract_fingerprints import extract_fingerprints, extract_fingerprints_per_line
from check_vendor_consistency import check_vendor_consistency

from fixtures import (
    GROKBOT_NOTCH_SERVER_EXCERPT,
    GROKBOT_NOTCH_MOTION_LAB_EXCERPT,
    AI_USAGEBAR_GROKBOT_FETCH_EXCERPT,
    HONEST_TOOL_EXCERPT,
    PROSE_MENTION_ONLY_EXCERPT,
)


class TestFingerprintDataclass(unittest.TestCase):
    def test_rejects_unknown_kind(self):
        with self.assertRaises(ValueError):
            Fingerprint(kind="bogus", value="x", evidence="y")

    def test_rejects_empty_value(self):
        with self.assertRaises(ValueError):
            Fingerprint(kind="domain", value="  ", evidence="y")


class TestVendorRecordMatching(unittest.TestCase):
    def setUp(self):
        self.cursor = VendorRecord(
            name="Anysphere (Cursor)",
            domain_suffixes=("cursor.sh",),
            bundle_id_prefixes=("com.anysphere.",),
            header_prefixes=("x-cursor-",),
            path_markers=("Application Support/Cursor",),
        )

    def test_domain_suffix_match(self):
        fp = Fingerprint(kind="domain", value="api2.cursor.sh", evidence="t")
        self.assertTrue(self.cursor.matches(fp))

    def test_unrelated_domain_no_match(self):
        fp = Fingerprint(kind="domain", value="api.openai.com", evidence="t")
        self.assertFalse(self.cursor.matches(fp))

    def test_bundle_id_prefix_match(self):
        fp = Fingerprint(kind="bundle_id", value="com.anysphere.sand", evidence="t")
        self.assertTrue(self.cursor.matches(fp))

    def test_header_prefix_match(self):
        fp = Fingerprint(kind="header_prefix", value="x-cursor-checksum", evidence="t")
        self.assertTrue(self.cursor.matches(fp))

    def test_header_prefix_no_match_for_unrelated_header(self):
        fp = Fingerprint(kind="header_prefix", value="x-ghost-mode", evidence="t")
        self.assertFalse(self.cursor.matches(fp))

    def test_path_marker_match(self):
        fp = Fingerprint(
            kind="local_path",
            value="Library/Application Support/Cursor/User/globalStorage",
            evidence="t",
        )
        self.assertTrue(self.cursor.matches(fp))


class TestExtraction(unittest.TestCase):
    def test_extracts_domain_from_real_server_excerpt(self):
        fps = extract_fingerprints(GROKBOT_NOTCH_SERVER_EXCERPT, "server.mjs")
        domains = {fp.value for fp in fps if fp.kind == "domain"}
        self.assertIn("api2.cursor.sh", domains)

    def test_extracts_header_names_from_real_server_excerpt(self):
        fps = extract_fingerprints(GROKBOT_NOTCH_SERVER_EXCERPT, "server.mjs")
        headers = {fp.value for fp in fps if fp.kind == "header_prefix"}
        self.assertIn("x-cursor-checksum", headers)
        self.assertIn("x-cursor-client-type", headers)
        self.assertIn("x-ghost-mode", headers)

    def test_extracts_local_path_from_real_server_excerpt(self):
        fps = extract_fingerprints(GROKBOT_NOTCH_SERVER_EXCERPT, "server.mjs")
        paths = [fp.value for fp in fps if fp.kind == "local_path"]
        self.assertTrue(any("Application Support/Cursor" in p for p in paths))

    def test_extracts_bundle_id_from_real_motion_lab_comment(self):
        fps = extract_fingerprints(GROKBOT_NOTCH_MOTION_LAB_EXCERPT, "motion-lab.js:1")
        bundle_ids = {fp.value for fp in fps if fp.kind == "bundle_id"}
        self.assertIn("com.anysphere.sand", bundle_ids)

    def test_extracts_from_real_ai_usagebar_excerpt(self):
        fps = extract_fingerprints(AI_USAGEBAR_GROKBOT_FETCH_EXCERPT, "fetch.rs")
        domains = {fp.value for fp in fps if fp.kind == "domain"}
        headers = {fp.value for fp in fps if fp.kind == "header_prefix"}
        self.assertIn("api2.cursor.sh", domains)
        self.assertIn("x-cursor-client-type", headers)

    def test_prose_mention_produces_no_cursor_fingerprint(self):
        """A bare prose mention of a competitor's name ('Unlike Cursor...')
        must never itself become a fingerprint -- only structural literals
        (domains, bundle ids, header names, paths) count."""
        fps = extract_fingerprints(PROSE_MENTION_ONLY_EXCERPT, "t")
        for fp in fps:
            self.assertNotIn("cursor", fp.value.lower())

    def test_honest_tool_excerpt_extracts_only_its_own_identifiers(self):
        fps = extract_fingerprints(HONEST_TOOL_EXCERPT, "t")
        domains = {fp.value for fp in fps if fp.kind == "domain"}
        headers = {fp.value for fp in fps if fp.kind == "header_prefix"}
        self.assertIn("api.honesttool.example.com", domains)
        self.assertIn("x-honesttool-client-version", headers)

    def test_per_line_extraction_carries_line_numbers_in_evidence(self):
        text = "const a = 1;\nconst BACKEND = \"https://api2.cursor.sh\";\n"
        fps = extract_fingerprints_per_line(text, "server.mjs")
        domain_fps = [fp for fp in fps if fp.kind == "domain"]
        self.assertEqual(len(domain_fps), 1)
        self.assertEqual(domain_fps[0].evidence, "server.mjs:2")


class TestCheckVendorConsistency(unittest.TestCase):
    def setUp(self):
        self.registry = default_registry()

    def test_real_grokbot_notch_finding_is_strong_and_reproduced(self):
        """The actual round-one finding, reproduced as a permanent
        regression test: claimed vendor xAI, real fingerprints resolve
        strongly to Anysphere (Cursor) across 3+ independent categories."""
        fps = []
        fps += extract_fingerprints(GROKBOT_NOTCH_SERVER_EXCERPT, "server.mjs")
        fps += extract_fingerprints(GROKBOT_NOTCH_MOTION_LAB_EXCERPT, "motion-lab.js:1")

        findings = check_vendor_consistency("xAI", fps, self.registry)

        self.assertEqual(len(findings), 1)
        finding = findings[0]
        self.assertEqual(finding.resolved_vendor, "Anysphere (Cursor)")
        self.assertEqual(finding.severity, "strong")
        self.assertGreaterEqual(len(finding.matched_categories), 3)
        self.assertIn("domain", finding.matched_categories)
        self.assertIn("bundle_id", finding.matched_categories)
        self.assertIn("header_prefix", finding.matched_categories)
        self.assertIn("local_path", finding.matched_categories)

    def test_second_independent_real_source_reaches_the_same_vendor(self):
        """A completely separate, independently-written real codebase
        (akitaonrails/ai-usagebar) exhibits the identical pattern --
        proof this generalizes beyond the one source it was built from."""
        fps = extract_fingerprints(AI_USAGEBAR_GROKBOT_FETCH_EXCERPT, "fetch.rs")
        findings = check_vendor_consistency("xAI", fps, self.registry)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].resolved_vendor, "Anysphere (Cursor)")
        # Only domain + header_prefix appear in this excerpt (no bundle id
        # or local-path literal here), so this is a real, independent,
        # slightly weaker (but still multi-category) confirmation.
        self.assertGreaterEqual(len(findings[0].matched_categories), 2)

    def test_honest_tool_has_no_mismatch(self):
        fps = extract_fingerprints(HONEST_TOOL_EXCERPT, "t")
        findings = check_vendor_consistency("HonestTool", fps, self.registry)
        self.assertEqual(findings, [])

    def test_prose_mention_alone_produces_no_finding(self):
        fps = extract_fingerprints(PROSE_MENTION_ONLY_EXCERPT, "t")
        findings = check_vendor_consistency("HonestTool", fps, self.registry)
        self.assertEqual(findings, [])

    def test_claimed_vendor_matching_registry_name_is_excluded(self):
        """If the claimed vendor IS the registry's resolved vendor (a tool
        honestly claiming to be built on Cursor's own infrastructure),
        that must never be reported as a mismatch against itself."""
        fps = extract_fingerprints(GROKBOT_NOTCH_SERVER_EXCERPT, "server.mjs")
        findings = check_vendor_consistency("Anysphere (Cursor)", fps, self.registry)
        self.assertEqual(findings, [])

    def test_weak_finding_from_a_single_category(self):
        fps = [Fingerprint(kind="domain", value="api2.cursor.sh", evidence="t")]
        findings = check_vendor_consistency("xAI", fps, self.registry)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "weak")
        self.assertEqual(findings[0].matched_categories, ("domain",))

    def test_unknown_vendor_fingerprint_produces_no_finding(self):
        """A fingerprint that resolves to no known vendor in the registry
        at all must never manufacture a finding out of nothing."""
        fps = [Fingerprint(kind="domain", value="totally-unrelated.example", evidence="t")]
        findings = check_vendor_consistency("xAI", fps, self.registry)
        self.assertEqual(findings, [])

    def test_findings_sorted_strongest_first(self):
        custom_registry = Registry(
            vendors=(
                VendorRecord(name="VendorA", domain_suffixes=("a.example",)),
                VendorRecord(
                    name="VendorB",
                    domain_suffixes=("b.example",),
                    header_prefixes=("x-b-",),
                    bundle_id_prefixes=("com.vendorb.",),
                ),
            )
        )
        fps = [
            Fingerprint(kind="domain", value="api.a.example", evidence="t"),
            Fingerprint(kind="domain", value="api.b.example", evidence="t"),
            Fingerprint(kind="header_prefix", value="x-b-token", evidence="t"),
            Fingerprint(kind="bundle_id", value="com.vendorb.app", evidence="t"),
        ]
        findings = check_vendor_consistency("Claimed", fps, custom_registry)
        self.assertEqual(len(findings), 2)
        self.assertEqual(findings[0].resolved_vendor, "VendorB")
        self.assertEqual(findings[0].severity, "strong")
        self.assertEqual(findings[1].resolved_vendor, "VendorA")
        self.assertEqual(findings[1].severity, "weak")


if __name__ == "__main__":
    unittest.main()
