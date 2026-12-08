"""Tests reproducing every worked example in the source article, by name,
plus discrimination checks (clean graphs that should NOT trip a
violation) so the consistency checker is proven to discriminate, not
just to fire."""

import unittest

from reasoner import Graph, Inconsistency, Literal, Schema, TYPE


class TestSubclassClosure_PremiumCustomerExample(unittest.TestCase):
    """The article's own RDFS worked example: 'ex:PremiumCustomer
    rdfs:subClassOf ex:Customer . ex:customer7 a ex:PremiumCustomer .'
    -> 'A reasoner can infer this missing fact: ex:customer7 a
    ex:Customer . You did not explicitly store it, but it follows from
    the subclass rule.'"""

    def test_customer7_is_inferred_to_be_a_customer(self):
        schema = Schema()
        schema.declare_subclass("PremiumCustomer", "Customer")
        g = Graph(schema)
        g.add("customer7", TYPE, "PremiumCustomer")

        self.assertNotIn("Customer", g.types_of("customer7"))
        g.materialize()
        self.assertIn("Customer", g.types_of("customer7"))
        # the original asserted type is still present too
        self.assertIn("PremiumCustomer", g.types_of("customer7"))


class TestSubclassClosure_TwoHopExpressShipmentExample(unittest.TestCase):
    """'Suppose the ontology says that every ExpressShipment is a
    Shipment, and every Shipment is a LogisticsEvent. If the graph
    records S-99 as an ExpressShipment, a reasoner can infer that S-99
    is also a Shipment and a LogisticsEvent.' -- a two-hop chain, not
    just the one-hop PremiumCustomer example."""

    def test_s99_is_inferred_to_be_both_shipment_and_logistics_event(self):
        schema = Schema()
        schema.declare_subclass("ExpressShipment", "Shipment")
        schema.declare_subclass("Shipment", "LogisticsEvent")
        g = Graph(schema)
        g.add("S-99", TYPE, "ExpressShipment")

        g.materialize()
        types = g.types_of("S-99")
        self.assertIn("ExpressShipment", types)
        self.assertIn("Shipment", types)
        self.assertIn("LogisticsEvent", types)


class TestDomainRangeInference_PlacedByExample(unittest.TestCase):
    """'ex:placedBy rdfs:domain ex:Order ; rdfs:range ex:Customer .'
    then 'ex:order142 ex:placedBy ex:customer7 .' -> a reasoner can
    infer 'ex:order142 a ex:Order . ex:customer7 a ex:Customer .'"""

    def _schema(self) -> Schema:
        schema = Schema()
        schema.declare_domain("placedBy", "Order")
        schema.declare_range("placedBy", "Customer")
        return schema

    def test_order_and_customer_types_are_both_inferred(self):
        g = Graph(self._schema())
        g.add("order142", "placedBy", "customer7")

        g.materialize()
        self.assertIn("Order", g.types_of("order142"))
        self.assertIn("Customer", g.types_of("customer7"))

    def test_the_articles_own_accidental_wrong_data_example(self):
        """'if you accidentally write: ex:product99 ex:placedBy
        ex:customer7 . and placedBy has domain Order, an RDFS reasoner
        may infer that product99 is an Order. It does not automatically
        say, "this is invalid."' -- reproduced literally: RDFS inference
        must NOT reject this, it must silently (and, per the article,
        questionably) infer product99 is an Order."""
        g = Graph(self._schema())
        g.add("product99", "placedBy", "customer7")

        g.materialize()
        # exactly what the article says happens -- a wrong-looking but
        # unrejected inference, not an error
        self.assertIn("Order", g.types_of("product99"))
        # RDFS-level materialize() raises nothing; only an OWL-level
        # consistency check (tested separately below) can ever flag
        # a graph like this, and even then only if an explicit
        # disjointness axiom says so
        g.materialize()  # idempotent, does not raise

    def test_range_inference_never_fires_on_a_literal_value(self):
        """'The important part is that RDF is a data model' distinguishing
        a resource object from a literal value. A data property's range
        inference must never try to type a literal as if it were a
        resource -- declare hasTotal's range as Money and assert a
        Literal amount, and confirm nothing gets typed Money."""
        schema = self._schema()
        schema.declare_range("hasTotal", "Money")
        g = Graph(schema)
        g.add("order142", "hasTotal", Literal(1250.00))

        g.materialize()
        # no triple anywhere should ever assert a Literal as a subject
        type_triples = g.query(p=TYPE)
        self.assertFalse(any(isinstance(t.subject, Literal) for t in type_triples))
        self.assertEqual(
            [t for t in type_triples if t.obj == "Money"],
            [],
        )


