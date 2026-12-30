# Analysis: "An Architect's Guide to Multi-Engine Lakehouses: What's Solved and What Isn't"

**Source**: a bare PDF upload, no accompanying instruction (per this
project's standing convention, itself the instruction to run
`/analyze-and-ship`). 62 pages, 8.7MB.

## Measured, before reading for meaning

- `pdfinfo`: Title "An Architect's Guide to Multi-Engine Lakehouses: What's
  Solved and What Isn't"; Creator "Adobe InDesign 21.5 (Macintosh)";
  Producer "Adobe PDF Library 18.0"; CreationDate/ModDate both 2026-08-28
  17:44 UTC; 62 pages; page size 1920.24 x 1080 pts (a widescreen,
  slide-deck-style layout); no encryption; no custom author metadata.
- `sha256sum`: `b5b257f7f2f7a882780e9c13baabb2d756a624b21f1aa34a8ac5cb940094e4c5`.
- `pdftotext -layout`: 2,159 lines / 25,487 words / 271,729 chars.
- Four main sections, per the document's own table of contents: "The
  Lakehouse Promise: Closer, But Not Yet Fulfilled" (p.3), "Operationalizing
  Data Interoperability" (p.16), "Managing Business Logic Interoperability"
  (p.34), "Architecting for Governance Interoperability" (p.47).
- The document's own body text and closing page both identify the real
  author/publisher: Snowflake Inc. (NYSE: SNOW), authored by Jason Hughes
  (Principal Data Platform Architect) and Jim Lebonitte (Director, GTM
  Platform & Architecture). This is a vendor ebook, not an independent
  analysis — stated plainly rather than treated as neutral.
- A real, checked scope-honesty disclosure in the document's own footnote
  1: the interoperability challenges it describes are stated to be
  "inherent to the multi-engine pattern, not specific to Iceberg" and apply
  to Delta Lake/Hudi too, but "the concrete specs, proposals and workarounds
  in this book reference Iceberg and its ecosystem."

## What this document is

A technical deep-dive, not a sales pitch, into three named "interoperability
pillars" for a multi-engine lakehouse built on Apache Iceberg: data
interoperability (most mature), business logic interoperability (least
mature — "the hidden landmine"), governance interoperability (highest
stakes). Each chapter states what's solved, what has workarounds, and what's
genuinely unsolved, with named open proposals, PR numbers, and mailing-list
references throughout. Snowflake's own products (Horizon Catalog, Snowflake
Storage for Apache Iceberg) are presented as one option among several
real alternatives (AWS S3 Tables replication, engine-driven replication,
custom tooling) rather than the only path — a real, checkable difference
from a pure marketing document.

## Verified claims

- **Databricks acquired Tabular for "up to a reported nearly $2 billion"** —
  confirmed real and correctly hedged. The official figure (Ali Ghodsi,
  CNBC) is "over $1 billion"; Bloomberg separately reported the acquisition
  at "nearly $2 billion" even though Tabular's ARR was reportedly around $1
  million. The book attributes the higher figure to "a reported" number, not
  as settled fact — an accurate representation of genuinely conflicting real
  sources, not an inflated claim.
- **Apache Polaris graduated to an ASF Top-Level Project** — confirmed real
  via Polaris's own project blog and Snowflake's announcement, dated
  February 18, 2026 (27 +1 votes, zero objections). The book's own August
  2026 description ("now a Top-Level Project at the ASF") is accurate as of
  writing, six months after the real graduation date.
- **Apache Ossie (incubating), formerly Open Semantic Interchange (OSI)** —
  confirmed real: Snowflake's own OSI initiative was donated to the Apache
  Software Foundation and renamed Ossie around July 2026 (partly to avoid
  confusion with the OSI networking model and the Open Source Initiative).
  The book's claim of "50+ orgs in working group" and "vendor participation
  more than double in the past year" is consistent with independent
  coverage reporting the coalition growing from roughly 17 launch partners
  to more than 50 organizations.
- **`write.metadata.metrics.max-inferred-column-defaults` defaults to 100**
  — confirmed exactly against Apache Iceberg's own
  `docs/docs/configuration.md`, independent of the book's own claim. Columns
  beyond that position in a table's schema get no column-level statistics
  at all unless the property is explicitly raised.
