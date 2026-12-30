import unittest

from ci_gate import gate


class TestGate(unittest.TestCase):
    def test_suite_wide_threshold_alone_would_hide_a_chronically_failing_check(self):
        # Hand-verified via a standalone script before writing this test:
        # the overall suite rate (7/10 = 0.7) clears a 0.7 threshold, but
        # one named check (tool_schema) fails every single time -- the
        # exact scenario the real source's own docstring names as the
        # reason per-check gates exist alongside the suite-wide one.
        results = [
            ("no_rag_leak", True), ("no_rag_leak", True),
            ("no_rag_leak", True), ("no_rag_leak", True),
            ("warranty_matches_policy", True), ("warranty_matches_policy", True),
            ("warranty_matches_policy", True),
            ("tool_schema", False), ("tool_schema", False), ("tool_schema", False),
        ]
        result = gate(
            results,
            suite_threshold=0.7,
            per_check={"no_rag_leak": 0.95, "warranty_matches_policy": 0.9, "tool_schema": 0.9},
        )
        self.assertEqual(result.suite_pass_rate, 0.7)
        self.assertEqual(result.suite_gate, "PASS")
        self.assertEqual(result.per_check_gates["tool_schema"].pass_rate, 0.0)
        self.assertEqual(result.per_check_gates["tool_schema"].gate, "FAIL")
        # The suite gate alone PASSES, but deploy must still be False.
        self.assertFalse(result.deploy)

    def test_a_check_never_seen_in_results_defaults_to_zero_not_silently_clean(self):
        results = [("a", True), ("a", True)]
        result = gate(results, suite_threshold=0.5, per_check={"a": 0.5, "never_ran": 0.9})
        self.assertEqual(result.per_check_gates["never_ran"].pass_rate, 0.0)
        self.assertEqual(result.per_check_gates["never_ran"].gate, "FAIL")
        self.assertFalse(result.deploy)

    def test_everything_passing_deploys(self):
        results = [("a", True), ("a", True), ("b", True), ("b", True)]
        result = gate(results, suite_threshold=0.9, per_check={"a": 0.9, "b": 0.9})
        self.assertEqual(result.suite_gate, "PASS")
        self.assertTrue(result.deploy)

    def test_per_check_can_be_empty_only_suite_gate_matters_then(self):
        results = [("a", True), ("a", False)]
        result = gate(results, suite_threshold=0.4, per_check={})
        self.assertEqual(result.suite_pass_rate, 0.5)
        self.assertEqual(result.suite_gate, "PASS")
        self.assertEqual(result.per_check_gates, {})
        self.assertTrue(result.deploy)

    def test_empty_results_rejected_rather_than_dividing_by_zero(self):
        with self.assertRaises(ValueError):
            gate([], suite_threshold=0.5, per_check={})

    def test_per_check_averages_independently_of_other_checks_in_the_same_run(self):
        # A check's own pass rate must come from only its own rows, not be
        # diluted by rows belonging to a different check.
        results = [("a", False), ("a", False), ("a", False), ("b", True)]
        result = gate(results, suite_threshold=0.0, per_check={"a": 0.1, "b": 0.1})
        self.assertEqual(result.per_check_gates["a"].pass_rate, 0.0)
        self.assertEqual(result.per_check_gates["b"].pass_rate, 1.0)


if __name__ == "__main__":
    unittest.main()
