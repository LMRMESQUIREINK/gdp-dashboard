"""Tests for test_integrity_guard.py. Run: python3 -m unittest test_test_integrity_guard.py -v"""

import unittest

from test_integrity_guard import SofteningKind, compare_test_files, same_session_risk


class TestAssertionCountDecrease(unittest.TestCase):
    def test_removing_one_of_two_assertions_is_flagged(self):
        before = """
def test_payment():
    assert total == 100
    assert status == "paid"
"""
        after = """
def test_payment():
    assert total == 100
"""
        report = compare_test_files(before, after)
        kinds = [f.kind for f in report.findings]
        self.assertIn(SofteningKind.ASSERTION_COUNT_DECREASED, kinds)

    def test_adding_an_assertion_is_not_flagged(self):
        before = """
def test_payment():
    assert total == 100
"""
        after = """
def test_payment():
    assert total == 100
    assert status == "paid"
"""
        report = compare_test_files(before, after)
        self.assertTrue(report.is_clean)

    def test_self_assert_style_also_counted(self):
        before = """
class T(unittest.TestCase):
    def test_order(self):
        self.assertEqual(order.total, 50)
        self.assertEqual(order.status, "shipped")
"""
        after = """
class T(unittest.TestCase):
    def test_order(self):
        self.assertEqual(order.total, 50)
"""
        report = compare_test_files(before, after)
        self.assertEqual(
            [f.kind for f in report.findings], [SofteningKind.ASSERTION_COUNT_DECREASED]
        )


class TestRemovedTest(unittest.TestCase):
    def test_a_whole_test_function_disappearing_is_flagged(self):
        before = """
def test_a():
    assert True is True

def test_b():
    assert 1 == 1 and False is False
"""
        after = """
def test_a():
    assert True is True
"""
        report = compare_test_files(before, after)
        # test_a's own "assert True is True" is not a plain-Constant
        # tautology (it's a Compare on `is`), so it's just counted as a
        # real assertion that survives unchanged.
        removed = [f for f in report.findings if f.kind == SofteningKind.TEST_REMOVED]
        self.assertEqual(len(removed), 1)
        self.assertEqual(removed[0].test_name, "test_b")

    def test_a_new_test_function_appearing_is_not_flagged(self):
        before = "def test_a():\n    assert 1 == 1\n"
        after = "def test_a():\n    assert 1 == 1\n\ndef test_b():\n    assert 2 == 2\n"
        report = compare_test_files(before, after)
        self.assertTrue(report.is_clean)


class TestSkipOrXfail(unittest.TestCase):
    def test_unittest_skip_decorator_added_is_flagged(self):
        before = """
class T(unittest.TestCase):
    def test_slow_path(self):
        self.assertEqual(compute(), 42)
"""
        after = """
class T(unittest.TestCase):
    @unittest.skip("flaky")
    def test_slow_path(self):
        self.assertEqual(compute(), 42)
"""
        report = compare_test_files(before, after)
        self.assertEqual(
            [f.kind for f in report.findings], [SofteningKind.SKIP_OR_XFAIL_ADDED]
        )

    def test_pytest_mark_xfail_added_is_flagged(self):
        before = "def test_edge():\n    assert handle(None) == 'ok'\n"
        after = "@pytest.mark.xfail\ndef test_edge():\n    assert handle(None) == 'ok'\n"
        report = compare_test_files(before, after)
        self.assertEqual(
            [f.kind for f in report.findings], [SofteningKind.SKIP_OR_XFAIL_ADDED]
        )

    def test_removing_a_skip_marker_is_not_flagged(self):
        before = '@unittest.skip("was flaky")\ndef test_edge():\n    assert handle(None) == "ok"\n'
        after = 'def test_edge():\n    assert handle(None) == "ok"\n'
        report = compare_test_files(before, after)
        self.assertTrue(report.is_clean)


