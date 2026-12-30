"""
Real-run test suite for iceberg_interop_gap_checker.py.

Fixtures are drawn from the real, verified source material, not invented:
- The column-stats default (100) was independently confirmed against Apache
  Iceberg's own docs/docs/configuration.md, not just the book's own claim.
- The IRC bidirectional-compliance fixtures reproduce the book's own named,
  concrete real-world examples (Databricks Unity Catalog, AWS Glue, AWS S3
  Tables, Snowflake) verbatim from the pasted source text.
"""

import subprocess
import sys
from pathlib import Path

from iceberg_interop_gap_checker import (
    DEFAULT_MAX_INFERRED_COLUMN_DEFAULTS,
    KNOWN_SPEC_FEATURES,
    V3_STRICT_WRITE_REQUIREMENT,
    IrcComplianceVerdict,
    SpecFeatureVerdict,
    check_column_stats_coverage,
    check_irc_bidirectional_compliance,
    check_spec_feature_coverage,
)

_THIS_DIR = Path(__file__).resolve().parent

_passed = 0
_failed = 0


def check(label, condition):
    global _passed, _failed
    if condition:
        _passed += 1
    else:
        _failed += 1
        print(f"FAILED: {label}")


# ---------------------------------------------------------------------------
# check_column_stats_coverage
# ---------------------------------------------------------------------------

# The documented default itself, confirmed directly against Iceberg's own
# configuration.md rather than assumed from the book's claim alone.
check(
    "the real Iceberg default for max-inferred-column-defaults is 100",
    DEFAULT_MAX_INFERRED_COLUMN_DEFAULTS == 100,
)

# A table with exactly 100 columns and no explicit property set: no gap at all.
_cols_100 = [f"col_{i}" for i in range(100)]
_report = check_column_stats_coverage(_cols_100, {})
check("100 columns with no override: effective limit is the real default (100)", _report.effective_limit == 100)
check("100 columns, no override: nothing beyond the limit", _report.columns_without_stats == [])
check("100 columns, no override: limit_explicitly_set is False", _report.limit_explicitly_set is False)
check("100 columns, no override: any_columns_without_stats is False", _report.any_columns_without_stats is False)

# A table with 150 columns and no explicit override: exactly the gap the book
# describes -- columns beyond position 100 get no stats at all.
_cols_150 = [f"col_{i}" for i in range(150)]
_report = check_column_stats_coverage(_cols_150, {})
check("150 columns, no override: total_columns is 150", _report.total_columns == 150)
check(
    "150 columns, no override: exactly the 50 columns past position 100 lack stats",
    _report.columns_without_stats == _cols_150[100:] and len(_report.columns_without_stats) == 50,
)
check("150 columns, no override: any_columns_without_stats is True", _report.any_columns_without_stats is True)

# The book's own stated pragmatic guidance: a filter column beyond position
# 100 is the specific, actionable risk -- not merely "the table is wide."
_report = check_column_stats_coverage(
    _cols_150, {}, filter_columns=["col_5", "col_120", "col_149"]
)
check(
    "filter columns beyond the limit are flagged specifically",
    sorted(_report.at_risk_filter_columns) == ["col_120", "col_149"],
)
check("filter_columns_at_risk is True when any named filter column is beyond the limit", _report.filter_columns_at_risk is True)

# A filter column that is entirely within the covered range: no risk reported,
# even on a wide table -- proving this isn't a blanket "table is wide" flag.
_report = check_column_stats_coverage(_cols_150, {}, filter_columns=["col_5", "col_42"])
check(
    "a filter column within the covered range is never flagged, even on a 150-column table",
    _report.at_risk_filter_columns == [] and _report.filter_columns_at_risk is False,
)

# Explicitly raising the property removes the gap for the columns it now covers.
_report = check_column_stats_coverage(_cols_150, {"write.metadata.metrics.max-inferred-column-defaults": 150})
check("explicitly raised limit: effective_limit matches the override", _report.effective_limit == 150)
check("explicitly raised limit: no columns without stats once raised to cover all of them", _report.columns_without_stats == [])
check("explicitly raised limit: limit_explicitly_set is True", _report.limit_explicitly_set is True)

