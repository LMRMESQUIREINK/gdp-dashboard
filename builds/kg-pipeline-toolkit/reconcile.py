"""
The real addition beyond the source: a pipeline-summary reconciliation
check closing the exact gap this round's analysis found in the real
article text.

The article's own "Summary of Extraction" block prints numbers (45 total
triples, 3 duplicates removed, 42 final) explicitly commented
`# <--- Example total` / `# <--- Example: some duplicates found` in the
very same code block whose surrounding prose calls them "based on the
full notebook run" / "after processing all chunks (in a full run)" -- but
the real, committed code.ipynb only ever executed a single-chunk demo (its
own cell 34 comment: "step-by-step for the first chunk only for clarity in
this demo") and produced 18 triples, 0 duplicates, 18 final. Nobody ever
actually reconciled the "Example" summary numbers against real underlying
data, which is exactly the check this module adds.

`reconcile_summary()` never trusts a reported summary's own arithmetic or
its claim about an external triple list -- it recomputes both from
whatever real data it's handed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence

from graph_build import SimpleDiGraph
from normalize import NormalizedTriple


@dataclass(frozen=True)
class PipelineSummary:
    """A self-reported summary of one pipeline run -- exactly the shape of
    numbers a "Summary of Extraction" print block states about itself."""

    chunks_defined: int
    chunks_processed: int
    failed_chunks: int
    total_extracted: int
    empty_removed: int
    duplicates_removed: int
    final_count: int


@dataclass(frozen=True)
class ReconciliationReport:
    mismatches: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.mismatches


def reconcile_summary(
    summary: PipelineSummary,
    raw_triples_before_normalization: Optional[Sequence[object]] = None,
    normalized_triples: Optional[Sequence[NormalizedTriple]] = None,
    graph: Optional[SimpleDiGraph] = None,
) -> ReconciliationReport:
    """Cross-checks a self-reported summary's own arithmetic, and, wherever
    real underlying data is also supplied, cross-checks the summary against
    that data too -- never against itself alone. Every optional argument
    that's actually supplied gets checked; none is assumed correct."""
    mismatches: List[str] = []

    # 1. The summary's own internal arithmetic.
    expected_final = (
        summary.total_extracted - summary.empty_removed - summary.duplicates_removed
    )
    if summary.final_count != expected_final:
        mismatches.append(
            f"final_count ({summary.final_count}) != total_extracted "
            f"({summary.total_extracted}) - empty_removed ({summary.empty_removed}) "
            f"- duplicates_removed ({summary.duplicates_removed}) = {expected_final}"
        )

    if summary.chunks_processed > summary.chunks_defined:
        mismatches.append(
            f"chunks_processed ({summary.chunks_processed}) exceeds "
            f"chunks_defined ({summary.chunks_defined})"
        )

    if summary.chunks_processed + summary.failed_chunks > summary.chunks_defined:
        mismatches.append(
            f"chunks_processed ({summary.chunks_processed}) + failed_chunks "
            f"({summary.failed_chunks}) exceeds chunks_defined "
            f"({summary.chunks_defined})"
        )

    # 2. The summary's claim about the real, pre-normalization triple list.
    if raw_triples_before_normalization is not None:
        actual_total = len(raw_triples_before_normalization)
        if summary.total_extracted != actual_total:
            mismatches.append(
                f"total_extracted ({summary.total_extracted}) != the real "
                f"underlying triple list length ({actual_total})"
            )

    # 3. The summary's claim about the real, post-normalization triple list.
    if normalized_triples is not None:
        actual_final = len(normalized_triples)
        if summary.final_count != actual_final:
            mismatches.append(
                f"final_count ({summary.final_count}) != the real normalized "
                f"triple list length ({actual_final})"
            )

    # 4. The summary's claim against the real built graph. A DiGraph can
    # legitimately have fewer edges than final triples (same (subject,
    # object) pair overwritten by a later triple), but never more.
    if graph is not None:
        if graph.number_of_edges() > summary.final_count:
            mismatches.append(
                f"graph edge count ({graph.number_of_edges()}) exceeds "
                f"final_count ({summary.final_count}) -- impossible for a "
                f"graph built one edge per final triple"
            )

    return ReconciliationReport(mismatches=mismatches)