class TestOwlDisjointWith_CustomerProductExample(unittest.TestCase):
    """'ex:Customer owl:disjointWith ex:Product .' then 'ex:item1 a
    ex:Customer . ex:item1 a ex:Product .' -> 'an OWL reasoner can
    identify an inconsistency in the ontology.'"""

    def test_item1_as_both_customer_and_product_is_flagged_inconsistent(self):
        schema = Schema()
        schema.declare_disjoint("Customer", "Product")
        g = Graph(schema)
        g.add("item1", TYPE, "Customer")
        g.add("item1", TYPE, "Product")

        violations = g.check_consistency()
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].kind, "disjoint_class_violation")
        with self.assertRaises(Inconsistency):
            g.require_consistent()

    def test_disjointness_violation_is_still_caught_after_inference_not_only_on_raw_assertions(self):
        """The real-world version of this check: one of the two
        conflicting types might only exist because of subclass or
        domain/range inference, not a direct assertion -- the check
        must run on the materialized graph to catch that."""
        schema = Schema()
        schema.declare_disjoint("Customer", "Product")
        schema.declare_domain("placedBy", "Customer")
        g = Graph(schema)
        g.add("item1", TYPE, "Product")
        g.add("item1", "placedBy", "nobody")  # wrong data, but asserted

        self.assertEqual(g.check_consistency(), [])  # not yet materialized
        g.materialize()
        violations = g.check_consistency()
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].kind, "disjoint_class_violation")

    def test_a_single_class_assertion_alone_is_not_a_violation(self):
        schema = Schema()
        schema.declare_disjoint("Customer", "Product")
        g = Graph(schema)
        g.add("item1", TYPE, "Customer")

        self.assertEqual(g.check_consistency(), [])


class TestOwlFunctionalProperty_BirthDateExample(unittest.TestCase):
    """'ex:hasBirthDate a owl:FunctionalProperty .' -- 'a person has at
    most one birth date.'"""

    def test_two_distinct_birthdates_for_one_person_is_flagged(self):
        schema = Schema()
        schema.declare_functional("hasBirthDate")
        g = Graph(schema)
        g.add("alice", "hasBirthDate", Literal("1990-01-01"))
        g.add("alice", "hasBirthDate", Literal("1991-06-15"))

        violations = g.check_consistency()
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].kind, "functional_property_violation")

    def test_one_birthdate_is_not_a_violation(self):
        schema = Schema()
        schema.declare_functional("hasBirthDate")
        g = Graph(schema)
        g.add("alice", "hasBirthDate", Literal("1990-01-01"))

        self.assertEqual(g.check_consistency(), [])

    def test_the_same_value_asserted_twice_is_not_a_violation(self):
        """Adding the identical fact twice must not look like two
        different values -- the Graph stores a set of Triples."""
        schema = Schema()
        schema.declare_functional("hasBirthDate")
        g = Graph(schema)
        g.add("alice", "hasBirthDate", Literal("1990-01-01"))
        g.add("alice", "hasBirthDate", Literal("1990-01-01"))

        self.assertEqual(g.check_consistency(), [])


class TestOwlInverseOf_ParentChildExample(unittest.TestCase):
    """'ex:hasParent owl:inverseOf ex:hasChild .' then 'ex:alice
    ex:hasParent ex:bob .' -> 'the reasoner can derive: ex:bob
    ex:hasChild ex:alice .'"""

    def test_bob_has_child_alice_is_derived(self):
        schema = Schema()
        schema.declare_inverse("hasParent", "hasChild")
        g = Graph(schema)
        g.add("alice", "hasParent", "bob")

        self.assertEqual(g.query(s="bob", p="hasChild"), [])
        g.materialize()
        results = g.query(s="bob", p="hasChild", o="alice")
        self.assertEqual(len(results), 1)

    def test_the_inverse_declaration_works_symmetrically(self):
        """declare_inverse(a, b) must make b the inverse of a AND a the
        inverse of b -- the article states this as one bidirectional
        relationship, not two independent ones a caller must declare
        separately."""
        schema = Schema()
        schema.declare_inverse("hasParent", "hasChild")
        g = Graph(schema)
        g.add("bob", "hasChild", "alice")  # starting from the OTHER side

        g.materialize()
        self.assertEqual(len(g.query(s="alice", p="hasParent", o="bob")), 1)


