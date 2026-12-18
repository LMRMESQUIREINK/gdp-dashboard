"""
Tests for shot_classifier.py, a standalone reimplementation of
p10node/scene's src/engine/rig.ts camera-recognition mechanism.

Run: python3 test_shot_classifier.py
"""

import math
import os
import unittest

from shot_classifier import (
    SENSOR_H,
    SUBJECT_CHEST_HEIGHT,
    classify_angle,
    classify_lens,
    classify_size,
    dist_for,
    frame_height_at,
    lens_for,
    read,
    vfov,
)

FIXTURE_DIR = os.path.dirname(os.path.abspath(__file__))
REAL_TECHNIQUE_IDS_PATH = os.path.join(FIXTURE_DIR, "real_technique_ids.txt")


def load_real_technique_ids() -> set[str]:
    """The 158 real technique-id basenames copied directly from a clone of
    p10node/scene's src/content/en/techniques/ (not invented here)."""
    with open(REAL_TECHNIQUE_IDS_PATH, encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


class TestOpticsFormulas(unittest.TestCase):
    def test_vfov_50mm_hand_computed(self):
        # vfov(50) = 2 * atan(20.25 / 100) in degrees, computed independently
        # of the module to avoid testing the formula against itself.
        expected = 2 * math.degrees(math.atan(SENSOR_H / (2 * 50)))
        self.assertAlmostEqual(vfov(50), expected, places=9)
        # A 50mm "normal" lens on this 36x20.25mm (16:9) sensor has a vertical
        # field of view of about 23 degrees -- caught on the first real run:
        # the first draft of this test asserted a wrong plausibility bound
        # (10-15 degrees), not realizing the formula's own correct output is
        # ~22.9 degrees. The AlmostEqual check above already proves the
        # formula matches an independent hand computation; this bound was
        # simply wrong and is fixed to the real value, not loosened blindly.
        self.assertGreater(vfov(50), 20)
        self.assertLess(vfov(50), 26)

    def test_dist_for_and_frame_height_at_are_inverses(self):
        # distFor(h, lens) placed at that distance must read back frame height h.
        for h, lens in [(1.75, 35), (0.47, 85), (11.0, 14), (0.14, 200)]:
            d = dist_for(h, lens)
            self.assertAlmostEqual(frame_height_at(d, lens), h, places=9)

    def test_lens_for_and_frame_height_at_are_inverses(self):
        # lensFor(h, dist) at that distance must also read back frame height h.
        for h, dist in [(1.75, 3.0), (0.47, 1.0), (11.0, 8.0)]:
            lens = lens_for(h, dist)
            self.assertAlmostEqual(frame_height_at(dist, lens), h, places=9)

    def test_farther_subject_with_fixed_lens_gives_taller_frame(self):
        # Sanity check on direction, not just round-tripping. Caught on the
        # first real run: this test's own first draft asserted the opposite
        # direction (expecting a closer camera to read a TALLER real-world
        # frame height at a fixed focal length). That's backwards -- a fixed
        # lens magnifies by a fixed amount, so moving the camera farther away
        # covers MORE real-world metres in the same frame (a wide shot),
        # while moving closer covers fewer (a close-up). The ladder in
        # classify_size() already encodes this correctly (large frame_h ->
        # extreme-wide-shot, small frame_h -> extreme-close-up); the bug was
        # in this test's own assumption, not in frame_height_at() or the
        # ladder, and is fixed here rather than adjusting either of those.
        far = frame_height_at(dist_m=10, lens_mm=50)
        near = frame_height_at(dist_m=2, lens_mm=50)
        self.assertGreater(far, near)


class TestSizeLadderBoundaries(unittest.TestCase):
    """Every boundary in rig.ts's shot-size if/else chain, read verbatim:
    frameH > 11, 3.6, 1.75, 1.3, 1.02, 0.7, 0.47, 0.28, 0.14, else
    extreme-close-up. Each is a strict '>' so the boundary value itself
    belongs to the *lower* bucket."""

    CASES = [
        (11.0001, "extreme-wide-shot"),
        (11.0, "wide-shot"),  # exactly 11 is NOT > 11
        (3.6001, "wide-shot"),
        (3.6, "full-shot"),
        (1.7501, "full-shot"),
        (1.75, "medium-wide-shot"),
        (1.3001, "medium-wide-shot"),
        (1.3, "cowboy-shot"),
        (1.0201, "cowboy-shot"),
        (1.02, "medium-shot"),
        (0.7001, "medium-shot"),
        (0.7, "medium-close-up"),
        (0.4701, "medium-close-up"),
        (0.47, "close-up"),
        (0.2801, "close-up"),
        (0.28, "choker-shot"),
        (0.1401, "choker-shot"),
        (0.14, "extreme-close-up"),
        (0.0001, "extreme-close-up"),
    ]

    def test_each_boundary(self):
        for frame_h, expected in self.CASES:
            with self.subTest(frame_h=frame_h):
                self.assertEqual(classify_size(frame_h), expected)

    def test_thresholds_are_strictly_decreasing(self):
        # A structural guard: if a future edit to this ladder ever introduced
        # a gap or an out-of-order threshold, this fails even without a point
        # test sitting exactly on the broken boundary.
        thresholds = [11, 3.6, 1.75, 1.3, 1.02, 0.7, 0.47, 0.28, 0.14]
        self.assertEqual(thresholds, sorted(thresholds, reverse=True))
        self.assertEqual(len(thresholds), len(set(thresholds)))


class TestAngleLadderBoundaries(unittest.TestCase):
    """rig.ts's angle ladder mixes two signals (pitch, camera height) with a
    specific precedence: height-only aerial check first, then the two
    pitch-based overhead/high-angle checks, then a compound worms-eye check
    needing BOTH a steep upward pitch and a low camera (distinguishing it
    from a plain low-angle from a merely-not-low camera), then plain
    low-angle, then a pure height ladder for the remaining neutral-pitch
    cases."""

    def test_aerial_wins_regardless_of_pitch(self):
        self.assertEqual(classify_angle(pitch=0, cam_y=12.0001), "aerial-shot")
        self.assertEqual(classify_angle(pitch=80, cam_y=12.0001), "aerial-shot")
        self.assertEqual(classify_angle(pitch=-80, cam_y=12.0001), "aerial-shot")

    def test_overhead_vs_high_angle_boundary(self):
        self.assertEqual(classify_angle(pitch=-68.0001, cam_y=1.0), "overhead-shot")
        self.assertEqual(classify_angle(pitch=-68, cam_y=1.0), "high-angle")

    def test_high_angle_vs_eye_level_boundary(self):
        self.assertEqual(classify_angle(pitch=-14.0001, cam_y=1.0), "high-angle")
        # Exactly -14 is not < -14, so it falls through to the height ladder.
        self.assertEqual(classify_angle(pitch=-14, cam_y=1.0), "hip-level")

    def test_worms_eye_needs_both_steep_pitch_and_low_camera(self):
        self.assertEqual(classify_angle(pitch=55.0001, cam_y=0.4999), "worms-eye-view")
        # Steep pitch but camera not low enough -> falls to plain low-angle.
        self.assertEqual(classify_angle(pitch=55.0001, cam_y=0.5), "low-angle")
        # Camera low enough but pitch not steep enough -> falls to low-angle.
        self.assertEqual(classify_angle(pitch=55, cam_y=0.1), "low-angle")

    def test_low_angle_vs_height_ladder_boundary(self):
        self.assertEqual(classify_angle(pitch=14.0001, cam_y=1.0), "low-angle")
        # Exactly 14 is not > 14, falls through to the height ladder.
        self.assertEqual(classify_angle(pitch=14, cam_y=1.0), "hip-level")

    def test_height_ladder_boundaries_at_neutral_pitch(self):
        self.assertEqual(classify_angle(pitch=0, cam_y=0.2499), "ground-level")
        self.assertEqual(classify_angle(pitch=0, cam_y=0.25), "knee-level")
        self.assertEqual(classify_angle(pitch=0, cam_y=0.7199), "knee-level")
        self.assertEqual(classify_angle(pitch=0, cam_y=0.72), "hip-level")
        self.assertEqual(classify_angle(pitch=0, cam_y=1.1799), "hip-level")
        self.assertEqual(classify_angle(pitch=0, cam_y=1.18), "shoulder-level")
        self.assertEqual(classify_angle(pitch=0, cam_y=1.5199), "shoulder-level")
        self.assertEqual(classify_angle(pitch=0, cam_y=1.52), "eye-level")
        self.assertEqual(classify_angle(pitch=0, cam_y=5.0), "eye-level")


class TestLensLadderBoundaries(unittest.TestCase):
    CASES = [
        (13.9999, "fisheye-lens"),
        (14.0, "wide-angle-lens"),  # exactly 14 is NOT < 14
        (34.9999, "wide-angle-lens"),
        (35.0, "normal-lens"),  # exactly 35 is NOT < 35
        (69.9999, "normal-lens"),
        (70.0, "normal-lens"),  # exactly 70 is NOT > 70
        (70.0001, "telephoto-lens"),
    ]

    def test_each_boundary(self):
        for lens, expected in self.CASES:
            with self.subTest(lens=lens):
                self.assertEqual(classify_lens(lens), expected)


class TestDutchFlag(unittest.TestCase):
    def test_dutch_threshold(self):
        r = read(0, 1.3, 3, 0, 1.3, 0, lens_mm=50, roll_deg=7.0001)
        self.assertTrue(r.dutch)
        r2 = read(0, 1.3, 3, 0, 1.3, 0, lens_mm=50, roll_deg=7.0)
        self.assertFalse(r2.dutch)  # exactly 7 is not > 7
        r3 = read(0, 1.3, 3, 0, 1.3, 0, lens_mm=50, roll_deg=-7.0001)
        self.assertTrue(r3.dutch)  # abs() makes negative roll count too


class TestFullReadIntegration(unittest.TestCase):
    """read() wired end to end: a plausible camera placement produces the
    distance/frame-height/pitch combination that the ladders would expect,
    not just the three ladders tested in isolation."""

    def test_default_subject_eye_level_medium_shot(self):
        # Camera 2.2m back, at the subject's chest height, 50mm lens, level pitch.
        r = read(0, SUBJECT_CHEST_HEIGHT, 2.2, 0, SUBJECT_CHEST_HEIGHT, 0, lens_mm=50)
        self.assertAlmostEqual(r.dist, 2.2, places=6)
        self.assertAlmostEqual(r.pitch, 0.0, places=6)
        self.assertEqual(r.lens_class, "normal-lens")
        # frameH = 2.2 * 20.25 / 50 = 0.891, which lands in the 0.7 < h <= 1.02
        # bucket -- checked against the ladder function itself, not hardcoded,
        # since this test is about read() wiring distance/lens into frame_h
        # correctly, not about re-deriving the ladder's own boundaries.
        self.assertEqual(classify_size(r.frame_h), r.size)
        self.assertEqual(r.size, "medium-shot")

    def test_low_wide_angle_worms_eye_shot(self):
        # Camera near the ground, looking steeply up, wide lens.
        r = read(0, 0.3, 1.0, 0, 3.0, 0, lens_mm=24)
        self.assertEqual(r.angle, "worms-eye-view")
        self.assertEqual(r.lens_class, "wide-angle-lens")

    def test_aerial_telephoto_shot(self):
        r = read(0, 20.0, 50.0, 0, 1.3, 0, lens_mm=200)
        self.assertEqual(r.angle, "aerial-shot")
        self.assertEqual(r.lens_class, "telephoto-lens")


class TestOutcomesMatchRealTaxonomy(unittest.TestCase):
    """The one cross-check the source itself doesn't run anywhere: every
    string literal this classifier can return must name a real technique
    file in p10node/scene's own content tree, confirmed against the real,
    committed id list (real_technique_ids.txt, copied verbatim from a clone
    of the repo) rather than assumed. A clean result here is itself the
    finding: the classifier's literals have not drifted from the taxonomy."""

    def test_every_possible_size_outcome_is_a_real_technique(self):
        real_ids = load_real_technique_ids()
        possible_sizes = {
            classify_size(h)
            for h in [20, 11.0001, 11, 5, 3.6001, 3.6, 2, 1.7501, 1.75, 1.4,
                      1.3001, 1.3, 1.1, 1.0201, 1.02, 0.8, 0.7001, 0.7, 0.5,
                      0.4701, 0.47, 0.3, 0.2801, 0.28, 0.2, 0.1401, 0.14, 0.01]
        }
        self.assertEqual(len(possible_sizes), 10)
        for sid in possible_sizes:
            self.assertIn(sid, real_ids, f"{sid!r} is not a real technique id")

    def test_every_possible_angle_outcome_is_a_real_technique(self):
        real_ids = load_real_technique_ids()
        possible_angles = {
            classify_angle(pitch, cam_y)
            for pitch, cam_y in [
                (0, 13), (-69, 1), (-15, 1), (56, 0.4), (15, 1),
                (0, 0.2), (0, 0.5), (0, 1.0), (0, 1.4), (0, 2.0),
            ]
        }
        self.assertEqual(len(possible_angles), 10)
        for aid in possible_angles:
            self.assertIn(aid, real_ids, f"{aid!r} is not a real technique id")

    def test_every_possible_lens_outcome_is_a_real_technique(self):
        real_ids = load_real_technique_ids()
        possible_lenses = {classify_lens(lens) for lens in [10, 20, 50, 100]}
        self.assertEqual(len(possible_lenses), 4)
        for lid in possible_lenses:
            self.assertIn(lid, real_ids, f"{lid!r} is not a real technique id")

    def test_real_technique_id_count_matches_measured_repo(self):
        # Measured directly from the clone (find ... | wc -l), not assumed.
        self.assertEqual(len(load_real_technique_ids()), 158)


if __name__ == "__main__":
    unittest.main(verbosity=2)
