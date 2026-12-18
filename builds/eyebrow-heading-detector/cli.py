#!/usr/bin/env python3
"""CLI: node sloplint.mjs's gate 54, reimplemented. Usage:

    python3 cli.py <file.html> [more.html ...]

Exit code 1 if any file has a finding, 0 if all are clean.
"""
import sys

import eyebrow_detector as ed


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: cli.py <file.html> [more.html ...]", file=sys.stderr)
        return 2
    any_findings = False
    for path in argv:
        with open(path, encoding="utf-8") as f:
            src = f.read()
        findings = ed.check54(src)
        print(f"{path}: {len(findings)} finding(s)")
        for finding in findings:
            print(f"  line {finding.line}: eyebrow \"{finding.text}\" before <{finding.heading_tag}>")
        if findings:
            any_findings = True
    return 1 if any_findings else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
