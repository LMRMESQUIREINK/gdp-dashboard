"""
Checks whether a claimed "our test query, and its true answer" actually
appears in a referenced validation dataset, rather than trusting the
article's own prose. Built from a real finding: a pasted article names one
specific query/answer pair as what's "used throughout the document," and
links to the real repo's `data/val.json` as the source of test queries --
but the real, committed `val.json` (10 entries) contains no entry
resembling the claimed query or answer anywhere, exact or close.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _word_overlap_ratio(a: str, b: str) -> float:
    words_a = set(_normalize(a).split())
    words_b = set(_normalize(b).split())
    if not words_a or not words_b:
        return 0.0
    return len(words_a & words_b) / len(words_a | words_b)


@dataclass(frozen=True)
class DatasetMatchResult:
    exact_match_index: Optional[int] = None
    best_fuzzy_index: Optional[int] = None
    best_fuzzy_ratio: float = 0.0
    checked_entries: int = 0

    @property
    def found(self) -> bool:
        return self.exact_match_index is not None

    def close_match(self, threshold: float = 0.5) -> bool:
        return self.best_fuzzy_ratio >= threshold


def check_claimed_query_in_dataset(
    claimed_query: str,
    dataset_entries: Sequence[Dict[str, str]],
    question_field: str = "question",
) -> DatasetMatchResult:
    """Checks a claimed query against every entry's `question_field`.
    Reports an exact (post-normalization) match if one exists, and
    separately the single closest fuzzy match by word-overlap ratio, so a
    "no exact match" result still shows how close the nearest real entry
    actually is rather than leaving that unmeasured."""
    normalized_claim = _normalize(claimed_query)
    exact_index = None
    best_index = None
    best_ratio = 0.0

    for i, entry in enumerate(dataset_entries):
        candidate = entry.get(question_field, "")
        if _normalize(candidate) == normalized_claim:
            exact_index = i
        ratio = _word_overlap_ratio(claimed_query, candidate)
        if ratio > best_ratio:
            best_ratio = ratio
            best_index = i

    return DatasetMatchResult(
        exact_match_index=exact_index,
        best_fuzzy_index=best_index,
        best_fuzzy_ratio=best_ratio,
        checked_entries=len(dataset_entries),
    )
