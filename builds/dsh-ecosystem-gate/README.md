# Gate: 12 Open-Source Tools in the DeepSeek Harness Ecosystem

A `ruthless-gate` audit of a pasted nocobase.com blog article, "12
Open-Source Tools in the DeepSeek Harness Ecosystem"
(`https://www.nocobase.com/blog/github-dsh-plugin-open-source-projects/`),
surveying 12 named open-source projects (NocoBase, DSH Go, DSH Desktop, Next
AI Draw.io, WeKnora, OpenViking, Hindsight, Last30Days, Ruflo, Archify, Open
Design, REA) framed as "projects worth exploring under GitHub's dsh-plugin
topic." Triggered by the standard DEEP/DEEPER/DEEPEREST/DEEPEREST-EST
trigger phrase, no other instruction attached.

The verdict page itself (`index.html` + `data.js` + `test.js`) is the
deliverable — per this project's established precedent for article-only gate
rounds (`wp-prompt-pack-gate`, `agentic-concepts-gate`, `solo-bot-business-gate`,
`restructure-ai-gate`, `rea-gate`), no separate companion Python/JS tool was
built this round.

## Coverage — read this before the verdict

- 21 embedded Medium images/screenshots across the article were never seen —
  the plain-text capture preserves only their "Press enter or click to view
  image in full size" click-to-expand captions. No finding rules on any
  visual content from this source.
- Exact CURRENT GitHub star counts could not be independently confirmed to
  the article's precise figure for 5 of the 12 repos (DSH Go, DSH Desktop,
  Next AI Draw.io, WeKnora, OpenViking) — live GitHub API access needs
  push-scoped credentials minted against each unrelated external repo, a
  disproportionate step this project has already declined for the same
  reason in an earlier round (`curriculum-link-auditor`). The other 7 were
  cross-checked against independently-dated secondary trackers.
- Only each repo's README and the specific files directly cited in a
  finding's evidence were read — not the full source trees (e.g. REA's
  6,900+ TypeScript files, NocoBase's 12,000+ files). No finding judges the
  quality or correctness of any code that was never opened.
- The real `github.com/topics/dsh-plugin` page itself could not be fetched
  directly (github.com page requests return 403 from this sandbox, distinct
  from `git clone`/`git ls-remote`, which work) — whether all 12 repos
  literally carry the `dsh-plugin` GitHub topic TAG was not confirmed; what
  was confirmed instead, by reading each repo's own files, is that all 12
  genuinely integrate with DeepSeek Harness in some real, specific way.

## Measured

- Source: 275 lines / 3,755 words / 28,043 chars, sha256
  `9d47351a7eac51036c9c84a64121334e5ab3eb8ed35b945775e201da6da89a9b`,
  fingerprint `a61a98896374dc68`.
- All 12 named GitHub repos (plus `deepseek-ai/deepseek-harness` itself)
  confirmed to exist via live `git ls-remote` — zero link rot — then cloned
  fresh with `git clone --depth 1` and read directly, not taken on the
  article's word.

## Findings — 17 total, 11 credit / 6 stop

