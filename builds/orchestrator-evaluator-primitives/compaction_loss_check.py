"""Compaction-loss detection: does a compacted session state actually
preserve the information a future decision depends on?

From a pasted newsletter article, "Your AI Agent May Not Need Long
Context" (vijayasekhardeepak.com), covering NVIDIA's "You don't need
long context" (arXiv 2611.05306) -- see
/notes/you-dont-need-long-context-analysis.md, Addendum 1, for the full
round this extends from.

The article's own worked failure-mode example (section 6): an agent
tries three approaches to fix a database migration, all three fail for
different reasons. A naive compaction keeps only "Database migration is
failing." -- dropping every reason. The article's own stated lesson:
"a shorter state is useful only when it preserves the information
required for future decisions" -- without the reasons, a future
invocation can't tell it already ruled those three approaches out, and
is liable to repeat them.

This module makes that check mechanical: given the real failed-attempt
events a session actually recorded (from managed_session's own durable
event log -- nothing is ever lost there, per that build's own central
property) and the compacted text a harness is about to send to the
model in their place, flag any failed attempt whose REASON doesn't
substantially appear in the compacted text. This is a Required-
presence check, the same shape as this project's own checkGrounding.ts
/qualityBoundary.ts Required/Forbidden framework
(ai-agent-testing-framework), applied here to "what must be retained
on compaction" rather than "what must not be fabricated."

Deliberately narrow: this checks LEXICAL presence of each reason's own
significant words in the compacted text, not full semantic
equivalence -- the same honestly-stated limit this project's own
lexical-grounding checks state elsewhere (e.g. isGroundedField() in
ai-agent-testing-framework). A reason genuinely preserved but reworded
past recognition can still false-flag here; this is a cheap, real
signal, not a claim of semantic understanding.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_STOPWORDS = {
    "a", "an", "the", "is", "was", "are", "were", "to", "of", "in", "on",
    "for", "and", "or", "but", "because", "that", "this", "it", "its",
    "not", "did", "does", "do", "with", "as", "be", "been", "has", "have",
    "had", "failed", "fail", "fails", "failure", "attempt", "attempted",
}


def _significant_words(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 2}


@dataclass(frozen=True)
class FailedAttempt:
    action: str
    reason: str


@dataclass(frozen=True)
class LossFinding:
    attempt: FailedAttempt
    missing_words: frozenset


@dataclass(frozen=True)
class CompactionLossReport:
    findings: tuple

    @property
    def is_lossy(self) -> bool:
        return len(self.findings) > 0


def check_compaction_preserves_failure_reasons(
    failed_attempts: list,
    compacted_text: str,
    min_overlap_fraction: float = 0.5,
) -> CompactionLossReport:
    """Flags any failed attempt whose reason's significant words are
    mostly absent from the compacted text -- the exact failure mode the
    source article's own migration example describes: a compaction that
    keeps only "X is failing" and drops every "because Y" loses the one
    thing a future decision actually needs.

    `min_overlap_fraction` is the minimum fraction of a reason's own
    significant words that must appear somewhere in the compacted text
    for that reason to count as preserved -- not an exact-phrase match,
    since paraphrasing a reason is still preserving it; not a bare
    single-word match either, since one shared word alone (e.g. the
    repeated word "migration") is too weak a signal, per the lexical-
    grounding discipline this project applies elsewhere.
    """
    if not (0 < min_overlap_fraction <= 1):
        raise ValueError("min_overlap_fraction must be in (0, 1]")

    compacted_words = _significant_words(compacted_text)
    findings = []
    for attempt in failed_attempts:
        reason_words = _significant_words(attempt.reason)
        if not reason_words:
            continue  # nothing to check a bare/empty reason against
        present = reason_words & compacted_words
        overlap = len(present) / len(reason_words)
        if overlap < min_overlap_fraction:
            missing = reason_words - compacted_words
            findings.append(LossFinding(attempt=attempt, missing_words=frozenset(missing)))

    return CompactionLossReport(findings=tuple(findings))
