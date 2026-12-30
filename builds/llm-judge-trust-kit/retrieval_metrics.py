"""
Retrieval metrics (hit rate, recall, precision, reciprocal rank, nDCG),
independently reimplemented from `beefcake/retrieval_metrics.py` in
MarinaWyss/evaluating-ai-systems -- each function takes one question's
ranked list of retrieved section IDs plus the set (or graded dict, for
nDCG) a human labeled relevant, and scores that one question. Average
the per-question scores yourself across a real eval set -- these
functions deliberately don't do that aggregation, matching the source's
own one-question-at-a-time scope.

A section counts once, at its first position: when long sections are
split into smaller chunks, several retrieved chunks can map to the same
section -- `_dedup_keep_first_position()` mirrors the source's own
`dict.fromkeys()` trick for this.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Set


def _dedup_keep_first_position(retrieved: List[str]) -> List[str]:
    return list(dict.fromkeys(retrieved))


def hit_rate(retrieved: List[str], relevant: Set[str], k: int) -> float:
    """1.0 if at least one relevant section is in the top k, else 0.0."""
    return 1.0 if any(r in relevant for r in _dedup_keep_first_position(retrieved)[:k]) else 0.0


def recall(retrieved: List[str], relevant: Set[str], k: int) -> float:
    """Share of all the relevant sections that made the top k."""
    if not relevant:
        return 0.0
    top_k = set(_dedup_keep_first_position(retrieved)[:k])
    return len(top_k & relevant) / len(relevant)


def precision(retrieved: List[str], relevant: Set[str], k: int) -> float:
    """Share of the top k that are relevant. Fewer than k retrieved counts
    the missing slots as not relevant (the denominator is always k)."""
    if not k:
        return 0.0
    top_k = _dedup_keep_first_position(retrieved)[:k]
    return sum(1 for r in top_k if r in relevant) / k


def reciprocal_rank(retrieved: List[str], relevant: Set[str], k: Optional[int] = None) -> float:
    """1 / rank of the first relevant section (1.0 for first place, 0.5 for
    second, ...). 0.0 if none of the top k (or the whole list, if k is None)
    is relevant."""
    ranked = _dedup_keep_first_position(retrieved)
    window = ranked[:k] if k else ranked
    for rank, section_id in enumerate(window, start=1):
        if section_id in relevant:
            return 1.0 / rank
    return 0.0


def ndcg(retrieved: List[str], relevance: Dict[str, float], k: int) -> float:
    """Order-aware, graded-relevance nDCG, e.g. relevance =
    {"policies#returns": 2, "faq#warranty": 1}. 0.0 if the ideal ranking's
    discounted gain (idcg) is zero -- no relevant sections exist at all."""
    top_k = _dedup_keep_first_position(retrieved)[:k]
    dcg = sum(relevance.get(section_id, 0) / math.log2(i + 2) for i, section_id in enumerate(top_k))
    ideal_gains = sorted(relevance.values(), reverse=True)[:k]
    idcg = sum(gain / math.log2(i + 2) for i, gain in enumerate(ideal_gains))
    return dcg / idcg if idcg else 0.0
