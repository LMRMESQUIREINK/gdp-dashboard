"""
Checks a claimed model name against what a codebase actually, measurably
uses -- rather than trusting a "we will be using the X model" line. Built
from a real finding: a pasted article's "Test Query and LLMs" section
names `TaylorAI/gte-tiny` as the embedding model used throughout, but a
direct grep of the real, linked repo's own 20 notebooks finds zero
occurrences of that name anywhere, while a different model
(`BAAI/bge-en-icl`) appears in every one of them (27 real occurrences).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence


@dataclass(frozen=True)
class ModelClaimResult:
    claimed_model: str
    claimed_model_occurrences: int
    file_count_with_claimed_model: int
    alternative_counts: Dict[str, int] = field(default_factory=dict)

    @property
    def claim_unsupported(self) -> bool:
        """The claimed model never appears anywhere in the codebase."""
        return self.claimed_model_occurrences == 0

    @property
    def dominant_alternative(self) -> "str | None":
        """The alternative name (if any was checked for) that actually
        appears most -- the model a reader would discover is really in
        use if the claim led them to grep for it and it came up empty."""
        if not self.alternative_counts:
            return None
        return max(self.alternative_counts, key=self.alternative_counts.get)


def check_claimed_model_usage(
    claimed_model: str,
    codebase_files: Dict[str, str],
    alternative_models: Sequence[str] = (),
) -> ModelClaimResult:
    """`codebase_files` maps a filename to its full text content -- the
    caller supplies the real files to check, never a path this module
    reaches out and reads itself, so it can be pointed at a notebook's
    JSON source, a plain .py file, or anything else with no change here."""
    claimed_count = 0
    files_with_claim = 0
    for content in codebase_files.values():
        occurrences = content.count(claimed_model)
        claimed_count += occurrences
        if occurrences > 0:
            files_with_claim += 1

    alt_counts: Dict[str, int] = {}
    for alt in alternative_models:
        alt_counts[alt] = sum(content.count(alt) for content in codebase_files.values())

    return ModelClaimResult(
        claimed_model=claimed_model,
        claimed_model_occurrences=claimed_count,
        file_count_with_claimed_model=files_with_claim,
        alternative_counts=alt_counts,
    )