- **Iceberg v3's one-way-door upgrade (no downgrade) and mandatory row
  lineage for v3+** — corroborated via independent secondary sources
  (Dremio's own docs state plainly that "once a table is upgraded to v3, it
  cannot be downgraded to v2"). The exact spec text wasn't directly quoted
  in the sources this check reached, so this rests on secondary
  corroboration from a credible vendor-docs source, not a verbatim
  primary-spec citation.
- **The "25 integration points → 10 with IRC" arithmetic (Figure 2)** —
  recomputed directly, no network needed: without a shared REST Catalog
  standard, every engine needs its own integration with every storage/
  catalog backend it touches (5 engines × 5 backends = 25 integration
  points); with IRC, each engine integrates once with the standard and each
  catalog implements the standard once (5 + 5 = 10). The arithmetic is
  exactly right as a multiplicative-vs-additive integration-surface
  illustration.

## One claim that could not be confirmed

The book states: "The Slack engineering team described in its Iceberg
Summit 2025 talk how a dev table receiving streaming writes every five
minutes for six months, without maintenance, accumulated 12.5 TB of
manifest files alone (pure metadata), and orphan file accumulation was 'more
prevalent than expected' across both batch and streaming workloads."

A real Slack talk at Iceberg Summit 2025 (Lawrence Weikum and Fenil Doshi,
"Adopting Apache Iceberg at Slack: Challenges, Lessons, and Best Practices")
is confirmed real via web search, and independent recaps (e.g. Tower's
summary) corroborate the general shape of the claim — Slack's Kafka
Connect-based ingestion suffered real orphan-file bloat from many writers
and frequent commits. But the specific "12.5 TB" figure couldn't be located
in any source reachable from this sandbox's web search (the session page
and talk slides/transcript weren't directly retrievable). Reported as
unconfirmed, not disputed — `source-is-silent` on the specific number, with
the general shape of the claim independently corroborated.

## Checked `/builds/` first

`grep -rli "iceberg\|lakehouse\|multi-engine\|interoperab" builds/ notes/`
turned up nothing relevant — every hit was an unrelated generic use of
"interoperability" inside other builds' unrelated text. This is a genuinely
new domain for this project.

## Built: `/builds/iceberg-interop-gap-checker/`

Two of the book's own named gaps are genuinely mechanical and checkable
from plain facts, with no live Iceberg cluster or network access needed:

1. **Column-statistics coverage** — given a table's schema column list (in
   declaration order) and its real properties dict, computes which columns
   fall beyond the effective `write.metadata.metrics.max-inferred-column-
   defaults` limit and would silently lose statistics, with special
   attention to the book's own specific, actionable framing: a *filter
   column* beyond position 100 is the real risk, not merely "the table has
   more than 100 columns."
2. **IRC bidirectional compliance** — given a `(inbound, outbound)`
   capability pair, each independently `True`/`False`/`None` (undocumented),
   computes a verdict that correctly distinguishes "confirmed unsupported"
   from "simply undocumented" — reproduced against all four of the book's
   own named real-world examples (Databricks Unity Catalog inbound-only, AWS
   Glue fully bidirectional, AWS S3 Tables inbound-confirmed-outbound-
   undocumented, Snowflake's own claimed full bidirectional support plus
   vended-credential production and consumption).

Full build write-up, scope decisions, and proof: `/builds/
iceberg-interop-gap-checker/README.md`. 36/36 tests pass on the real run,
including one real bug found and fixed in this round's own test assertion
(not the module) on the first run.

## Deliberately not built

- Real Iceberg `metadata.json`/manifest-file (Avro) parsing — a materially
  larger scope than either named gap calls for; both checks take
  already-extracted facts as input instead.
- The absolute-paths/cross-region-replication problem — real and concrete,
  but checking it for real needs either a real replicated bucket or binary
  manifest-file path rewriting.
- The five FGAC (fine-grained access control) approaches and the full
  business-logic-interoperability chapter (Iceberg Views/UDFs, Ossie,
  sqlglot, Substrait, stored procedures) — each a judgment-call architecture
  decision rather than a fact a deterministic checker could evaluate.

## Three suggested next moves

1. **Same-day — done.** Built `check_spec_feature_coverage(claimed_version,
   implemented_features, check_write_path=False)` in
   `/builds/iceberg-interop-gap-checker/iceberg_interop_gap_checker.py`,
   operationalizing the book's own v2/v3 feature-compliance warning ("not
   every vendor that claims v2 support... actually supports every feature
   in v2") by reusing the exact claimed-item-vs-authoritative-status shape
   already established by `/builds/self-pitch-fact-check/
   check_completeness_claims()`, rather than inventing a parallel
   mechanism. Checks each of the book's own named v2 (equality-delete read/
   write, `nan_value_counts`, `fixed(L)`, `uuid`) or v3 (VARIANT, deletion-
   vector read/write, row lineage, nanosecond timestamps, geography/
   geometry types) features against a real per-feature implementation dict,
   reporting `MATCHES_CLAIM`/`OVERSTATED`/`NOT_DOCUMENTED` per feature — the
   third state distinguishing "confirmed not implemented" from "the
   engine's own compliance matrix never addresses this feature at all,"
   the same three-state discipline already used for IRC's undocumented
   direction. Also operationalizes the book's one named strict rule: a
   `check_write_path=True` call applies row lineage as the single
   non-negotiable requirement for a legitimate v3 *write*-support claim,
   independent of whether every other v3 feature checks out. One real
   miscount caught and fixed before shipping: the book names 4 conceptual
   v2 gaps and 6 conceptual v3 additions, but it also explicitly
   distinguishes equality-delete read support from write support (and the
   same real distinction applies to deletion vectors) — so the real key
   counts are 5 and 7, not a bare 4 and 6; a first-draft test assertion
   miscounted this and was corrected, not the module. Added a `spec`
   subcommand to `gap_cli.py` and 22 new test assertions (58/58 total, up
   from 36) reproducing the book's own named gaps as fixtures. Full writeup
   in the build's own README.