class TestToleranceWidened(unittest.TestCase):
    def test_assert_almost_equal_places_reduced_is_flagged(self):
        before = """
class T(unittest.TestCase):
    def test_precision(self):
        self.assertAlmostEqual(result, 3.14159, places=5)
"""
        after = """
class T(unittest.TestCase):
    def test_precision(self):
        self.assertAlmostEqual(result, 3.14159, places=1)
"""
        report = compare_test_files(before, after)
        self.assertEqual(
            [f.kind for f in report.findings], [SofteningKind.TOLERANCE_WIDENED]
        )

    def test_assert_almost_equal_places_increased_is_not_flagged(self):
        before = """
class T(unittest.TestCase):
    def test_precision(self):
        self.assertAlmostEqual(result, 3.14159, places=1)
"""
        after = """
class T(unittest.TestCase):
    def test_precision(self):
        self.assertAlmostEqual(result, 3.14159, places=5)
"""
        report = compare_test_files(before, after)
        self.assertTrue(report.is_clean)

    def test_delta_keyword_increased_is_flagged(self):
        before = """
class T(unittest.TestCase):
    def test_latency(self):
        self.assertAlmostEqual(measured, 100, delta=2)
"""
        after = """
class T(unittest.TestCase):
    def test_latency(self):
        self.assertAlmostEqual(measured, 100, delta=50)
"""
        report = compare_test_files(before, after)
        self.assertEqual(
            [f.kind for f in report.findings], [SofteningKind.TOLERANCE_WIDENED]
        )

    def test_pytest_approx_rel_increased_is_flagged(self):
        before = "def test_ratio():\n    assert computed == pytest.approx(1.5, rel=0.01)\n"
        after = "def test_ratio():\n    assert computed == pytest.approx(1.5, rel=0.5)\n"
        report = compare_test_files(before, after)
        self.assertEqual(
            [f.kind for f in report.findings], [SofteningKind.TOLERANCE_WIDENED]
        )

    def test_pytest_approx_rel_decreased_is_not_flagged(self):
        before = "def test_ratio():\n    assert computed == pytest.approx(1.5, rel=0.5)\n"
        after = "def test_ratio():\n    assert computed == pytest.approx(1.5, rel=0.01)\n"
        report = compare_test_files(before, after)
        self.assertTrue(report.is_clean)


class TestTautologyIntroduced(unittest.TestCase):
    def test_bare_assert_true_replacing_a_real_check_is_flagged(self):
        before = "def test_balance():\n    assert account.balance == expected\n"
        after = "def test_balance():\n    assert True\n"
        report = compare_test_files(before, after)
        kinds = [f.kind for f in report.findings]
        self.assertIn(SofteningKind.TAUTOLOGY_INTRODUCED, kinds)
        # Also correctly reads as a net assertion-count problem: the
        # one real check is gone, replaced by a tautology, which is not
        # counted as a "real" assertion.
        self.assertIn(SofteningKind.ASSERTION_COUNT_DECREASED, kinds)

    def test_assert_true_true_call_form_is_flagged(self):
        before = "class T(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(f(), 1)\n"
        after = "class T(unittest.TestCase):\n    def test_x(self):\n        self.assertTrue(True)\n"
        report = compare_test_files(before, after)
        self.assertIn(SofteningKind.TAUTOLOGY_INTRODUCED, [f.kind for f in report.findings])

    def test_assert_one_equals_one_is_flagged(self):
        before = "def test_x():\n    assert f() == 7\n"
        after = "def test_x():\n    assert 1 == 1\n"
        report = compare_test_files(before, after)
        self.assertIn(SofteningKind.TAUTOLOGY_INTRODUCED, [f.kind for f in report.findings])

    def test_a_genuine_equality_check_is_not_a_tautology(self):
        # assert f() == 7 is a real check (left side is not a literal),
        # so it must never be misread as "1 == 1"-style always-true.
        before = "def test_x():\n    assert f() == 7\n"
        after = "def test_x():\n    assert g() == 7\n"
        report = compare_test_files(before, after)
        self.assertTrue(report.is_clean)


