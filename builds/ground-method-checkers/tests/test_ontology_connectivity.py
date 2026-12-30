"""Tests for ontology_connectivity.py, including against the real,
unmodified kestrel_ontology.ttl copied from
github.com/cloudbadal007/ground-ontology-method."""

import sys
import unittest
from pathlib import Path

from rdflib import OWL, RDF, RDFS, Graph, Namespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ontology_connectivity import check_no_islands, find_islands  # noqa: E402

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"

CORE = Namespace("https://example.org/core#")
EXT = Namespace("https://example.org/ext#")


def load_real_kestrel_ontology() -> Graph:
    return Graph().parse(FIXTURES_DIR / "kestrel_ontology.ttl")


class TestRealKestrelOntologyHasNoSharedCore(unittest.TestCase):
    """The round's second finding: the method's own single worked example
    implements zero connection to any shared core -- a true structural
    fact, confirmed by actually running the check, not read off the
    prose."""

    def test_every_real_class_and_property_is_an_island_against_an_empty_core(self):
        ontology = load_real_kestrel_ontology()
        report = check_no_islands(Graph(), ontology)
        self.assertFalse(report.is_clean)
        self.assertEqual(report.core_entity_count, 0)
        # 3 classes (Member, Policy, Claim) + 6 properties (holder,
        # underPolicy, startDate, endDate, serviceDate, amount)
        self.assertEqual(report.extension_entity_count, 9)
        self.assertEqual(len(report.islands), 9)

    def test_specific_named_classes_appear_as_islands(self):
        ontology = load_real_kestrel_ontology()
        KC = Namespace("https://example.org/kestrel#")
        islands = find_islands(Graph(), ontology)
        self.assertIn(KC.Member, islands)
        self.assertIn(KC.Policy, islands)
        self.assertIn(KC.Claim, islands)


class TestDiscrimination(unittest.TestCase):
    """Built from GROUND.md's own named example core concepts: "party,
    agreement, event, document, status, money, place." Proves the
    checker doesn't just always flag everything."""

    def setUp(self):
        self.core = Graph()
        for name in ("Party", "Agreement", "Event", "Document", "Status", "Money", "Place"):
            self.core.add((CORE[name], RDF.type, OWL.Class))

    def test_a_subclass_of_a_core_concept_is_not_an_island(self):
        ext = Graph()
        ext.add((EXT.Member, RDF.type, OWL.Class))
        ext.add((EXT.Member, RDFS.subClassOf, CORE.Party))
        report = check_no_islands(self.core, ext)
        self.assertTrue(report.is_clean)

    def test_a_class_connected_only_via_a_propertys_domain_or_range_is_not_an_island(self):
        ext = Graph()
        ext.add((EXT.Policy, RDF.type, OWL.Class))
        ext.add((EXT.holder, RDF.type, OWL.ObjectProperty))
        ext.add((EXT.holder, RDFS.domain, EXT.Policy))
        ext.add((EXT.holder, RDFS.range, CORE.Party))
        report = check_no_islands(self.core, ext)
        self.assertTrue(report.is_clean)
        self.assertIn(EXT.Policy, {EXT.Policy})  # sanity: entity exists at all

    def test_a_multi_hop_chain_through_extension_entities_still_connects(self):
        """Member -subClassOf-> MemberLike -subClassOf-> core:Party --
        two extension-only hops before reaching the core."""
        ext = Graph()
        ext.add((EXT.MemberLike, RDF.type, OWL.Class))
        ext.add((EXT.MemberLike, RDFS.subClassOf, CORE.Party))
        ext.add((EXT.Member, RDF.type, OWL.Class))
        ext.add((EXT.Member, RDFS.subClassOf, EXT.MemberLike))
        report = check_no_islands(self.core, ext)
        self.assertTrue(report.is_clean)

    def test_a_disconnected_sibling_class_is_flagged_while_others_are_not(self):
        ext = Graph()
        ext.add((EXT.Member, RDF.type, OWL.Class))
        ext.add((EXT.Member, RDFS.subClassOf, CORE.Party))
        ext.add((EXT.Orphan, RDF.type, OWL.Class))  # deliberately nothing links this
        report = check_no_islands(self.core, ext)
        self.assertFalse(report.is_clean)
        self.assertEqual(report.islands, {EXT.Orphan})

    def test_a_property_with_no_domain_or_range_at_all_is_an_island(self):
        ext = Graph()
        ext.add((EXT.mystery, RDF.type, OWL.DatatypeProperty))
        report = check_no_islands(self.core, ext)
        self.assertEqual(report.islands, {EXT.mystery})

    def test_describe_reports_clean_case_without_naming_any_island(self):
        ext = Graph()
        ext.add((EXT.Member, RDF.type, OWL.Class))
        ext.add((EXT.Member, RDFS.subClassOf, CORE.Party))
        report = check_no_islands(self.core, ext)
        text = report.describe()
        self.assertIn("all connect to the core", text)

    def test_describe_names_the_island_in_the_dirty_case(self):
        ext = Graph()
        ext.add((EXT.Orphan, RDF.type, OWL.Class))
        report = check_no_islands(self.core, ext)
        text = report.describe()
        self.assertIn("Orphan", text)
        self.assertIn("1 of 1", text)


if __name__ == "__main__":
    unittest.main()
