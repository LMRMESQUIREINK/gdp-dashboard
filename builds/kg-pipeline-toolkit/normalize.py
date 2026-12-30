"""
Normalization and de-duplication, reimplementing code.ipynb's cell 38:
lowercase + strip every field, collapse internal whitespace runs in the
predicate, drop any triple left with an empty field, and de-duplicate on
the exact (subject, predicate, object) tuple while preserving first-seen
order.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Sequence, Set, Tuple

from triple_extraction import RawTriple


@dataclass(frozen=True)
class NormalizedTriple:
    subject: str
    predicate: str
    object: str
    source_chunk: object = "?"


@dataclass(frozen=True)
class NormalizationResult:
    triples: List[NormalizedTriple]
    original_count: int
    empty_removed_count: int
    duplicates_removed_count: int

    @property
    def final_count(self) -> int:
        return len(self.triples)


def normalize_and_dedup(raw_triples: Sequence[RawTriple]) -> NormalizationResult:
    original_count = len(raw_triples)
    seen: Set[Tuple[str, str, str]] = set()
    empty_removed = 0
    duplicates_removed = 0
    out: List[NormalizedTriple] = []

    for t in raw_triples:
        s = t.subject.strip().lower()
        p = re.sub(r"\s+", " ", t.predicate.strip().lower())
        o = t.object.strip().lower()

        if not (s and p and o):
            empty_removed += 1
            continue

        key = (s, p, o)
        if key in seen:
            duplicates_removed += 1
            continue

        seen.add(key)
        out.append(NormalizedTriple(subject=s, predicate=p, object=o, source_chunk=t.chunk))

    return NormalizationResult(
        triples=out,
        original_count=original_count,
        empty_removed_count=empty_removed,
        duplicates_removed_count=duplicates_removed,
    )
