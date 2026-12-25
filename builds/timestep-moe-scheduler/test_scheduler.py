"""Tests for scheduler.py. Run with: python3 -m unittest test_scheduler -v"""
from __future__ import annotations

import unittest

from scheduler import (
    ExpertResidencyManager,
    RegimeSplit,
    TimestepMoERouter,
    TimestepMoEScheduler,
    UnknownRegimeError,
)

# The real Wan2.2 T2V-A14B config values, read directly from
# wan/configs/wan_t2v_A14B.py / shared_config.py.
REAL_NUM_TRAIN_TIMESTEPS = 1000
REAL_BOUNDARY_FRACTION_T2V = 0.875
REAL_BOUNDARY_FRACTION_I2V = 0.900
REAL_GUIDE_SCALE = RegimeSplit(low_noise=3.0, high_noise=4.0)


class TestRouterBoundarySemantics(unittest.TestCase):
    """The real comparison is `t.item() >= boundary` -> high_noise.
    Confirms the inclusive side is exactly reproduced, including at
    the exact boundary value itself."""

    def setUp(self):
        self.boundary = REAL_BOUNDARY_FRACTION_T2V * REAL_NUM_TRAIN_TIMESTEPS  # 875.0
        self.router = TimestepMoERouter(self.boundary)

    def test_above_boundary_is_high_noise(self):
        self.assertEqual(self.router.regime_for(999), "high_noise")

    def test_exactly_at_boundary_is_high_noise_inclusive(self):
        self.assertEqual(self.router.regime_for(875.0), "high_noise")

    def test_just_below_boundary_is_low_noise(self):
        self.assertEqual(self.router.regime_for(874.999), "low_noise")

    def test_t_zero_is_low_noise(self):
        self.assertEqual(self.router.regime_for(0), "low_noise")

    def test_different_model_family_boundary_shifts_the_split(self):
        # I2V-A14B's real boundary (0.900) is stricter than T2V's
        # (0.875) -- a timestep in between the two must route
        # differently depending on which real config is used.
        t2v_router = TimestepMoERouter(REAL_BOUNDARY_FRACTION_T2V * REAL_NUM_TRAIN_TIMESTEPS)
        i2v_router = TimestepMoERouter(REAL_BOUNDARY_FRACTION_I2V * REAL_NUM_TRAIN_TIMESTEPS)
        t = 890  # between 875 and 900
        self.assertEqual(t2v_router.regime_for(t), "high_noise")
        self.assertEqual(i2v_router.regime_for(t), "low_noise")


class TestGuideScaleSelectionLockstep(unittest.TestCase):
    """The guide-scale split and the expert split use the exact same
    `>=` comparison -- they can never land on opposite sides of the
    boundary for the same t. Verified against the real named tuple
    convention `(3.0, 4.0)  # low noise, high noise`."""

    def test_guide_scale_matches_regime_for_many_timesteps(self):
        router = TimestepMoERouter(REAL_BOUNDARY_FRACTION_T2V * REAL_NUM_TRAIN_TIMESTEPS)
        for t in [0, 1, 500, 874, 875, 876, 999, 1000]:
            regime = router.regime_for(t)
            scale = router.select(t, REAL_GUIDE_SCALE)
            if regime == "high_noise":
                self.assertEqual(scale, 4.0, msg=f"t={t}")
            else:
                self.assertEqual(scale, 3.0, msg=f"t={t}")