# Explicitly set but still too low: the gap persists, and is reported as such,
# rather than treated as "handled" merely because the property was touched.
_report = check_column_stats_coverage(_cols_150, {"write.metadata.metrics.max-inferred-column-defaults": 110}, filter_columns=["col_149"])
check(
    "explicitly set but still insufficient: gap for a filter column beyond the new limit still reported",
    _report.at_risk_filter_columns == ["col_149"],
)
check("explicitly set but still insufficient: limit_explicitly_set is still True", _report.limit_explicitly_set is True)

# A table below the limit: no gap regardless of whether the property is set.
_cols_30 = [f"col_{i}" for i in range(30)]
_report = check_column_stats_coverage(_cols_30, {}, filter_columns=["col_29"])
check(
    "a table with fewer columns than the limit has no gap at all",
    _report.columns_without_stats == [] and _report.at_risk_filter_columns == [],
)


# ---------------------------------------------------------------------------
# check_irc_bidirectional_compliance -- the book's own named real examples
# ---------------------------------------------------------------------------

# Databricks Unity Catalog: "supports inbound IRC... however doesn't support
# outbound IRC... and doesn't support writing to external Iceberg catalogs."
_report = check_irc_bidirectional_compliance(inbound=True, outbound=False)
check(
    "Databricks Unity Catalog (book's own example): verdict is INBOUND_ONLY",
    _report.verdict is IrcComplianceVerdict.INBOUND_ONLY,
)
check("INBOUND_ONLY carries a non-empty gap description", bool(_report.gap_description))

# AWS Glue: "AWS supports both inbound and outbound IRC for Glue."
_report = check_irc_bidirectional_compliance(inbound=True, outbound=True)
check("AWS Glue (book's own example): verdict is FULL_BIDIRECTIONAL", _report.verdict is IrcComplianceVerdict.FULL_BIDIRECTIONAL)

# AWS S3 Tables: "only has documented support for inbound IRC support for S3
# tables" -- outbound is UNDOCUMENTED, not confirmed unsupported. This is the
# precise three-state distinction the module exists to preserve.
_report = check_irc_bidirectional_compliance(inbound=True, outbound=None)
check(
    "AWS S3 Tables (book's own example): verdict distinguishes undocumented from confirmed-unsupported",
    _report.verdict is IrcComplianceVerdict.INBOUND_CONFIRMED_OUTBOUND_UNDOCUMENTED,
)
check(
    "AWS S3 Tables: verdict is NOT conflated with Databricks' confirmed INBOUND_ONLY",
    _report.verdict is not IrcComplianceVerdict.INBOUND_ONLY,
)

# Snowflake's own claim: "fully support bidirectional IRC -- inbound being
# where it acts as a server... and outbound being where it acts as a
# client... supporting full read and write for both directions," plus
# producing AND consuming vended credentials.
_report = check_irc_bidirectional_compliance(
    inbound=True, outbound=True,
    vended_credentials_produced=True, vended_credentials_consumed=True,
)
check("Snowflake's own claim: FULL_BIDIRECTIONAL", _report.verdict is IrcComplianceVerdict.FULL_BIDIRECTIONAL)
check("Snowflake's own claim: no credential-vending gap reported", _report.credential_vending_gap is None)

# The credential-vending axis is checked independently of direction: a
# platform can be fully bidirectional on IRC itself while still only
# producing, not consuming, vended credentials.
_report = check_irc_bidirectional_compliance(
    inbound=True, outbound=True,
    vended_credentials_produced=True, vended_credentials_consumed=False,
)
check(
    "full directional compliance does not mask a real credential-vending gap",
    _report.verdict is IrcComplianceVerdict.FULL_BIDIRECTIONAL and _report.credential_vending_gap is not None,
)
check("credential gap names the missing side (consuming)", "consuming" in _report.credential_vending_gap)

# Neither confirmed, neither refuted: the module refuses to overclaim a
# confirmed NEITHER verdict just because nothing was reported either way.
_report = check_irc_bidirectional_compliance(inbound=None, outbound=None)
check(
    "no information at all is reported as undocumented, never as a confirmed NEITHER",
    _report.verdict is IrcComplianceVerdict.BOTH_UNDOCUMENTED,
)
check("undocumented-both is distinct from confirmed-neither", _report.verdict is not IrcComplianceVerdict.NEITHER)

