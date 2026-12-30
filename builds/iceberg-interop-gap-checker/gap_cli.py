#!/usr/bin/env python3
"""
CLI for iceberg_interop_gap_checker.py.

Usage:
    gap_cli.py stats --columns col_a,col_b,... [--property-override N] [--filter-columns col_x,col_y]
    gap_cli.py irc --inbound true|false|unknown --outbound true|false|unknown
                    [--vended-produced true|false] [--vended-consumed true|false]
    gap_cli.py spec --claimed-version v2|v3 --implemented feat1=true,feat2=false
                     [--check-write-path]
    gap_cli.py stats-from-metadata --metadata-file path/to/metadata.json
                     [--filter-columns col_x,col_y]
    gap_cli.py governance --source-exclusive true|false|unknown
                     --consumer-exclusive true|false|unknown
                     [--needs-fgac] [--single-engine-acceptable]
                     [--data-size small|large] [--write-frequency low|high]
                     [--untrusted-engine-count N]
                     [--scan-plan-sdk-confirmed true|false|unknown]
                     [--needs-enforcement-now] [--latency-budget-allows-redirection]
                     [--has-policy-tooling] [--needs-audit-grade-certainty]
"""

from __future__ import annotations

import argparse
import sys

from iceberg_interop_gap_checker import (
    COLUMN_STATS_PROPERTY_KEY,
    check_column_stats_coverage,
    check_irc_bidirectional_compliance,
    check_spec_feature_coverage,
)
from metadata_reader import MetadataParseError, check_column_stats_coverage_from_metadata_file
from governance_fgac_selector import FgacRequirements, evaluate_governance_mechanism


def _parse_tristate(value: str):
    v = value.strip().lower()
    if v in ("true", "yes", "1"):
        return True
    if v in ("false", "no", "0"):
        return False
    if v in ("unknown", "undocumented", "none", ""):
        return None
    raise ValueError(f"expected true/false/unknown, got {value!r}")


def _cmd_stats(args: argparse.Namespace) -> int:
    columns = [c for c in args.columns.split(",") if c]
    filter_columns = [c for c in args.filter_columns.split(",") if c] if args.filter_columns else None
    properties = {}
    if args.property_override is not None:
        properties[COLUMN_STATS_PROPERTY_KEY] = args.property_override

    report = check_column_stats_coverage(columns, properties, filter_columns=filter_columns)

    print(f"total_columns: {report.total_columns}")
    print(f"effective_limit: {report.effective_limit}")
    print(f"limit_explicitly_set: {report.limit_explicitly_set}")
    print(f"columns_without_stats ({len(report.columns_without_stats)}): {', '.join(report.columns_without_stats) or '(none)'}")
    if filter_columns is not None:
        print(f"at_risk_filter_columns: {', '.join(report.at_risk_filter_columns) or '(none)'}")
    return 1 if report.filter_columns_at_risk else 0


def _cmd_irc(args: argparse.Namespace) -> int:
    report = check_irc_bidirectional_compliance(
        inbound=_parse_tristate(args.inbound),
        outbound=_parse_tristate(args.outbound),
        vended_credentials_produced=_parse_tristate(args.vended_produced) if args.vended_produced else None,
        vended_credentials_consumed=_parse_tristate(args.vended_consumed) if args.vended_consumed else None,
    )
    print(f"verdict: {report.verdict.value}")
    print(f"gap_description: {report.gap_description}")
    if report.credential_vending_gap:
        print(f"credential_vending_gap: {report.credential_vending_gap}")
    return 0


def _cmd_spec(args: argparse.Namespace) -> int:
    implemented = {}
    if args.implemented:
        for pair in args.implemented.split(","):
            if not pair:
                continue
            key, _, value = pair.partition("=")
            implemented[key] = _parse_tristate(value)

    report = check_spec_feature_coverage(
        args.claimed_version,
        implemented,
        check_write_path=args.check_write_path,
    )

    print(f"claimed_version: {report.claimed_version}")
    for r in report.results:
        print(f"  {r.feature}: {r.verdict.value} (implemented={r.implemented})")
    print(f"full_coverage: {report.full_coverage}")
    if report.overstated_features:
        print(f"overstated_features: {', '.join(report.overstated_features)}")
    if report.not_documented_features:
        print(f"not_documented_features: {', '.join(report.not_documented_features)}")
    if report.strict_write_requirement_met is not None:
        print(f"strict_write_requirement_met: {report.strict_write_requirement_met}")

    if report.strict_write_requirement_met is False:
        return 1
    return 1 if report.overstated_features else 0


def _cmd_stats_from_metadata(args: argparse.Namespace) -> int:
    filter_columns = [c for c in args.filter_columns.split(",") if c] if args.filter_columns else None
    try:
        report = check_column_stats_coverage_from_metadata_file(
            args.metadata_file, filter_columns=filter_columns
        )
    except MetadataParseError as exc:
        print(f"error: {exc}")
        return 2

    print(f"total_columns: {report.total_columns}")
    print(f"effective_limit: {report.effective_limit}")
    print(f"limit_explicitly_set: {report.limit_explicitly_set}")
    print(f"columns_without_stats ({len(report.columns_without_stats)}): {', '.join(report.columns_without_stats) or '(none)'}")
    if filter_columns is not None:
        print(f"at_risk_filter_columns: {', '.join(report.at_risk_filter_columns) or '(none)'}")
    return 1 if report.filter_columns_at_risk else 0


