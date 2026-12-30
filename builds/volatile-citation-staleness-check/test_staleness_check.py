"""
Real-run test suite for staleness_check.py, reproducing the two real
findings from this round's analysis of "I Reverse Engineered a $60K MRR
AI Startup with NotebookLM and Claude Code" (learnwithmeai.com), plus
discrimination controls proving the mechanism distinguishes drift
direction, snapshot disclosure, and ordinary fluctuation from a real
finding.
"""

from partial_capture_check import MetricClaim, check_metric_value_consistency
from staleness_check import (
    CurrentReading,
    StalenessVerdict,
    VolatileMetricClaim,
    check_staleness,
)

_passed = 0
_failed = 0


def check(label, condition):
    global _passed, _failed
    if condition:
        _passed += 1
    else:
        _failed += 1
        print(f"FAILED: {label}")


def raises(fn, exc_type):
    try:
        fn()
    except exc_type:
        return True
    except Exception:
        return False
    return False


# ---------------------------------------------------------------------------
# Real finding 1: the article's own title ($50K) vs. body text ($60K) --
# reproduced with the pre-existing, unmodified check_metric_value_consistency
# ---------------------------------------------------------------------------

title_vs_body = [
    MetricClaim(50_000, "article title, as indexed by search engines", "title"),
    MetricClaim(60_098, "article body, quoting the author's own TrustMRR screenshot", "body"),
]
result = check_metric_value_consistency(title_vs_body)
check(
    "the real title-vs-body MRR mismatch ($50K vs $60,098) is correctly flagged inconsistent",
    not result.consistent,
)
check("the inconsistency result records both of the real distinct values", result.distinct_values == (50_000.0, 60_098.0))

consistent_control = [
    MetricClaim(60_098, "article title", "title"),
    MetricClaim(60_098, "article body", "body"),
]
check(
    "a control where title and body genuinely agree is correctly NOT flagged",
    check_metric_value_consistency(consistent_control).consistent,
)


# ---------------------------------------------------------------------------
# Real finding 2: SEOBOT's TrustMRR-cited MRR, undated, drifted 56% by the
# time this analysis re-checked the live profile
# ---------------------------------------------------------------------------

seobot_claim = VolatileMetricClaim(
    metric_name="SEOBOT MRR",
    claimed_value=60_098,
    discloses_snapshot_date=False,
    source_description="article's own screenshot of SEOBOT's TrustMRR profile",
)
seobot_current = CurrentReading(
    value=26_319,
    checked_at="2026-12-22",
    source_description="trustmrr.com/startup/seobot, live re-check",
)
report = check_staleness(seobot_claim, seobot_current)
check("the real SEOBOT case is flagged DRIFTED_UNDATED", report.verdict == StalenessVerdict.DRIFTED_UNDATED)
check("the computed drift matches the real numbers (~-56.2%)", abs(report.drift_fraction - (-0.5622)) < 0.001)
check("the note states the real current value", "26,319" in report.note)
check("the note states the real claimed value", "60,098" in report.note)
check("the note explicitly says no snapshot date was disclosed", "no snapshot" in report.note or "no way to know" in report.note)

# Discrimination: the identical drift, but the claim discloses a snapshot
# date -- a real drift, but no longer a misleading undated one
disclosed_claim = VolatileMetricClaim(
    metric_name="SEOBOT MRR",
    claimed_value=60_098,
    discloses_snapshot_date=True,
    source_description="TrustMRR profile, captured June 2026",
)
disclosed_report = check_staleness(disclosed_claim, seobot_current)
check(
    "the identical drift with a disclosed snapshot date reads differently (DRIFTED_DISCLOSED, not DRIFTED_UNDATED)",
    disclosed_report.verdict == StalenessVerdict.DRIFTED_DISCLOSED,
)
check(
    "disclosed and undated verdicts for the same numbers are genuinely different outcomes",
    disclosed_report.verdict != report.verdict,
)

# Discrimination: ordinary fluctuation within tolerance is not a finding
steady_claim = VolatileMetricClaim("Some MRR", 50_000, discloses_snapshot_date=False)
steady_current = CurrentReading(52_000, "2026-12-22", "live re-check")
steady_report = check_staleness(steady_claim, steady_current)
check("a 4% change within the default 15% tolerance is CURRENT, not a finding", steady_report.verdict == StalenessVerdict.CURRENT)

# Discrimination: a current value HIGHER than claimed is a different,
# milder finding than a drop -- the claim understated rather than
# overstated the present reality
grown_claim = VolatileMetricClaim("Some MRR", 50_000, discloses_snapshot_date=False)
grown_current = CurrentReading(90_000, "2026-12-22", "live re-check")
grown_report = check_staleness(grown_claim, grown_current)
check("a value that grew well beyond claimed is IMPROVED_UNDATED, not DRIFTED_UNDATED", grown_report.verdict == StalenessVerdict.IMPROVED_UNDATED)
check("the grown-value drift fraction is positive", grown_report.drift_fraction > 0)

grown_disclosed_claim = VolatileMetricClaim("Some MRR", 50_000, discloses_snapshot_date=True)
grown_disclosed_report = check_staleness(grown_disclosed_claim, grown_current)
check(
    "a grown value with a disclosed snapshot date reads as CURRENT (an accurate historical figure)",
    grown_disclosed_report.verdict == StalenessVerdict.CURRENT,
)

# Discrimination: a current reading that couldn't be obtained at all is a
# genuinely different condition from one confirming no drift
unreachable = CurrentReading(None, "2026-12-22", "source unreachable")
na_report = check_staleness(seobot_claim, unreachable)
check("an unreachable current source is NOT_ASSESSABLE, never a false CURRENT", na_report.verdict == StalenessVerdict.NOT_ASSESSABLE)
check("NOT_ASSESSABLE carries no drift fraction", na_report.drift_fraction is None)

check(
    "a claimed value of zero is rejected rather than producing a nonsensical infinite drift",
    raises(lambda: check_staleness(VolatileMetricClaim("x", 0, False), CurrentReading(10, "d", "s")), ValueError),
)

# A custom, tighter tolerance changes the verdict for the same numbers.
# Uses a drop (not a rise), since growth and drops route through
# different branches above -- this specifically exercises the
# tolerance boundary on the DRIFTED_UNDATED side.
tight_claim = VolatileMetricClaim("Some MRR", 50_000, discloses_snapshot_date=False)
tight_current = CurrentReading(45_000, "2026-12-22", "live re-check")
check(
    "a 10% drop is CURRENT under the default 15% tolerance",
    check_staleness(tight_claim, tight_current).verdict == StalenessVerdict.CURRENT,
)
check(
    "the identical 10% drop is flagged under a tighter 5% tolerance",
    check_staleness(tight_claim, tight_current, tolerance=0.05).verdict == StalenessVerdict.DRIFTED_UNDATED,
)


print(f"\n{_passed} passed, {_failed} failed")
if _failed:
    raise SystemExit(1)