# A platform confirmed to support neither direction (e.g. a tool that has
# been directly tested and found to speak no REST Catalog API at all).
_report = check_irc_bidirectional_compliance(inbound=False, outbound=False)
check("confirmed unsupported both ways: verdict is NEITHER", _report.verdict is IrcComplianceVerdict.NEITHER)


# ---------------------------------------------------------------------------
# check_spec_feature_coverage -- the book's own v2/v3 feature-coverage warning
# ---------------------------------------------------------------------------

# The book names 4 conceptual v2 gaps (equality deletes, nan_value_counts,
# fixed(L), uuid) and 6 conceptual v3 additions (VARIANT, nanosecond
# timestamps, geography, geometry, deletion vectors, row lineage) -- but it
# also explicitly distinguishes equality-delete READ support from WRITE
# support ("some engines still don't support writing them, and some don't
# support reading them"), the same real distinction deletion vectors need
# (v3 adds them as "a more efficient mechanism for row-level deletes," with
# both directions implied). Splitting those two concepts into their own
# read/write keys is this module's own choice, not a miscount against the
# book's prose -- so the real key counts are 5 and 7, not a bare 4 and 6.
check(
    "KNOWN_SPEC_FEATURES has 5 v2 keys (4 named concepts, equality deletes split read/write)",
    len(KNOWN_SPEC_FEATURES["v2"]) == 5,
)
check(
    "KNOWN_SPEC_FEATURES has 7 v3 keys (6 named concepts, deletion vectors split read/write)",
    len(KNOWN_SPEC_FEATURES["v3"]) == 7,
)
check(
    "row_lineage is the strict write requirement",
    V3_STRICT_WRITE_REQUIREMENT == "row_lineage",
)

# An engine claiming v2 that genuinely implements all four named features:
# full coverage, matching the claim.
_v2_full = {f: True for f in KNOWN_SPEC_FEATURES["v2"]}
_report = check_spec_feature_coverage("v2", _v2_full)
check("full v2 implementation: full_coverage is True", _report.full_coverage is True)
check("full v2 implementation: no overstated features", _report.overstated_features == [])
check("full v2 implementation: no not_documented features", _report.not_documented_features == [])

# The book's own named gap: a vendor claims v2 but doesn't actually support
# equality deletes (read or write), nan_value_counts, or the fixed(L)/uuid
# types -- some real engines genuinely lack these per the book's own text.
_v2_partial = dict(_v2_full)
_v2_partial["equality_deletes_write"] = False
_v2_partial["nan_value_counts"] = False
_report = check_spec_feature_coverage("v2", _v2_partial)
check(
    "partial v2 implementation: full_coverage is False",
    _report.full_coverage is False,
)
check(
    "partial v2 implementation: exactly the two false features are overstated",
    sorted(_report.overstated_features) == sorted(["equality_deletes_write", "nan_value_counts"]),
)
check(
    "partial v2 implementation: the still-true features are MATCHES_CLAIM",
    all(
        r.verdict == SpecFeatureVerdict.MATCHES_CLAIM
        for r in _report.results
        if r.feature not in ("equality_deletes_write", "nan_value_counts")
    ),
)

# An engine's own compliance matrix that never addresses a feature at all,
# distinct from a confirmed gap -- the same three-state discipline already
# used for IRC's undocumented direction.
_v2_silent = {f: True for f in KNOWN_SPEC_FEATURES["v2"]}
del _v2_silent["uuid_type"]
_report = check_spec_feature_coverage("v2", _v2_silent)
check(
    "a feature never mentioned in the engine's own matrix reads NOT_DOCUMENTED, not OVERSTATED",
    _report.not_documented_features == ["uuid_type"] and _report.overstated_features == [],
)
check(
    "NOT_DOCUMENTED is distinct from full coverage",
    _report.full_coverage is False,
)

# The book's one named strict rule: a v3 WRITE-support claim is invalid
# without row lineage, regardless of every other v3 feature checking out.
_v3_no_row_lineage = {f: True for f in KNOWN_SPEC_FEATURES["v3"]}
_v3_no_row_lineage["row_lineage"] = False
_report = check_spec_feature_coverage("v3", _v3_no_row_lineage, check_write_path=True)
check(
    "v3 write claim without row lineage: strict_write_requirement_met is False",
    _report.strict_write_requirement_met is False,
)
check(
    "v3 write claim without row lineage: row_lineage is also reported as a plain overstated feature",
    _report.overstated_features == ["row_lineage"],
)

