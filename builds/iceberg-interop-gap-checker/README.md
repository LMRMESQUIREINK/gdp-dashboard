# iceberg-interop-gap-checker

Two standalone, dependency-free checks for two of the real, mechanically
checkable gaps named in a 62-page Snowflake vendor ebook, "An Architect's
Guide to Multi-Engine Lakehouses: What's Solved and What Isn't" (Jason
Hughes / Jim Lebonitte, dated 2026-08-28). Full source analysis:
`/notes/multi-engine-lakehouse-analysis.md`.

## Why these two, and not the rest of the book

The book is dense with real, specific technical claims across four chapters
(storage/catalog interoperability, business-logic interoperability,
governance interoperability). Most of them are either pure guidance ("test
this in your own environment") or need live infrastructure this sandbox
doesn't have (a real multi-region S3 setup, a real multi-engine cluster, a
live IRC catalog). Two gaps stood out as genuinely mechanical and checkable
from plain facts a caller already has, with no network or live system
needed:

1. **Column-statistics coverage** — Iceberg's real
   `write.metadata.metrics.max-inferred-column-defaults` table property
   defaults to **100**, confirmed directly against Apache Iceberg's own
   `docs/docs/configuration.md` (not just taken from the book's own claim).
   Columns beyond that position in a table's schema get *no* min/max bounds,
   null counts, or value counts written into manifest metadata unless the
   property is explicitly raised — a silent, no-error query-performance gap
   the book calls "concrete and frequently overlooked." The book's own
   pragmatic guidance is specific: the real risk is a *filter column* sitting
   beyond position 100, not merely "the table has more than 100 columns."

2. **IRC bidirectional compliance** — "inbound" (an external engine connects
   *to* your catalog) and "outbound" (your catalog federates *out* to a
   remote catalog) are independent capabilities, and the book names concrete
   real vendors illustrating the gap: Databricks Unity Catalog supports
   inbound but not outbound; AWS supports both for Glue but only has
   *documented* inbound support for S3 Tables (outbound is undocumented, not
   confirmed unsupported — a real, important distinction); Snowflake claims
   full bidirectional support for both directions plus both producing and
   consuming vended credentials. A blanket "supports Iceberg REST Catalog
   APIs" marketing claim resolves neither axis.

## What was NOT built, and why

- **Real Iceberg metadata.json / manifest-file parsing.** Table metadata JSON
  is plain JSON and could be parsed directly, but manifest lists and manifest
  files are Avro (binary) — a materially larger scope than either named gap
  calls for. Both checks here take already-extracted facts (a column list, a
  properties dict, a capability dict) as input, matching this project's
  established "the caller supplies what it already knows, the module never
  guesses" discipline.
- **The absolute-paths / cross-region-replication problem.** Real and
  concrete, but checking it for real needs either a real replicated bucket or
  binary manifest parsing to rewrite paths — out of proportion to this round.
- **The five FGAC (fine-grained access control) approaches, governance audit
  logging, and the business-logic-portability chapter.** All real, all named
  with specific mechanisms, but each is a judgment-call architecture decision
  (which FGAC approach fits a given workload) rather than a fact a caller
  could feed into a deterministic checker.

## Verification

Before building anything, the book's most specific checkable claims were
verified directly, not taken on faith:

- **`write.metadata.metrics.max-inferred-column-defaults` defaults to 100** —
  confirmed exactly against Apache Iceberg's own `configuration.md`.
- **Databricks acquired Tabular for "up to a reported nearly $2 billion"** —
  the book's own careful hedge ("a reported") matches reality: the official
  figure (Ghodsi, CNBC) is "over $1 billion," while Bloomberg separately
  reported "nearly $2 billion" — both real, different sources, the book
  correctly attributes the higher figure to a report rather than stating it
  as fact.
- **Apache Polaris graduated to an ASF Top-Level Project** — confirmed real,
  dated February 18, 2026 (per Polaris's own blog and Snowflake's), six
  months before this book's own August 2026 publication date — the book's
  "now a Top-Level Project at the ASF" framing is accurate as of writing.
- **Apache Ossie (incubating), formerly Open Semantic Interchange (OSI)** —
  confirmed real: donated to the ASF and renamed around July 2026, with
  "50+ orgs in working group" matching independent coverage of "more than 50
  organizations" in the coalition.
- **Iceberg v3's one-way-door upgrade (no downgrade) and mandatory row
  lineage** — confirmed via independent secondary sources (Dremio's own
  docs: "Once a table is upgraded to v3, it cannot be downgraded to v2");
  the official spec excerpt available to this check didn't state the rule in
  those exact words, so this rests on secondary corroboration, not a direct
  primary-source quote.
- **One claim could not be confirmed**: the book's claim that a Slack
  engineering team's Iceberg Summit 2025 talk described a dev table
  accumulating "12.5 TB of manifest files alone" over six months of
  unmaintained streaming writes. A real Slack talk at Iceberg Summit 2025
  (Lawrence Weikum / Fenil Doshi, "Adopting Apache Iceberg at Slack:
  Challenges, Lessons, and Best Practices") is confirmed real, and
  independent recaps corroborate the general shape of the claim (manifest/
  orphan-file bloat from frequent Kafka Connect commits) — but the specific
  "12.5 TB" figure couldn't be located in any source this sandbox's web
  search reached. Reported as unconfirmed, not disputed.

## Proof

`test_iceberg_interop_gap_checker.py` — 36/36 assertions pass on the real
run, including:

- The real documented default (100) checked directly, not hardcoded as an
  assumption.
- A table with exactly 100 columns: no gap. A table with 150: exactly the 50
  columns past position 100 flagged, matching the book's own described
  mechanism precisely.
- The book's own specific, actionable framing — a *filter column* beyond the
  limit is flagged; a filter column safely within the covered range is never
  flagged, even on a wide table, proving this isn't a blanket "the table is
  wide" warning.
- Explicitly raising the property removes the gap for the columns it now
  covers; raising it insufficiently still correctly reports the remaining
  gap, rather than treating "the property was touched at all" as resolved.
- All four of the book's own named real-world IRC examples reproduced
  exactly: Databricks Unity Catalog → `INBOUND_ONLY`; AWS Glue →
  `FULL_BIDIRECTIONAL`; AWS S3 Tables →
  `INBOUND_CONFIRMED_OUTBOUND_UNDOCUMENTED` (distinct from Databricks'
  confirmed `INBOUND_ONLY` — the three-state distinction the module exists
  to preserve); Snowflake's own claim → `FULL_BIDIRECTIONAL`.
- The credential-vending axis checked independently of directional
  compliance: a platform can be fully bidirectional on IRC itself while
  still only producing, not consuming, vended credentials.
- No information given at all is reported as `BOTH_UNDOCUMENTED`, never
  silently upgraded to a confirmed `NEITHER` verdict.
- Real CLI subprocess round trips (`gap_cli.py stats`, `gap_cli.py irc`),
  including the same linter-style exit-code convention used elsewhere in
  this project (`mangling_check.py`): exit 1 when a named filter column is
  genuinely at risk, exit 0 otherwise.

**One real bug found and fixed on the first run, in this round's own test
assertion, not the module**: the first draft of the CLI subprocess test
expected a bare `returncode == 0` for a case where two named filter columns
genuinely were at risk — but `gap_cli.py stats` deliberately follows this
project's established linter-exit-code convention (nonzero when a real
problem is found), so the module's own correct behavior was being treated as
a failure. Fixed by asserting the correct exit code (1) for the at-risk case,
plus a new, paired clean-case test (exit 0 when no named filter column is at
risk) to confirm the nonzero code is a real finding and not a bare crash.

## Usage

```bash
python3 gap_cli.py stats --columns col_a,col_b,...,col_z --filter-columns col_z
python3 gap_cli.py irc --inbound true --outbound unknown --vended-produced true --vended-consumed false
```
