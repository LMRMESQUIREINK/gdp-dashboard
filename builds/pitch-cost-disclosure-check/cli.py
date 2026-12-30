"""CLI for pitch_cost_check.py.

Usage:
    python3 cli.py cost <pitch_file> <setup_doc_file> <feature_keyword> [--json]
    python3 cli.py limitation <pitch_file> <authoritative_file> <feature_keyword> [--json]
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from pitch_cost_check import (
    LIMITATION_DISCLOSED_NONE,
    LIMITATION_DISCLOSED_VAGUE,
    VERDICT_UNDISCLOSED,
    check_disclosure,
    check_limitation_disclosure,
)


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"could not read {path}: {exc}")
        sys.exit(2)


def _run_cost(args: argparse.Namespace) -> None:
    result = check_disclosure(_read(args.pitch_file), _read(args.doc_file), args.feature_keyword)

    if args.json:
        print(json.dumps(asdict(result) | {"is_contradiction": result.is_contradiction}, indent=2))
    else:
        print(f"feature: {result.feature}")
        print(f"verdict: {result.verdict}")
        if result.prerequisite_evidence:
            print("real paid prerequisite, in the setup doc:")
            for u in result.prerequisite_evidence:
                print(f"  - {u}")
        if result.pitch_evidence:
            print("how the pitch talks about this feature:")
            for u in result.pitch_evidence:
                print(f"  - {u}")
        if result.is_contradiction:
            print("\nCONTRADICTION: the pitch makes a blanket free-cost claim and never "
                  "discloses this feature's real paid prerequisite.")
            for u in result.free_claims:
                print(f"  free-cost claim: {u}")

    sys.exit(1 if result.verdict == VERDICT_UNDISCLOSED else 0)


def _run_limitation(args: argparse.Namespace) -> None:
    result = check_limitation_disclosure(_read(args.pitch_file), _read(args.doc_file), args.feature_keyword)

    if args.json:
        print(json.dumps(asdict(result), indent=2))
    else:
        print(f"feature: {result.feature}")
        print(f"verdict: {result.verdict}")
        if result.limitation_evidence:
            print("real limitation, in the authoritative source:")
            for u in result.limitation_evidence:
                print(f"  - {u}")
        if result.pitch_evidence:
            print("how the pitch talks about this feature:")
            for u in result.pitch_evidence:
                print(f"  - {u}")

    sys.exit(1 if result.verdict in (LIMITATION_DISCLOSED_NONE, LIMITATION_DISCLOSED_VAGUE) else 0)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="mode", required=True)

    cost = subparsers.add_parser("cost", help="paid-cost disclosure (original mechanism)")
    cost.add_argument("pitch_file", type=Path)
    cost.add_argument("doc_file", type=Path)
    cost.add_argument("feature_keyword")
    cost.add_argument("--json", action="store_true")

    limitation = subparsers.add_parser(
        "limitation", help="open-core/proprietary limitation disclosure (this round's addition)"
    )
    limitation.add_argument("pitch_file", type=Path)
    limitation.add_argument("doc_file", type=Path)
    limitation.add_argument("feature_keyword")
    limitation.add_argument("--json", action="store_true")

    args = parser.parse_args()
    if args.mode == "cost":
        _run_cost(args)
    else:
        _run_limitation(args)


if __name__ == "__main__":
    main()