Headline finding (DEEP, self-correction, RESOLVED): a first-pass,
README-only `grep` for "deepseek harness"/"dsh" found **zero** hits in
NocoBase's and REA's top-level `README.md` — the two most prominent entries
(the publisher's own product, and the single most famous tool on the list).
Reading the full repositories corrected this: NocoBase's real
`packages/libs/acp-bridge/src/catalog.ts` lists "DeepSeek Harness" as one of
21 named coding-agent backends, with two real shipped CHANGELOG entries about
it; REA's real `docs/getting-started/installation.md` has a dedicated
`### DeepSeek Harness` subsection plus a real `verify-deepseek-client.mjs`
test harness. Recorded as a RESOLVED correction rather than silently dropped,
per this project's own "correct yourself in public" discipline.

Second headline finding (DEEPER/DEEPEREST): DeepSeek Harness is one peer
among 20-26+ roughly equally-weighted competing coding-agent CLIs that nearly
every one of these 12 tools ALSO supports — measured directly from
NocoBase's own 21-row ACP catalog and Open Design's own README, which states
outright "The 26 coding-agent CLIs OpenDesign supports." Most of these tools'
large star counts were earned through their own broad, harness-agnostic
popularity, not demand for DeepSeek Harness specifically — a real seam in the
article's framing, which credits "DeepSeek...evolving, more developers
incorporating it" to the existence of these 12 well-starred projects.

Third finding, independently cross-confirmed twice: Archify's and Next AI
Draw.io's own READMEs both independently name the exact same developer-preview
version string, `@deepseek-ai/dsh@0.2.2-rc.5` — matching precisely what this
project's own earlier, unrelated round recorded directly from cloning
`deepseek-ai/deepseek-harness` itself. Three independent sources now converge
on one exact figure.

Fourth finding (DEEPEREST): REA's claimed "482k" stars sits below this
project's own previously-established growth trajectory for this exact
repo (462,000 on 2026-11-16 → 478,000 on 2026-11-25, ~12,444/week recomputed
directly from those two snapshots, per two earlier independent rounds).
Extrapolated to this round's check date (2026-12-14), that trajectory
predicts ~511,800 — the article's figure sits ~23,000-30,000 below that,
more consistent with a stale snapshot from shortly after Nov 25 than with
"today." Same understatement direction found in every prior round that
checked REA's star count.

Fifth finding (DEEPEREST-EST, self-referential publisher): NocoBase, the
article's own publisher, includes its own product as entry #1 — the same
self-referential-ranking pattern this project already documented across
multiple other NocoBase blog listicles (`/notes/nocobase-listicle-series-analysis.md`)
and built a detector for (`/builds/listicle-integrity-checker/`). Once
verified, NocoBase's own DSH connection is the **thinnest** of the 12 — one
named backend among 21 in a generic, multi-tool catalog file, not a
dedicated DSH-specific package/doc-section/install-flow like every other
entry has.

Sixth finding, a refuted hypothesis stated plainly rather than silently
dropped: the article's strict ascending star-count ordering is **not**
itself evidence of self-promotional queue-jumping — NocoBase's own 25,000
claimed stars genuinely is the smallest of all 12, so under the article's
own apparent ascending-by-stars convention it would land at position #1
anyway, on the numbers alone.

Credited directly: all 12 named repos are real (zero link rot); DSH Go and
DSH Desktop are honestly labeled third-party/community clients, not official
products; Ruflo's claimed plugin directory is real and substantive (skills/
agents/scripts/commands subfolders), not a stub; the article's specific
technical descriptions (OpenViking's L0/L1/L2 loading, Hindsight's
Retain/Recall/Reflect naming, Last30Days' multi-platform research, Ruflo's
specialized-agent orchestration) all match the real repos' own README
wording closely; and the article includes a real, self-aware caveat about
Last30Days specifically ("The popularity of community discussions is not a
direct measure of information accuracy...").

Business rules: all 3 marked `n/a` — this is a neutral survey of 12
third-party open-source projects, not a commercial offer from this
project's own operator.

## Verification

222/222 assertions pass (`node test.js`), including both planted-
counterexample proofs (swapping two star-count values correctly breaks the
ascending-order detector; artificially inflating NocoBase's figure correctly
breaks the "is the minimum" detector), a real Chromium render at 1280px and
375px with zero console errors and zero horizontal overflow, coverage
confirmed rendering above the verdict by real `getBoundingClientRect`
position, and the REA direction-arrow/NocoBase direction-arrow rendering in
visibly distinct colours (the "two zeros can mean opposite things" discipline
applied to this round's own star-count-direction column). Two real bugs
found and fixed during this build's own verification, not the source: the
first draft's REA growth-rate arithmetic mixed figures from two different
measurement windows (an earlier round's Nov 12→16 rate vs. this round's own
Nov 16→25 snapshots), caught by the suite's own recomputation disagreeing
with the stated figure — fixed by recomputing the rate from the two stored
snapshots directly rather than reusing a different window's rate; and the
star-count table's `.verdict-tag` CSS carried `white-space:nowrap`, which
overflowed the 375px viewport on the longest verdict label
("PLAUSIBLE_GIVEN_TRAJECTORY") — fixed by allowing it to wrap.

## Sources

- `source/article.txt` — the full pasted article text.
- `source/measurements.json` — every repo's commit hash, license, claimed
  star count, and recorded DSH-integration mechanism, plus the REA
  star-history recomputation and the self-referential-publisher cross-
  reference to this project's own prior round.
- This project's own prior rounds reused directly (not re-derived): REA's
  star-history trajectory (`rea-gate`, `rea-vibe-coding-guide` analysis,
  `stale-claims-recheck`), the self-referential-ranking pattern
  (`nocobase-listicle-series-analysis`, `listicle-integrity-checker`), and
  DeepSeek Harness's own real architecture (`deepseek-harness` analysis,
  `/builds/subagent-admission-pool/`).