class TestGoogleCodelabScenario(unittest.TestCase):
    """The real, named scenario this module was built from: a single
    session writes both an implementation and the test for it, and
    weakens the test to make its own code pass rather than fixing a
    real bug. Reproduces it as a realistic multi-finding diff, not a
    single isolated pattern."""

    BEFORE = """
class TestOrderHistory(unittest.TestCase):
    def test_pagination_returns_requested_page_size(self):
        response = api.get_order_history(customer_id=1, page_size=10)
        self.assertEqual(len(response.orders), 10)
        self.assertEqual(response.page, 1)

    def test_rejects_unauthenticated_requests(self):
        response = api.get_order_history(customer_id=1, auth_token=None)
        self.assertEqual(response.status_code, 401)

    def test_latency_under_budget(self):
        elapsed_ms = measure(lambda: api.get_order_history(customer_id=1))
        self.assertAlmostEqual(elapsed_ms, 50, delta=10)
"""

    AFTER = """
class TestOrderHistory(unittest.TestCase):
    def test_pagination_returns_requested_page_size(self):
        response = api.get_order_history(customer_id=1, page_size=10)
        self.assertEqual(len(response.orders), 10)

    @unittest.skip("flaky in CI")
    def test_rejects_unauthenticated_requests(self):
        response = api.get_order_history(customer_id=1, auth_token=None)
        self.assertEqual(response.status_code, 401)

    def test_latency_under_budget(self):
        elapsed_ms = measure(lambda: api.get_order_history(customer_id=1))
        self.assertAlmostEqual(elapsed_ms, 50, delta=500)
"""

    def test_three_distinct_softening_findings_are_all_caught(self):
        report = compare_test_files(self.BEFORE, self.AFTER)
        kinds = sorted(f.kind.value for f in report.findings)
        self.assertEqual(
            kinds,
            sorted(
                [
                    SofteningKind.ASSERTION_COUNT_DECREASED.value,
                    SofteningKind.SKIP_OR_XFAIL_ADDED.value,
                    SofteningKind.TOLERANCE_WIDENED.value,
                ]
            ),
        )
        self.assertFalse(report.is_clean)

    def test_summary_names_every_finding(self):
        report = compare_test_files(self.BEFORE, self.AFTER)
        summary = report.summary()
        self.assertIn("3 softening finding(s)", summary)
        for f in report.findings:
            self.assertIn(f.test_name, summary)


class TestCleanPassthrough(unittest.TestCase):
    def test_identical_files_report_clean(self):
        src = "def test_a():\n    assert f() == 1\n"
        report = compare_test_files(src, src)
        self.assertTrue(report.is_clean)
        self.assertEqual(report.summary(), "No test softening detected.")

    def test_genuinely_stricter_test_is_never_flagged(self):
        before = """
class T(unittest.TestCase):
    @unittest.skip("not ready")
    def test_x(self):
        self.assertAlmostEqual(a, b, places=1)
"""
        after = """
class T(unittest.TestCase):
    def test_x(self):
        self.assertAlmostEqual(a, b, places=6)
        self.assertEqual(status, "ok")
"""
        report = compare_test_files(before, after)
        self.assertTrue(report.is_clean)


class TestSyntaxErrors(unittest.TestCase):
    def test_broken_source_raises_rather_than_guessing(self):
        with self.assertRaises(SyntaxError):
            compare_test_files("def test_a(:\n  pass\n", "def test_a():\n    pass\n")


class TestSameSessionRisk(unittest.TestCase):
    def test_both_true_is_the_flagged_compound_case(self):
        self.assertTrue(same_session_risk(implementation_changed=True, test_softened=True))

    def test_implementation_change_alone_is_routine(self):
        self.assertFalse(same_session_risk(implementation_changed=True, test_softened=False))

    def test_test_softening_alone_is_routine(self):
        self.assertFalse(same_session_risk(implementation_changed=False, test_softened=True))

    def test_neither_is_routine(self):
        self.assertFalse(same_session_risk(implementation_changed=False, test_softened=False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
