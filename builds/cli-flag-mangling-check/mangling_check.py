"""Detect the "--flag became - flag" mangling pattern across code blocks.

Generalizes a real finding from "The Complete DevOps Learning Hub"
(devopslesson.com's own Medium index article, analyzed in /notes/
devops-learning-hub-analysis.md): the text as pasted into this session
shows a Dockerfile's `COPY --from=build` rendered as `COPY - from=build`,
its `HEALTHCHECK --interval=30s --timeout=3s` rendered as `HEALTHCHECK -
interval=30s - timeout=3s`, and a separate .gitlab-ci.yml's `trivy image
--exit-code 1 --severity HIGH,CRITICAL $IMAGE` rendered as `trivy image -
exit-code 1 - severity HIGH,CRITICAL $IMAGE` -- the identical "double
hyphen became space-hyphen-space" substitution, four times, across two
otherwise-unrelated code blocks and three unrelated commands.

Confirmed by actually parsing both the as-received and a corrected
version with real parsers (dockerfile-parse, pyyaml) rather than eyeballed:
as received, `COPY - from=build /app/dist ./dist` tokenizes as a COPY
instruction with literal source paths `-`, `from=build`, `/app/dist` --
never a `--from` flag at all.

One real typo in one command is not a finding worth building a detector
for. FOUR recurrences of the EXACT SAME substitution shape, across
multiple independent commands in more than one code block, is real
evidence of a systematic transcription/rendering artifact (most likely a
markdown "smart dash" autocorrect somewhere in the pipeline that turned
every literal `--` into an en dash or a spaced hyphen before the text
reached this session) rather than three unrelated authoring mistakes --
the same "a pattern recurring in a specific, checkable shape is a
finding; a single occurrence usually isn't" discipline this project
applies elsewhere (the listicle self-referential-ranking check requiring
more than a lone data point, the cross-surface count check only flagging
a *spread*, never a single claim in isolation).

This module never scans prose -- only code blocks the caller has already
identified as such (the same "the caller supplies what it already knows,
the module never guesses" discipline as `assessment.
AssessmentRequest.gate_declined_scopes` and `pitch_cost_disclosure_
check`'s caller-supplied feature keyword). Ordinary English prose uses
" - " as a plain dash constantly (this very article's own bullet
descriptions do it dozens of times: "the day-to-day commands... must
know cold" style phrasing) -- scanning running text for this shape would
manufacture false positives on every page. Restricting to code blocks
is what makes the signal real.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Sequence

# A plausible mangled long-flag name: a lowercase word of at least 3
# letters, optionally hyphenated (e.g. "from", "interval", "exit-code"),
# optionally followed by "=value" -- never a bare single letter (which
# could be a real short flag written with a stray space, e.g. "ls - l"
# is at least ambiguous, not a confident long-flag mangling) and never a
# pure number.
_MANGLED_FLAG = re.compile(
    r"(?<=\S)\s-\s([a-z][a-z0-9]{2,}(?:-[a-z0-9]+)*)(?:=\S+)?"
)


class Verdict(str, Enum):
    CLEAN = "CLEAN"
    ISOLATED_OCCURRENCE = "ISOLATED_OCCURRENCE"
    LIKELY_SYSTEMATIC_MANGLING = "LIKELY_SYSTEMATIC_MANGLING"


@dataclass(frozen=True)
class CodeBlock:
    """One code block the caller has already identified as code, not
    prose. `label` names it for reporting (e.g. a filename or a short
    description)."""

    label: str
    text: str


@dataclass(frozen=True)
class MangledOccurrence:
    block_label: str
    line: str
    matched_word: str


@dataclass(frozen=True)
class MangledFlagReport:
    verdict: Verdict
    occurrences: tuple
    blocks_affected: tuple
    explanation: str


def _find_occurrences(block: CodeBlock) -> list:
    found = []
    for line in block.text.splitlines():
        for m in _MANGLED_FLAG.finditer(line):
            found.append(
                MangledOccurrence(
                    block_label=block.label,
                    line=line.strip(),
                    matched_word=m.group(1),
                )
            )
    return found


def check_dash_mangling(
    code_blocks: Sequence[CodeBlock],
    min_occurrences_for_systematic: int = 3,
) -> MangledFlagReport:
    """Scan caller-supplied code blocks for the "--flag became - flag"
    shape and classify the result.

    - 0 occurrences anywhere -> CLEAN.
    - 1-2 occurrences, all inside a single block -> ISOLATED_OCCURRENCE.
      Could be one real typo (possibly repeated by copy/paste within the
      same block); not enough on its own to call it systematic.
    - >= `min_occurrences_for_systematic` occurrences, OR occurrences
      spread across 2+ different blocks -> LIKELY_SYSTEMATIC_MANGLING.
      The cross-block spread is treated as strong evidence on its own
      even below the raw count threshold, since two independently
      authored commands breaking the identical way is harder to explain
      as one person's typo than the same mistake repeated within one
      command.
    """
    all_occurrences: list = []
    blocks_with_hits: set = set()
    for block in code_blocks:
        hits = _find_occurrences(block)
        if hits:
            blocks_with_hits.add(block.label)
        all_occurrences.extend(hits)

    total = len(all_occurrences)
    spread_across_blocks = len(blocks_with_hits) >= 2

    if total == 0:
        return MangledFlagReport(
            verdict=Verdict.CLEAN,
            occurrences=(),
            blocks_affected=(),
            explanation="No instances of the space-hyphen-space long-flag "
            "shape found in any supplied code block.",
        )

    if total >= min_occurrences_for_systematic or spread_across_blocks:
        explanation = (
            f"{total} instance(s) of a long flag rendered as ' - word' "
            f"instead of '--word', across {len(blocks_with_hits)} "
            f"code block(s) ({sorted(blocks_with_hits)!r}) -- the "
            "identical substitution recurring across independent "
            "commands is strong evidence of a systematic transcription "
            "or rendering artifact, not an isolated typo. This is a "
            "finding about the TEXT AS RECEIVED; whether the original, "
            "live source renders the same way is a separate question "
            "this module does not answer."
        )
        return MangledFlagReport(
            verdict=Verdict.LIKELY_SYSTEMATIC_MANGLING,
            occurrences=tuple(all_occurrences),
            blocks_affected=tuple(sorted(blocks_with_hits)),
            explanation=explanation,
        )

    return MangledFlagReport(
        verdict=Verdict.ISOLATED_OCCURRENCE,
        occurrences=tuple(all_occurrences),
        blocks_affected=tuple(sorted(blocks_with_hits)),
        explanation=(
            f"{total} instance(s) found, confined to a single code block "
            "-- consistent with one real typo (possibly repeated within "
            "that one command), not yet enough to call systematic."
        ),
    )


def _main(argv=None) -> int:
    """CLI entry point so a ruthless-gate round (or any other caller)
    can run this check as a real command against a set of files, the
    same "run everything that is runnable" discipline the gate applies
    to every other checkable artifact, rather than hand-writing the
    CodeBlock plumbing inline each time.

    Each positional argument is a path to one code block as a plain
    text file; its path is used as the block's label. Exit code is 1
    on LIKELY_SYSTEMATIC_MANGLING, 0 otherwise -- so it can gate a
    script the way a linter does.
    """
    import argparse
    import json

    parser = argparse.ArgumentParser(
        description="Scan one or more code-block files for the "
        "'--flag became - flag' long-flag mangling pattern."
    )
    parser.add_argument(
        "files",
        nargs="+",
        help="Path(s) to code-block files. Each file's own path is used "
        "as its block label in the report.",
    )
    parser.add_argument(
        "--min-occurrences-for-systematic",
        type=int,
        default=3,
        help="Total occurrence count treated as systematic even when "
        "confined to one block (default: 3).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the report as JSON instead of plain text.",
    )
    args = parser.parse_args(argv)

    blocks = []
    for path in args.files:
        with open(path, "r", encoding="utf-8") as f:
            blocks.append(CodeBlock(label=path, text=f.read()))

    report = check_dash_mangling(
        blocks,
        min_occurrences_for_systematic=args.min_occurrences_for_systematic,
    )

    if args.json:
        print(
            json.dumps(
                {
                    "verdict": report.verdict.value,
                    "explanation": report.explanation,
                    "blocks_affected": list(report.blocks_affected),
                    "occurrences": [
                        {
                            "block_label": o.block_label,
                            "line": o.line,
                            "matched_word": o.matched_word,
                        }
                        for o in report.occurrences
                    ],
                },
                indent=2,
            )
        )
    else:
        print(f"Verdict: {report.verdict.value}")
        print(report.explanation)
        if report.occurrences:
            print("\nOccurrences:")
            for o in report.occurrences:
                print(
                    f"  [{o.block_label}] {o.line}  "
                    f"(matched: {o.matched_word!r})"
                )

    return 1 if report.verdict == Verdict.LIKELY_SYSTEMATIC_MANGLING else 0


if __name__ == "__main__":
    import sys as _sys

    raise SystemExit(_main(_sys.argv[1:]))
