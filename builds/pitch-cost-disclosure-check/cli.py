"""CLI for pitch_cost_check.py.

Usage:
    python3 cli.py <pitch_file> <setup_doc_file> <feature_keyword>
    python3 cli.py <pitch_file> <setup_doc_file> <feature_keyword> --json
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from pitch_cost_check import VERDICT_UNDISCLOSED, check_disclosure


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pitch_file", type=Path)
    parser.add_argument("setup_doc_file", type=Path)
    parser.add_argument("feature_keyword")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        pitch_text = args.pitch_file.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"could not read pitch file {args.pitch_file}: {exc}")
        sys.exit(2)
    try:
        setup_text = args.setup_doc_file.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"could not read setup doc file {args.setup_doc_file}: {exc}")
        sys.exit(2)

    result = check_disclosure(pitch_text, setup_text, args.feature_keyword)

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


if __name__ == "__main__":
    main()