# The same v3 feature set, with row lineage genuinely implemented: the
# strict rule is satisfied, and nothing else is wrong.
_v3_full = {f: True for f in KNOWN_SPEC_FEATURES["v3"]}
_report = check_spec_feature_coverage("v3", _v3_full, check_write_path=True)
check(
    "v3 write claim with row lineage present: strict_write_requirement_met is True",
    _report.strict_write_requirement_met is True,
)
check("v3 write claim with row lineage present: full_coverage is True", _report.full_coverage is True)

# check_write_path defaults to off -- a plain v3 read-support claim (the
# book's own distinction) never evaluates the strict write rule at all.
_report = check_spec_feature_coverage("v3", _v3_no_row_lineage)
check(
    "without check_write_path, the strict rule is never evaluated (None, not False)",
    _report.strict_write_requirement_met is None,
)
check(
    "without check_write_path, row_lineage is still reported as a plain overstated feature",
    _report.overstated_features == ["row_lineage"],
)

# An unrecognized claimed_version is a caller error, not a silent no-op.
try:
    check_spec_feature_coverage("v1", {})
    check("an unrecognized claimed_version raises ValueError", False)
except ValueError:
    check("an unrecognized claimed_version raises ValueError", True)


# ---------------------------------------------------------------------------
# Real CLI subprocess round trip
# ---------------------------------------------------------------------------

_cli = _THIS_DIR / "gap_cli.py"


def _run_cli(args):
    return subprocess.run(
        [sys.executable, str(_cli), *args],
        capture_output=True,
        text=True,
    )


_result = _run_cli(
    [
        "stats",
        "--columns", ",".join(_cols_150),
        "--filter-columns", "col_120,col_149",
    ]
)
check(
    "real CLI subprocess (stats) exits 1 (linter convention) when a named filter column is at risk",
    _result.returncode == 1,
)
check("real CLI subprocess (stats) names col_120 and col_149 as at risk", "col_120" in _result.stdout and "col_149" in _result.stdout)

# The same CLI, but with no filter column actually at risk: a clean exit,
# proving the nonzero exit code above is a real finding, not a bare crash.
_result = _run_cli(
    [
        "stats",
        "--columns", ",".join(_cols_150),
        "--filter-columns", "col_5,col_42",
    ]
)
check(
    "real CLI subprocess (stats) exits 0 when no named filter column is at risk",
    _result.returncode == 0,
)

_result = _run_cli(["irc", "--inbound", "true", "--outbound", "false"])
check("real CLI subprocess (irc) exits 0", _result.returncode == 0)
check("real CLI subprocess (irc) reports INBOUND_ONLY", "inbound_only" in _result.stdout)

_result = _run_cli(["irc", "--inbound", "true", "--outbound", "unknown"])
check("real CLI subprocess (irc) with an undocumented direction exits 0", _result.returncode == 0)
check(
    "real CLI subprocess (irc) with undocumented outbound reports the three-state verdict",
    "inbound_confirmed_outbound_undocumented" in _result.stdout,
)

_result = _run_cli(
    [
        "spec",
        "--claimed-version", "v2",
        "--implemented", "equality_deletes_write=true,equality_deletes_read=true,nan_value_counts=true,fixed_l_type=true,uuid_type=true",
    ]
)
check("real CLI subprocess (spec, full v2 coverage) exits 0", _result.returncode == 0)
check("real CLI subprocess (spec, full v2 coverage) reports full_coverage: True", "full_coverage: True" in _result.stdout)

_result = _run_cli(
    [
        "spec",
        "--claimed-version", "v3",
        "--implemented", "row_lineage=false",
        "--check-write-path",
    ]
)
check(
    "real CLI subprocess (spec, v3 write claim missing row_lineage) exits 1",
    _result.returncode == 1,
)
check(
    "real CLI subprocess (spec, v3 write claim missing row_lineage) reports strict_write_requirement_met: False",
    "strict_write_requirement_met: False" in _result.stdout,
)


print(f"\n{_passed} passed, {_failed} failed")
if _failed:
    raise SystemExit(1)