2. **Within a week — done.** Built `metadata_reader.py` in
   `/builds/iceberg-interop-gap-checker/`: a pure-JSON reader (no Avro
   needed for the table-metadata file itself) extracting the real
   `schemas`/`current-schema-id`/`properties` fields from an actual Iceberg
   table metadata.json and feeding them straight into
   `check_column_stats_coverage()`. Field shapes were confirmed directly
   against Apache Iceberg's own `format/spec.md` (Appendix C "JSON
   serialization") before writing a line of code, rather than guessed from
   memory — including the real confirmation that
   `write.metadata.metrics.max-inferred-column-defaults` isn't in the
   format spec at all (it's a separate table-write property living in
   metadata.json's own flat `properties` dict, same as any other). Scoped
   deliberately to top-level schema fields only, stated plainly: real
   column-metrics indexing is by leaf field ID, and flattening nested
   struct/list/map columns would be a materially bigger reconstruction
   than this reader's one job. **One real bug found and fixed on the
   first test run**: a missing or unreadable metadata.json file raised a
   raw `FileNotFoundError`/`OSError` instead of the module's own
   `MetadataParseError` — caught by a CLI test expecting a clean error and
   no traceback, fixed by wrapping the file read so every failure mode
   raises the one typed error every caller already handles. Added a
   `stats-from-metadata` subcommand to `gap_cli.py` and 26 new test
   assertions (84/84 total across the whole build, up from 58). Full
   writeup in the build's own README.
3. **2-3 weeks (advanced) — done.** Built `governance_fgac_selector.py` in
   `/builds/iceberg-interop-gap-checker/`: (1)
   `check_credential_vending_discipline()`, operationalizing the book's
   own governance-chapter headline claim ("the catalog-vended, temporary
   scoped credential pattern... works well and is broadly supported") and
   its Chapter 1 pressure-test question (a real bidirectional check —
   exclusively catalog-vended, short-lived credentials, or a long-lived
   bypass, checked separately as source-of-truth and as consumer) with
   this build's existing three-state discipline (confirmed-exclusive /
   confirmed-bypass / undocumented); (2) `select_fgac_approaches()`, a
   real decision table over the book's own Figure 3/5 "Multi-Engine FGAC
   Approaches" table (Reject, Scan Plan API, Redirection, Organization-
   orchestrated materialization, FGAC policy replication, plus a sixth,
   "trusted engines," which the book states plainly isn't viable today),
   every Pros/Cons/Best-for string quoted verbatim from the real table
   text (pulled fresh from the original PDF, not reconstructed from this
   note's own earlier summary). The decision rules use the same `Rule`/
   condition-over-a-full-facts-dict shape as this project's existing
   `orchestration-decision-engine`, but deliberately depart from its
   first-match-wins semantics: the book states plainly that different
   approaches fit different situations, so the selector returns *every*
   matching approach rather than forcing one winner, with Reject kept as
   a separate short-circuiting gate (restricting access to one engine
   makes the other four approaches moot) and an honest `no_candidate_
   matched` state when nothing fits — never a fabricated recommendation.
   Deliberately built in this same build rather than bolted onto
   `/builds/security-trimmed-index/` or `/builds/policy-control-plane/`
   egress-gateway logic as originally suggested: both are real, but on a
   different axis (which rows a query may see; which network destination
   a call may reach) from which *governance architecture* to adopt for
   row/column policies — forcing the fit would have been strained, and
   staying in this build let the credential-vending check reuse this
   build's own existing three-state discipline more naturally. 60/60 new
   tests pass (144/144 total across the whole build, up from 84),
   including one fixture per row of the book's own table, a real multi-
   match case proving the selector doesn't force a single winner, an
   honest no-match case, and real CLI subprocess round trips through a new
   `gap_cli.py governance` subcommand. No bug found in this round's build.
   Full writeup in the build's own README.
