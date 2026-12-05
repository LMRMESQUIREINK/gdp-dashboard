# Partial-capture count check

Generalizes finding `deepest-est-01` from
`/builds/restructure-ai-gate/` (the ReStructure AI RUTHLESS GATE round):
a headline count claim ("nine departments") read against a capture that
shows evidence of being partial (a visible scrollbar/fade at a
screenshot's own bottom edge) can be **neither confirmed nor refuted** —
finding fewer named items than claimed is not automatically a false
claim, and it depends entirely on whether the thing doing the counting
was known to be complete.

This is the second time this project has hit a screenshot/capture-
reliability issue of this general shape (the earlier
`/builds/prop-firm-dashboard/` full-page-screenshot stitching bug, where
bottom-of-page content bled into the top of every captured image) — a
related but distinct failure mode: that one was about a rendering
artifact corrupting *what the screenshot shows*; this one is about
*how much of the real subject the capture medium actually reached* before
declaring a count confirmed or not. `partial_capture_check.py` targets
the second, more general pattern directly, since it's the one with a
clean, reusable decision table behind it.

## The core mechanism

`check_count_claim(claimed_count, confirmed_count, capture)` applies one
rule table to a (claimed, confirmed) pair:

| confirmed vs. claimed | `capture.is_partial` | Verdict |
|---|---|---|
| confirmed > claimed | any | `OVERSHOOT` — an understatement in the claim, the less common direction, named explicitly rather than treated as overclaiming |
| confirmed == claimed | any | `CONFIRMED` — partial capture doesn't matter once the claim is already satisfied |
| confirmed < claimed | `True` (with a reason) | `CONSISTENT_BUT_UNCONFIRMED` — can't be ruled in or out |
| confirmed < claimed | `False` | `CONTRADICTED` — a real gap, since nothing was left uncaptured |
| confirmed < claimed | `None` (unestablished) | `NOT_ASSESSABLE` — genuinely unknown |

`CaptureEvidence(is_partial=True, reason=...)` requires a real, specific
reason — not just "might be more" — the same "every stop names a file:
line, a command, or a named outside source, never an opinion" discipline
the `ruthless-gate` skill applies to its own findings. This module never
guesses whether a capture is partial on its own; that judgment has to
come from whoever actually looked (a person reading a screenshot, a tool
that detected a truncated PDF page range). The caller supplies what it
already knows — the same discipline this project's `assessment.
AssessmentRequest.gate_declined_scopes` and `pitch_cost_disclosure_
check`'s caller-supplied feature keyword already apply elsewhere.

`check_item_list_claim()` is the same logic over a list of named items
instead of a bare count, so the result also states exactly which items
were (and weren't) confirmed — the shape the real ReStructure AI finding
actually took (six named department boxes, not just "6").

## Proven against the real case this was built from

`TestRealReStructureAICase` reproduces the exact real numbers: 9 claimed
departments, 6 confirmed by name (Marketing, Sales, Customer Success,
Operations, Finance, Risk & Legal), with the screenshot's own real
scroll-cutoff as the partial-capture reason — correctly
`CONSISTENT_BUT_UNCONFIRMED`, matching exactly how that round's own
ledger (`deepest-est-01`) scored it. A control test with the identical
numbers under a hypothetical affirmed-complete capture instead reaches
`CONTRADICTED`, proving the module discriminates by capture state, not
just by the arithmetic.

22/22 tests pass, including the central property this module generalizes
— the identical `(claimed, confirmed)` pair reaching three different
verdicts purely from what `capture` says, the same "two zeros on the
same page can mean opposite things" discipline the `ruthless-gate` skill
already applies to its own count-table direction flags — plus a full
CLI round-trip (real subprocess calls, not just function calls) with
clean, non-traceback error handling for a missing reason and a negative
count. No bug found in this build's own first draft, stated plainly
rather than manufactured.

## Deliberately not built

Automatic cutoff detection from a raw image or PDF (e.g. comparing a
screenshot's rendered height against the page's real scrollable height,
or checking a PDF's page-range metadata) — that's a different,
media-specific problem per capture type, and this module's whole point
is that the judgment call belongs to whoever actually looked, not to a
heuristic that might be wrong about what "partial" looks like for a
given medium.
