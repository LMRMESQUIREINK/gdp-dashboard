import unittest

from prereg import Amendment, Preregistration, PreregistrationError, decide_amended, resume_holds


class TestDecide(unittest.TestCase):
    def setUp(self):
        self.prereg = Preregistration(
            "test suite",
            [
                {"id": "H1", "claim": "the workflow finds more bugs than one agent"},
                {"id": "H8", "claim": "a crashed run resumes without paying twice"},
            ],
        )

    def test_true_is_supported(self):
        v = self.prereg.decide("H1", True, "D 0.74, A 0.02")
        self.assertEqual(v["verdict"], "SUPPORTED")
        self.assertEqual(v["claim"], "the workflow finds more bugs than one agent")

    def test_false_is_not_supported(self):
        v = self.prereg.decide("H1", False, "D 0.02, A 0.02")
        self.assertEqual(v["verdict"], "NOT SUPPORTED")

    def test_none_is_reported_not_decided(self):
        v = self.prereg.decide("H1", None, "no comparison data this run")
        self.assertEqual(v["verdict"], "REPORTED")

    def test_an_unregistered_id_raises(self):
        with self.assertRaises(PreregistrationError):
            self.prereg.decide("H99", True, "anything")


class TestHashLock(unittest.TestCase):
    def test_the_same_hypotheses_reproduce_the_same_hash(self):
        a = Preregistration("t", [{"id": "H1", "claim": "x"}])
        b = Preregistration("t", [{"id": "H1", "claim": "x"}])
        self.assertEqual(a.sha256, b.sha256)

    def test_verify_unchanged_passes_against_its_own_hash(self):
        p = Preregistration("t", [{"id": "H1", "claim": "x"}])
        p.verify_unchanged(p.sha256)  # must not raise

    def test_a_changed_claim_is_caught_by_verify_unchanged(self):
        pinned_hash = Preregistration("t", [{"id": "H1", "claim": "x"}]).sha256
        loosened = Preregistration("t", [{"id": "H1", "claim": "x, but easier to satisfy"}])
        with self.assertRaises(PreregistrationError):
            loosened.verify_unchanged(pinned_hash)

    def test_an_added_hypothesis_is_caught_by_verify_unchanged(self):
        pinned_hash = Preregistration("t", [{"id": "H1", "claim": "x"}]).sha256
        expanded = Preregistration("t", [{"id": "H1", "claim": "x"}, {"id": "H2", "claim": "y"}])
        with self.assertRaises(PreregistrationError):
            expanded.verify_unchanged(pinned_hash)


class TestResumeHolds(unittest.TestCase):
    """resume_holds() against real numbers, not just synthetic ones: the toy
    demo (S28) and the formal test (H8) from FareedKhan-dev/dynamic-workflow-agents'
    own two editions, read directly from their notebooks/artifacts."""

    def test_the_source_s28_toy_demo_genuinely_passes(self):
        # paid_before=35, paid_after=25, total=60 (the notebook's own worked numbers)
        self.assertTrue(resume_holds("cancelled", 35, 25, 60, repeat_paid=0, same_report=True))

    def test_the_source_claude_h8_run_correctly_fails_zero_evidence(self):
        # Claude edition's real exp_claims.json: "paid 0 + 0 = 56 calls; same report: True"
        # Nothing was genuinely exercised live on either side of the "crash" — a
        # fully-cached replay proves nothing about double payment, so this must
        # NOT be allowed to pass despite the outcome matching.
        self.assertFalse(resume_holds("cancelled", 0, 0, 56, repeat_paid=0, same_report=True))

    def test_the_source_qwen_h8_run_also_correctly_fails_zero_evidence(self):
        # Qwen edition's real exp_claims.json: "paid 0 + 1 = 20 calls; same report: True"
        self.assertFalse(resume_holds("cancelled", 0, 1, 20, repeat_paid=0, same_report=True))

    def test_a_genuine_split_that_sums_to_total_passes(self):
        self.assertTrue(resume_holds("cancelled", 12, 8, 20, repeat_paid=0, same_report=True))

    def test_a_double_charge_is_caught(self):
        # 30 paid before + 30 paid after = 60, but the uninterrupted total is only 50:
        # 10 calls were answered live twice.
        self.assertFalse(resume_holds("cancelled", 30, 30, 50, repeat_paid=0, same_report=True))

    def test_a_repeat_run_that_still_pays_fails(self):
        self.assertFalse(resume_holds("cancelled", 12, 8, 20, repeat_paid=3, same_report=True))

    def test_a_mismatched_report_fails_even_with_perfect_accounting(self):
        self.assertFalse(resume_holds("cancelled", 12, 8, 20, repeat_paid=0, same_report=False))

    def test_a_run_that_never_actually_crashed_fails(self):
        self.assertFalse(resume_holds("completed", 20, 0, 20, repeat_paid=0, same_report=True))