class TestExpertResidencyIdempotence(unittest.TestCase):
    """Only one expert is ever resident on the device at a time, and
    staying in the same regime across consecutive steps must cause
    ZERO redundant transfers -- matching the real code's own
    device-check-before-move guard, not a swap on every single call."""

    def test_only_one_expert_resident_at_a_time(self):
        mgr = ExpertResidencyManager()
        mgr.ensure_resident("high_noise")
        self.assertEqual(mgr.resident_experts(), {"high_noise"})
        mgr.ensure_resident("low_noise")
        self.assertEqual(mgr.resident_experts(), {"low_noise"})

    def test_staying_in_the_same_regime_causes_no_further_transfers(self):
        mgr = ExpertResidencyManager()
        mgr.ensure_resident("high_noise")
        count_after_first = mgr.transfer_count()
        for _ in range(20):
            mgr.ensure_resident("high_noise")
        self.assertEqual(mgr.transfer_count(), count_after_first)

    def test_a_real_monotonic_denoising_trajectory_causes_exactly_one_swap(self):
        """A real sampling loop's timesteps strictly DECREASE from
        high noise to low noise over the whole run -- so across an
        entire generation, the regime can cross the boundary at most
        ONCE. Proven directly against a realistic 40-step schedule
        (Wan2.2 T2V's own real default `sample_steps = 40`)."""
        router = TimestepMoERouter(REAL_BOUNDARY_FRACTION_T2V * REAL_NUM_TRAIN_TIMESTEPS)
        mgr = ExpertResidencyManager()
        timesteps = [1000 - i * (1000 / 40) for i in range(40)]  # strictly decreasing, 40 steps
        for t in timesteps:
            mgr.ensure_resident(router.regime_for(t))
        # Starting cold (both experts on host), the first step is one
        # transfer (nothing was resident to offload yet). The single
        # time the trajectory crosses the boundary is a full swap --
        # TWO transfers (the old expert off, the new one on), not one.
        # 1 (cold start) + 2 (the one crossing) = 3.
        self.assertEqual(mgr.transfer_count(), 3)

    def test_an_oscillating_adversarial_sequence_swaps_every_crossing_and_no_more(self):
        router = TimestepMoERouter(500)
        mgr = ExpertResidencyManager()
        timesteps = [600, 600, 400, 400, 600, 400]  # 3 real regime crossings after the cold start
        for t in timesteps:
            mgr.ensure_resident(router.regime_for(t))
        # 1 cold-start transfer + 2 transfers per crossing (3 crossings)
        # = 7 total -- never one transfer per call (6, which would
        # mean a crossing somehow costing only one side of the swap)
        # and never fewer than 2x the real crossing count.
        self.assertEqual(mgr.transfer_count(), 7)

    def test_unknown_regime_name_rejected_rather_than_silently_misrouted(self):
        mgr = ExpertResidencyManager()
        with self.assertRaises(UnknownRegimeError):
            mgr.ensure_resident("medium_noise")


class TestTimestepMoEScheduler(unittest.TestCase):
    """The combined object a real sampling loop would actually call."""

    def test_offload_enabled_moves_experts_and_keeps_only_one_resident(self):
        sched = TimestepMoEScheduler(boundary=REAL_BOUNDARY_FRACTION_T2V * REAL_NUM_TRAIN_TIMESTEPS)
        expert, scale = sched.step(999, REAL_GUIDE_SCALE)
        self.assertEqual(expert, "high_noise")
        self.assertEqual(scale, 4.0)
        self.assertEqual(sched.residency.resident_experts(), {"high_noise"})

        expert, scale = sched.step(10, REAL_GUIDE_SCALE)
        self.assertEqual(expert, "low_noise")
        self.assertEqual(scale, 3.0)
        self.assertEqual(sched.residency.resident_experts(), {"low_noise"})

    def test_offload_disabled_never_touches_residency(self):
        sched = TimestepMoEScheduler(
            boundary=REAL_BOUNDARY_FRACTION_T2V * REAL_NUM_TRAIN_TIMESTEPS, offload=False
        )
        sched.step(999, REAL_GUIDE_SCALE)
        sched.step(10, REAL_GUIDE_SCALE)
        self.assertEqual(sched.residency.transfer_count(), 0)

    def test_full_real_t2v_a14b_schedule_matches_expected_regime_sequence(self):
        """Reproduces the real T2V-A14B boundary (0.875) and guide
        scale (3.0, 4.0) against a realistic descending 40-step
        schedule, asserting the regime actually flips exactly once
        and lands on the correct side both before and after."""
        sched = TimestepMoEScheduler(boundary=0.875 * 1000)
        timesteps = [1000 - i * 25 for i in range(40)]  # 1000, 975, ..., 25
        regimes = [sched.step(t, REAL_GUIDE_SCALE)[0] for t in timesteps]
        self.assertEqual(regimes[0], "high_noise")
        self.assertEqual(regimes[-1], "low_noise")
        # Exactly one transition point in the whole sequence.
        transitions = sum(1 for a, b in zip(regimes, regimes[1:]) if a != b)
        self.assertEqual(transitions, 1)
        # 1 cold-start transfer + 2 for the one crossing = 3.
        self.assertEqual(sched.residency.transfer_count(), 3)


if __name__ == "__main__":
    unittest.main()