class TestOwlTransitiveProperty_ChennaiExample(unittest.TestCase):
    """'If partOf is transitive and you have: Chennai is part of Tamil
    Nadu. Tamil Nadu is part of India. the system can infer: Chennai is
    part of India.'"""

    def test_chennai_is_inferred_part_of_india(self):
        schema = Schema()
        schema.declare_transitive("partOf")
        g = Graph(schema)
        g.add("Chennai", "partOf", "TamilNadu")
        g.add("TamilNadu", "partOf", "India")

        self.assertEqual(g.query(s="Chennai", p="partOf", o="India"), [])
        g.materialize()
        self.assertEqual(len(g.query(s="Chennai", p="partOf", o="India")), 1)

    def test_a_non_transitive_property_is_never_closed(self):
        """Control case: the exact same two-hop shape, but the property
        is NOT declared transitive -- must not infer the shortcut edge,
        proving the closure is driven by the schema declaration, not by
        shape alone."""
        schema = Schema()  # partOf NOT declared transitive here
        g = Graph(schema)
        g.add("Chennai", "partOf", "TamilNadu")
        g.add("TamilNadu", "partOf", "India")

        g.materialize()
        self.assertEqual(g.query(s="Chennai", p="partOf", o="India"), [])


class TestOpenWorldAssumption_SupplierEmailExample(unittest.TestCase):
    """'If your graph does not say that a customer has an email, OWL
    assumes the email is unknown, not that the customer has no email.'"""

    def test_a_missing_property_reports_unknown_never_false(self):
        g = Graph(Schema())
        g.add("supplier5", TYPE, "Supplier")
        # deliberately no hasEmail triple anywhere for supplier5

        self.assertEqual(g.has_property("supplier5", "hasEmail"), "UNKNOWN")
        # and definitely not a bare False/"FALSE" -- the article's whole
        # point is that this code path must never say that
        self.assertNotEqual(g.has_property("supplier5", "hasEmail"), "FALSE")

    def test_a_present_property_reports_true(self):
        g = Graph(Schema())
        g.add("supplier5", "hasEmail", Literal("ops@supplier5.example"))

        self.assertEqual(g.has_property("supplier5", "hasEmail"), "TRUE")


class TestCompactExampleFromTheArticle(unittest.TestCase):
    """The article's own full worked "compact example" Turtle block,
    reproduced as one combined scenario end to end: Order/Customer/
    PremiumCustomer classes, placedBy domain/range, order142 placedBy
    customer7, customer7 a PremiumCustomer -- 'Because PremiumCustomer
    is a subclass of Customer, a reasoner can derive that customer7 is a
    Customer, even though that second type assertion was never
    written.'"""

    def test_the_full_compact_example_end_to_end(self):
        schema = Schema()
        schema.declare_subclass("PremiumCustomer", "Customer")
        schema.declare_domain("placedBy", "Order")
        schema.declare_range("placedBy", "Customer")

        g = Graph(schema)
        g.add("order142", "placedBy", "customer7")
        g.add("order142", "hasTotal", Literal(1250.00))
        g.add("customer7", TYPE, "PremiumCustomer")

        g.materialize()

        self.assertIn("Order", g.types_of("order142"))
        self.assertIn("Customer", g.types_of("customer7"))
        self.assertIn("PremiumCustomer", g.types_of("customer7"))
        # the literal total must never have become a type-bearing subject
        self.assertFalse(
            any(isinstance(t.subject, Literal) for t in g.query(p=TYPE))
        )


class TestMaterializeIsIdempotentAndTerminates(unittest.TestCase):
    def test_calling_materialize_twice_adds_nothing_the_second_time(self):
        schema = Schema()
        schema.declare_subclass("PremiumCustomer", "Customer")
        g = Graph(schema)
        g.add("customer7", TYPE, "PremiumCustomer")

        first_pass_additions = g.materialize()
        self.assertGreater(first_pass_additions, 0)
        second_pass_additions = g.materialize()
        self.assertEqual(second_pass_additions, 0)

    def test_a_cyclic_transitive_property_does_not_loop_forever(self):
        """A pathological but legal graph: a transitive property with a
        genuine cycle (A partOf B, B partOf A). materialize() must still
        terminate, since Triples are deduplicated via a set and no new
        fact can be added once the closure is complete."""
        schema = Schema()
        schema.declare_transitive("partOf")
        g = Graph(schema)
        g.add("A", "partOf", "B")
        g.add("B", "partOf", "A")

        g.materialize()  # must return, not hang
        self.assertEqual(len(g.query(s="A", p="partOf", o="A")), 1)
        self.assertEqual(len(g.query(s="B", p="partOf", o="B")), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