class TestAmendment(unittest.TestCase):
    """The real H5b scenario from FareedKhan-dev/memo-vs-rag: the sealed
    rule's own wording ("interval above 0 -> met") contradicts the claim
    it is meant to decide ("the Memory adds LESS to Sonnet"), corrected by
    a separate, separately-hashed erratum rather than by editing the seal."""

    def setUp(self):
        self.prereg = Preregistration(
            "memo-vs-rag",
            [{"id": "H5b", "claim": "the Memory adds less to Sonnet than to the main Executive"}],
        )

    def test_the_same_amendment_inputs_reproduce_the_same_hash(self):
        a = Amendment(self.prereg.sha256, "H5b", "sign flip", "below")
        b = Amendment(self.prereg.sha256, "H5b", "sign flip", "below")
        self.assertEqual(a.sha256, b.sha256)

    def test_verify_against_passes_when_the_preregistration_is_unchanged(self):
        amendment = Amendment(self.prereg.sha256, "H5b", "sign flip", "below")
        amendment.verify_against(self.prereg)  # must not raise

    def test_verify_against_raises_if_the_preregistration_drifted(self):
        pinned = self.prereg.sha256
        drifted = Preregistration(
            "memo-vs-rag",
            [{"id": "H5b", "claim": "the Memory adds less to Sonnet than to the main Executive, revised"}],
        )
        amendment = Amendment(pinned, "H5b", "sign flip", "below")
        with self.assertRaises(PreregistrationError):
            amendment.verify_against(drifted)

    def test_verify_against_raises_for_a_hypothesis_id_never_registered(self):
        amendment = Amendment(self.prereg.sha256, "H99", "no such hypothesis", "below")
        with self.assertRaises(PreregistrationError):
            amendment.verify_against(self.prereg)

    def test_reseal_keeps_the_old_hash_in_superseded_hashes(self):
        amendment = Amendment(self.prereg.sha256, "H5b", "written 18:13 UTC", "below")
        original_hash = amendment.sha256
        new_hash = amendment.reseal(reason="written 18:13 UTC (time corrected from 18:20)")
        self.assertNotEqual(original_hash, new_hash)
        self.assertEqual(amendment.sha256, new_hash)
        self.assertEqual(amendment.superseded_hashes, (original_hash,))

    def test_reseal_twice_keeps_both_old_hashes_in_order(self):
        amendment = Amendment(self.prereg.sha256, "H5b", "v1", "below")
        h1 = amendment.sha256
        h2 = amendment.reseal(reason="v2")
        amendment.reseal(reason="v3")
        self.assertEqual(amendment.superseded_hashes, (h1, h2))

    def test_decide_amended_supports_the_claim_when_the_interval_sits_below_zero(self):
        amendment = Amendment(self.prereg.sha256, "H5b", "sign flip", "below")
        v = decide_amended(self.prereg, amendment, "H5b", measured_interval_sign=-1, measured="-6.0 points")
        self.assertEqual(v["verdict"], "SUPPORTED")
        self.assertTrue(v["amended"])
        self.assertEqual(v["amendment_sha256"], amendment.sha256)

    def test_decide_amended_rejects_the_claim_when_the_interval_sits_above_zero(self):
        amendment = Amendment(self.prereg.sha256, "H5b", "sign flip", "below")
        v = decide_amended(self.prereg, amendment, "H5b", measured_interval_sign=1, measured="+4.0 points")
        self.assertEqual(v["verdict"], "NOT SUPPORTED")

    def test_decide_amended_reproduces_the_real_memo_vs_rag_h5b_result(self):
        # The real README states: "H5b ... unresolved: 0.0 points on the 100
        # swap questions" -- an interval spanning zero, reported rather than
        # forced into a verdict.
        amendment = Amendment(self.prereg.sha256, "H5b", "sign flip", "below")
        v = decide_amended(self.prereg, amendment, "H5b", measured_interval_sign=0, measured="0.0 points")
        self.assertEqual(v["verdict"], "REPORTED")

    def test_a_naive_unamended_reading_would_have_gotten_this_backwards(self):
        # Without the amendment, Preregistration.decide() has no notion of
        # "below" vs "above" at all -- it just takes a bare boolean. Reading
        # the SEALED TEXT literally ("interval above 0 -> met") and handing
        # that boolean straight to decide() reaches the opposite verdict from
        # decide_amended() on the identical measured interval, which is
        # exactly the mistake the real repo's erratum exists to prevent.
        naive_holds = True  # "interval above 0" literally read, for an interval that IS above 0
        naive_verdict = self.prereg.decide("H5b", naive_holds, "+4.0 points")
        amendment = Amendment(self.prereg.sha256, "H5b", "sign flip", "below")
        corrected_verdict = decide_amended(self.prereg, amendment, "H5b", measured_interval_sign=1, measured="+4.0 points")
        self.assertEqual(naive_verdict["verdict"], "SUPPORTED")
        self.assertEqual(corrected_verdict["verdict"], "NOT SUPPORTED")
        self.assertNotEqual(naive_verdict["verdict"], corrected_verdict["verdict"])

    def test_decide_amended_rejects_an_amendment_hypothesis_id_mismatch(self):
        amendment = Amendment(self.prereg.sha256, "H5b", "sign flip", "below")
        with self.assertRaises(PreregistrationError):
            decide_amended(self.prereg, amendment, "H1", measured_interval_sign=-1, measured="x")

    def test_decide_amended_rejects_an_unknown_corrected_rule(self):
        amendment = Amendment(self.prereg.sha256, "H5b", "sign flip", "sideways")
        with self.assertRaises(PreregistrationError):
            decide_amended(self.prereg, amendment, "H5b", measured_interval_sign=-1, measured="x")


if __name__ == "__main__":
    unittest.main()
