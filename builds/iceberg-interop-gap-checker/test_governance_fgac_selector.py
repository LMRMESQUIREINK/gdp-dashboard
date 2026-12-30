"""
Real-run test suite for governance_fgac_selector.py.

Every FGAC fixture below reproduces one row of the book's own Figure
3/5 "Multi-Engine FGAC Approaches" table directly -- see
governance_fgac_selector.py's module docstring for the exact quoted text
each rule is built from.
"""

import subprocess
import sys
from pathlib import Path

from governance_fgac_selector import (
    CREDENTIAL_VENDING_HEADLINE_CLAIM,
    TRUSTED_ENGINES_NOT_YET_VIABLE,
    CredentialVendingDirectionVerdict,
    FgacApproach,
    FgacRequirements,
    check_credential_vending_discipline,
    evaluate_governance_mechanism,
    select_fgac_approaches,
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


# ---------------------------------------------------------------------------
# check_credential_vending_discipline
# ---------------------------------------------------------------------------

check(
    "the book's own headline claim mentions the catalog-vended short-lived credential pattern",
    "catalog-vended" in CREDENTIAL_VENDING_HEADLINE_CLAIM and "short-lived" in CREDENTIAL_VENDING_HEADLINE_CLAIM,
)

# Both roles confirmed exclusive: fully compliant, no bypass anywhere.
_both_exclusive = check_credential_vending_discipline(True, True)
check(
    "both roles confirmed exclusive: source_of_truth_verdict is CONFIRMED_EXCLUSIVE",
    _both_exclusive.source_of_truth_verdict == CredentialVendingDirectionVerdict.CONFIRMED_EXCLUSIVE,
)
check(
    "both roles confirmed exclusive: consumer_verdict is CONFIRMED_EXCLUSIVE",
    _both_exclusive.consumer_verdict == CredentialVendingDirectionVerdict.CONFIRMED_EXCLUSIVE,
)
check("both roles confirmed exclusive: fully_compliant is True", _both_exclusive.fully_compliant is True)
check("both roles confirmed exclusive: any_confirmed_bypass is False", _both_exclusive.any_confirmed_bypass is False)

# A real-shaped bypass case: an engine that's trusted as the SOURCE of
# truth for a table (e.g. it writes directly with its own long-lived
# storage key, bypassing the catalog) but only ever reads other tables as
# a well-behaved consumer through vended tokens -- the exact asymmetry the
# book's Q1 asks for by name ("does that hold in both directions").
_source_bypasses = check_credential_vending_discipline(False, True)
check(
    "source-of-truth bypass, consumer exclusive: source_of_truth_verdict is CONFIRMED_BYPASS",
    _source_bypasses.source_of_truth_verdict == CredentialVendingDirectionVerdict.CONFIRMED_BYPASS,
)
check(
    "source-of-truth bypass, consumer exclusive: consumer_verdict is CONFIRMED_EXCLUSIVE",
    _source_bypasses.consumer_verdict == CredentialVendingDirectionVerdict.CONFIRMED_EXCLUSIVE,
)
check(
    "source-of-truth bypass, consumer exclusive: fully_compliant is False (one role bypassing is enough)",
    _source_bypasses.fully_compliant is False,
)
check(
    "source-of-truth bypass, consumer exclusive: any_confirmed_bypass is True",
    _source_bypasses.any_confirmed_bypass is True,
)
check(
    "source-of-truth bypass evidence names the exact risk the book's Q1 asks about",
    "bypass the catalog entirely" in _source_bypasses.source_of_truth_evidence,
)

# The opposite asymmetry: compliant as source of truth, but bypasses as a
# consumer of someone else's table -- confirming the check genuinely reads
# each direction independently rather than conflating them.
_consumer_bypasses = check_credential_vending_discipline(True, False)
check(
    "consumer bypass, source exclusive: source_of_truth_verdict is CONFIRMED_EXCLUSIVE",
    _consumer_bypasses.source_of_truth_verdict == CredentialVendingDirectionVerdict.CONFIRMED_EXCLUSIVE,
)
check(
    "consumer bypass, source exclusive: consumer_verdict is CONFIRMED_BYPASS",
    _consumer_bypasses.consumer_verdict == CredentialVendingDirectionVerdict.CONFIRMED_BYPASS,
)
check("consumer bypass, source exclusive: fully_compliant is False", _consumer_bypasses.fully_compliant is False)

# Undocumented in both roles: not a confirmed failure, matching the
# existing three-state discipline rather than defaulting to "bypassing."
_both_undocumented = check_credential_vending_discipline(None, None)
check(
    "both undocumented: source_of_truth_verdict is UNDOCUMENTED (not CONFIRMED_BYPASS)",
    _both_undocumented.source_of_truth_verdict == CredentialVendingDirectionVerdict.UNDOCUMENTED,
)
check(
    "both undocumented: consumer_verdict is UNDOCUMENTED",
    _both_undocumented.consumer_verdict == CredentialVendingDirectionVerdict.UNDOCUMENTED,
)
check("both undocumented: fully_compliant is False (never defaults to compliant)", _both_undocumented.fully_compliant is False)
check(
    "both undocumented: any_confirmed_bypass is False (undocumented is not the same as a confirmed bypass)",
    _both_undocumented.any_confirmed_bypass is False,
)
check(
    "undocumented evidence distinguishes itself from a confirmed failure",
    "not confirmed" in _both_undocumented.source_of_truth_evidence,
)


# ---------------------------------------------------------------------------
# select_fgac_approaches -- one fixture per row of the book's own table
# ---------------------------------------------------------------------------

# Row 1: Reject -- single_engine_acceptable short-circuits everything else,
# regardless of what the other fields say (set them to values that would
# otherwise match Redirection too, to prove Reject really does short-circuit).
_reject_req = FgacRequirements(
    single_engine_acceptable=True,
    needs_enforcement_now=True,
    latency_budget_allows_redirection=True,
)
_reject_report = select_fgac_approaches(_reject_req)
check("single_engine_acceptable=True: reject_short_circuited is True", _reject_report.reject_short_circuited is True)
check(
    "single_engine_acceptable=True: exactly one candidate, Reject",
    [c.approach for c in _reject_report.candidates] == [FgacApproach.REJECT],
)
check(
    "Reject's best_for quotes the book's own PII/regulated-data language",
    "PII" in _reject_report.candidates[0].best_for and "regulated data" in _reject_report.candidates[0].best_for,
)
check("no_candidate_matched is False when Reject short-circuited", _reject_report.no_candidate_matched is False)

# Row 2: Scan Plan API -- small data set, low write frequency, SDK confirmed.
_scan_plan_req = FgacRequirements(
    data_size="small",
    write_frequency="low",
    scan_plan_api_support_confirmed=True,
)
_scan_plan_report = select_fgac_approaches(_scan_plan_req)
check(
    "small/low-write/SDK-confirmed: Scan Plan API is a candidate",
    FgacApproach.SCAN_PLAN_API in [c.approach for c in _scan_plan_report.candidates],
)
check(
    "small/low-write/SDK-confirmed: not a Reject short-circuit",
    _scan_plan_report.reject_short_circuited is False,
)

# SDK confirmed FALSE (below v1.11.0) excludes Scan Plan API even though
# size/frequency still match -- the book's own "narrow today" cons line.
_scan_plan_no_sdk = FgacRequirements(
    data_size="small",
    write_frequency="low",
    scan_plan_api_support_confirmed=False,
)
check(
    "small/low-write but SDK confirmed FALSE: Scan Plan API is excluded",
    FgacApproach.SCAN_PLAN_API not in [c.approach for c in select_fgac_approaches(_scan_plan_no_sdk).candidates],
)

# SDK undocumented (None) also excludes it -- distinct reason, same
# exclusion, matching the book's own "verify both sides of that claim
# before you build a dependency on it."
_scan_plan_sdk_unknown = FgacRequirements(
    data_size="small",
    write_frequency="low",
    scan_plan_api_support_confirmed=None,
)
check(
    "small/low-write, SDK undocumented: Scan Plan API is excluded too (undocumented is not confirmed)",
    FgacApproach.SCAN_PLAN_API not in [c.approach for c in select_fgac_approaches(_scan_plan_sdk_unknown).candidates],
)

# A large data set with SDK confirmed should NOT match Scan Plan API --
# it's specifically for SMALLER data sets per the book's own table.
_scan_plan_large = FgacRequirements(
    data_size="large",
    write_frequency="low",
    scan_plan_api_support_confirmed=True,
)
check(
    "large data set, SDK confirmed: Scan Plan API still excluded (large doesn't match 'smaller data sets')",
    FgacApproach.SCAN_PLAN_API not in [c.approach for c in select_fgac_approaches(_scan_plan_large).candidates],
)

# Row 3: Redirection -- needs enforcement now and can absorb the latency.
_redirection_req = FgacRequirements(needs_enforcement_now=True, latency_budget_allows_redirection=True)
_redirection_report = select_fgac_approaches(_redirection_req)
check(
    "needs enforcement now + latency budget: Redirection is a candidate",
    FgacApproach.REDIRECTION in [c.approach for c in _redirection_report.candidates],
)
check(
    "Redirection's cons quotes the book's own chokepoint/failure-domain language",
    "chokepoint" in _redirection_report.candidates[
        [c.approach for c in _redirection_report.candidates].index(FgacApproach.REDIRECTION)
    ].cons,
)

# Needing enforcement now but WITHOUT latency budget excludes Redirection --
# both halves of the "Best for" condition must hold, not just one.
_redirection_no_latency_budget = FgacRequirements(needs_enforcement_now=True, latency_budget_allows_redirection=False)
check(
    "needs enforcement now but no latency budget: Redirection excluded",
    FgacApproach.REDIRECTION not in [c.approach for c in select_fgac_approaches(_redirection_no_latency_budget).candidates],
)

# Row 4: Organization-orchestrated materialization -- large data set with
# multiple untrusted engines.
_materialization_req = FgacRequirements(data_size="large", untrusted_engine_count=3)
check(
    "large data set + multiple untrusted engines: materialization is a candidate",
    FgacApproach.ORGANIZATION_ORCHESTRATED_MATERIALIZATION
    in [c.approach for c in select_fgac_approaches(_materialization_req).candidates],
)
# A single untrusted engine on a large data set should NOT trigger it on
# the engine-count branch alone (needs audit-grade certainty as the other
# real trigger named in the book's own Best-for text).
_materialization_single_engine = FgacRequirements(data_size="large", untrusted_engine_count=1)
check(
    "large data set + single untrusted engine, no audit-grade need: materialization excluded",
    FgacApproach.ORGANIZATION_ORCHESTRATED_MATERIALIZATION
    not in [c.approach for c in select_fgac_approaches(_materialization_single_engine).candidates],
)
# Audit-grade certainty alone is a separate, independently sufficient
# trigger per the book's own "or environments where you need audit-grade
# certainty" language -- even on a small data set.
_materialization_audit_grade = FgacRequirements(data_size="small", untrusted_engine_count=1, needs_audit_grade_certainty=True)
check(
    "audit-grade certainty alone (small data, one engine): materialization is still a candidate",
    FgacApproach.ORGANIZATION_ORCHESTRATED_MATERIALIZATION
    in [c.approach for c in select_fgac_approaches(_materialization_audit_grade).candidates],
)

# Row 5: FGAC policy replication -- existing Immuta/Collibra-class tooling.
_replication_req = FgacRequirements(has_existing_policy_tooling_investment=True)
_replication_report = select_fgac_approaches(_replication_req)
check(
    "existing policy-tooling investment: FGAC policy replication is a candidate",
    FgacApproach.FGAC_POLICY_REPLICATION in [c.approach for c in _replication_report.candidates],
)
check(
    "FGAC policy replication's best_for names Immuta/Collibra directly",
    "Immuta" in _replication_report.candidates[
        [c.approach for c in _replication_report.candidates].index(FgacApproach.FGAC_POLICY_REPLICATION)
    ].best_for,
)

# Multiple approaches can legitimately match at once -- the book's own
# text explicitly says different approaches fit different situations, so
# this module never forces a single winner. Construct facts that satisfy
# BOTH Scan Plan API and Redirection simultaneously.
_multi_match_req = FgacRequirements(
    data_size="small",
    write_frequency="low",
    scan_plan_api_support_confirmed=True,
    needs_enforcement_now=True,
    latency_budget_allows_redirection=True,
)
_multi_match_approaches = {c.approach for c in select_fgac_approaches(_multi_match_req).candidates}
check(
    "facts satisfying both Scan Plan API and Redirection's Best-for conditions: both returned, not just one",
    _multi_match_approaches == {FgacApproach.SCAN_PLAN_API, FgacApproach.REDIRECTION},
)

# The honest "nothing fits cleanly" case: no single-engine acceptance, no
# SDK confirmation, no urgency/latency budget, no tooling investment, no
# audit-grade need, on a small data set with one engine -- none of the
# four Best-for conditions are met, and the module must say so plainly
# rather than fabricating a recommendation.
_no_match_req = FgacRequirements(
    single_engine_acceptable=False,
    data_size="small",
    untrusted_engine_count=1,
    scan_plan_api_support_confirmed=None,
    needs_enforcement_now=False,
    latency_budget_allows_redirection=False,
    has_existing_policy_tooling_investment=False,
    needs_audit_grade_certainty=False,
)
_no_match_report = select_fgac_approaches(_no_match_req)
check("genuinely no match: candidates is empty", _no_match_report.candidates == [])
check("genuinely no match: no_candidate_matched is True", _no_match_report.no_candidate_matched is True)

# Trusted engines is NEVER returned as a real candidate, no matter what the
# facts say -- the book states plainly it doesn't work today yet.
_all_fixtures = [
    _reject_req, _scan_plan_req, _redirection_req, _materialization_req,
    _replication_req, _multi_match_req, _no_match_req,
]
check(
    "trusted engines never appears as a real candidate across every fixture tried",
    all(
        FgacApproach.TRUSTED_ENGINES not in [c.approach for c in select_fgac_approaches(req).candidates]
        for req in _all_fixtures
    ),
)
check(
    "TRUSTED_ENGINES_NOT_YET_VIABLE's own best_for states plainly it doesn't work today",
    "not something that works today" in TRUSTED_ENGINES_NOT_YET_VIABLE.best_for,
)


# ---------------------------------------------------------------------------
# evaluate_governance_mechanism -- the two mechanisms tied together
# ---------------------------------------------------------------------------

# No row/column policy needed at all: FGAC selection never runs, even
# though the book is clear object-level access (credential vending) is
# ALWAYS evaluated regardless.
_object_level_only = evaluate_governance_mechanism(
    needs_row_or_column_policy=False,
    exclusive_as_source_of_truth=True,
    exclusive_as_consumer=True,
)
check("object-level only: needs_row_or_column_policy is False", _object_level_only.needs_row_or_column_policy is False)
check("object-level only: fgac_selection is None (never runs)", _object_level_only.fgac_selection is None)
check(
    "object-level only: credential_vending is still evaluated and reports fully_compliant",
    _object_level_only.credential_vending.fully_compliant is True,
)

# Row/column policy needed: both mechanisms run, layered -- credential
# vending is NOT replaced by FGAC selection, matching the book's own
# "object-level access control is largely addressed... FGAC is a
# different story" framing.
_layered = evaluate_governance_mechanism(
    needs_row_or_column_policy=True,
    exclusive_as_source_of_truth=True,
    exclusive_as_consumer=False,
    fgac_requirements=FgacRequirements(has_existing_policy_tooling_investment=True),
)
check("layered case: needs_row_or_column_policy is True", _layered.needs_row_or_column_policy is True)
check("layered case: fgac_selection ran and is not None", _layered.fgac_selection is not None)
check(
    "layered case: FGAC policy replication selected from the supplied requirements",
    FgacApproach.FGAC_POLICY_REPLICATION in [c.approach for c in _layered.fgac_selection.candidates],
)
check(
    "layered case: credential_vending STILL reports the consumer-role bypass -- FGAC selection doesn't mask it",
    _layered.credential_vending.any_confirmed_bypass is True,
)

# Omitting fgac_requirements when a policy IS needed falls back to a plain
# FgacRequirements() rather than crashing -- defaults to no match rather
# than guessing a false positive.
_defaulted = evaluate_governance_mechanism(
    needs_row_or_column_policy=True,
    exclusive_as_source_of_truth=None,
    exclusive_as_consumer=None,
)
check(
    "fgac_requirements omitted but policy needed: fgac_selection still runs against plain defaults",
    _defaulted.fgac_selection is not None,
)
check(
    "fgac_requirements omitted, all-default facts: no_candidate_matched is True (honest default, not a false positive)",
    _defaulted.fgac_selection.no_candidate_matched is True,
)


# ---------------------------------------------------------------------------
# Real CLI subprocess round trips -- reproducing the four scenarios already
# verified by hand against the real `gap_cli.py governance` subcommand.
# ---------------------------------------------------------------------------

_cli = Path(__file__).resolve().parent / "gap_cli.py"


def _run_cli(args):
    return subprocess.run(
        [sys.executable, str(_cli), *args],
        capture_output=True,
        text=True,
    )


# Object-level only, fully compliant: clean exit.
_result_object_level = _run_cli(["governance", "--source-exclusive", "true", "--consumer-exclusive", "true"])
check("CLI (object-level only, compliant): exit 0", _result_object_level.returncode == 0)
check(
    "CLI (object-level only, compliant): reports fully_compliant True",
    "credential_vending.fully_compliant: True" in _result_object_level.stdout,
)
check(
    "CLI (object-level only, compliant): fgac_selection not evaluated",
    "fgac_selection: not evaluated" in _result_object_level.stdout,
)

# Needs FGAC, single-engine acceptable: Reject, still clean (no bypass, no unmatched gap).
_result_reject = _run_cli(
    [
        "governance", "--source-exclusive", "true", "--consumer-exclusive", "true",
        "--needs-fgac", "--single-engine-acceptable",
    ]
)
check("CLI (Reject short-circuit): exit 0", _result_reject.returncode == 0)
check("CLI (Reject short-circuit): reports REJECT", "fgac_selection: REJECT" in _result_reject.stdout)

# Needs FGAC, existing tooling, a real confirmed consumer-role bypass: a real finding, exit 1.
_result_bypass = _run_cli(
    [
        "governance", "--source-exclusive", "true", "--consumer-exclusive", "false",
        "--needs-fgac", "--has-policy-tooling",
    ]
)
check("CLI (confirmed bypass + policy tooling): exit 1 (a real finding)", _result_bypass.returncode == 1)
check(
    "CLI (confirmed bypass + policy tooling): reports fgac_policy_replication",
    "fgac_policy_replication" in _result_bypass.stdout,
)
check(
    "CLI (confirmed bypass + policy tooling): reports any_confirmed_bypass True",
    "credential_vending.any_confirmed_bypass: True" in _result_bypass.stdout,
)

# Needs FGAC, nothing documented and nothing matches: exit 1 (an honest gap).
_result_no_match = _run_cli(
    ["governance", "--source-exclusive", "unknown", "--consumer-exclusive", "unknown", "--needs-fgac"]
)
check("CLI (nothing matches): exit 1 (a real, honestly-reported gap)", _result_no_match.returncode == 1)
check(
    "CLI (nothing matches): reports no_candidate_matched True",
    "fgac_selection.no_candidate_matched: True" in _result_no_match.stdout,
)
check("CLI (nothing matches): clean error output, no traceback", "Traceback" not in _result_no_match.stderr)


print(f"\n{_passed} passed, {_failed} failed")
if _failed:
    raise SystemExit(1)