def _cmd_governance(args: argparse.Namespace) -> int:
    fgac_requirements = FgacRequirements(
        single_engine_acceptable=args.single_engine_acceptable,
        data_size=args.data_size,
        write_frequency=args.write_frequency,
        untrusted_engine_count=args.untrusted_engine_count,
        scan_plan_api_support_confirmed=_parse_tristate(args.scan_plan_sdk_confirmed),
        needs_enforcement_now=args.needs_enforcement_now,
        latency_budget_allows_redirection=args.latency_budget_allows_redirection,
        has_existing_policy_tooling_investment=args.has_policy_tooling,
        needs_audit_grade_certainty=args.needs_audit_grade_certainty,
    )
    decision = evaluate_governance_mechanism(
        needs_row_or_column_policy=args.needs_fgac,
        exclusive_as_source_of_truth=_parse_tristate(args.source_exclusive),
        exclusive_as_consumer=_parse_tristate(args.consumer_exclusive),
        fgac_requirements=fgac_requirements,
    )

    cv = decision.credential_vending
    print(f"credential_vending.source_of_truth: {cv.source_of_truth_verdict.value}")
    print(f"credential_vending.consumer: {cv.consumer_verdict.value}")
    print(f"credential_vending.fully_compliant: {cv.fully_compliant}")
    print(f"credential_vending.any_confirmed_bypass: {cv.any_confirmed_bypass}")

    found_problem = cv.any_confirmed_bypass

    if decision.needs_row_or_column_policy:
        selection = decision.fgac_selection
        if selection.reject_short_circuited:
            print("fgac_selection: REJECT (single-engine access accepted -- the other approaches don't apply)")
        else:
            names = ", ".join(c.approach.value for c in selection.candidates) or "(none)"
            print(f"fgac_selection.candidates: {names}")
            print(f"fgac_selection.no_candidate_matched: {selection.no_candidate_matched}")
            found_problem = found_problem or selection.no_candidate_matched
    else:
        print("fgac_selection: not evaluated (no row/column policy needed)")

    return 1 if found_problem else 0


def _main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Iceberg multi-engine interoperability gap checks")
    sub = parser.add_subparsers(dest="command", required=True)

    stats = sub.add_parser("stats", help="check column-statistics coverage")
    stats.add_argument("--columns", required=True, help="comma-separated column names in schema order")
    stats.add_argument("--filter-columns", default=None, help="comma-separated columns you actually filter on")
    stats.add_argument("--property-override", type=int, default=None, help="explicit write.metadata.metrics.max-inferred-column-defaults value")
    stats.set_defaults(func=_cmd_stats)

    irc = sub.add_parser("irc", help="check IRC bidirectional compliance")
    irc.add_argument("--inbound", required=True, help="true/false/unknown")
    irc.add_argument("--outbound", required=True, help="true/false/unknown")
    irc.add_argument("--vended-produced", default=None, help="true/false")
    irc.add_argument("--vended-consumed", default=None, help="true/false")
    irc.set_defaults(func=_cmd_irc)

    spec = sub.add_parser("spec", help="check spec-version feature coverage")
    spec.add_argument("--claimed-version", required=True, choices=["v2", "v3"])
    spec.add_argument(
        "--implemented",
        default="",
        help="comma-separated feature=true/false pairs; omitted features read as not_documented",
    )
    spec.add_argument(
        "--check-write-path",
        action="store_true",
        help="also apply the book's strict row-lineage-for-v3-writes rule",
    )
    spec.set_defaults(func=_cmd_spec)

    stats_from_metadata = sub.add_parser(
        "stats-from-metadata", help="check column-statistics coverage from a real metadata.json file"
    )
    stats_from_metadata.add_argument("--metadata-file", required=True, help="path to a real Iceberg table metadata.json")
    stats_from_metadata.add_argument("--filter-columns", default=None, help="comma-separated columns you actually filter on")
    stats_from_metadata.set_defaults(func=_cmd_stats_from_metadata)

    governance = sub.add_parser(
        "governance", help="check credential-vending discipline and select a real FGAC approach"
    )
    governance.add_argument("--source-exclusive", required=True, help="true/false/unknown -- exclusive catalog-vended creds as source-of-truth")
    governance.add_argument("--consumer-exclusive", required=True, help="true/false/unknown -- exclusive catalog-vended creds as a consumer")
    governance.add_argument("--needs-fgac", action="store_true", help="row/column-level policies are actually needed (not just object-level access)")
    governance.add_argument("--single-engine-acceptable", action="store_true")
    governance.add_argument("--data-size", choices=["small", "large"], default="small")
    governance.add_argument("--write-frequency", choices=["low", "high"], default="low")
    governance.add_argument("--untrusted-engine-count", type=int, default=1)
    governance.add_argument("--scan-plan-sdk-confirmed", default="unknown", help="true/false/unknown")
    governance.add_argument("--needs-enforcement-now", action="store_true")
    governance.add_argument("--latency-budget-allows-redirection", action="store_true")
    governance.add_argument("--has-policy-tooling", action="store_true")
    governance.add_argument("--needs-audit-grade-certainty", action="store_true")
    governance.set_defaults(func=_cmd_governance)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
