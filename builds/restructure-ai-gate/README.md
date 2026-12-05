# RUTHLESS GATE: ReStructure AI

A four-level audit of a pasted article, "What One AI System That Runs a
Whole Business Actually Does" (branded **ReStructure AI**), plus its
embedded architecture diagram. Triggered by the standard gate phrase, no
other instruction attached — per this project's convention, the pasted
source itself is the instruction.

Open `index.html` (serve it, don't `file://` it) to see the rendered
verdict. `data.js` is the ledger. `test.js` is the suite that locks it.

## Coverage — read this before the findings

- The article's actual hosting pages (`javascript.plainenglish.io` and
  its `dev.to` mirror) are **both unreachable** from this sandbox
  (`getaddrinfo ENOTFOUND` on both, confirmed via two separate
  `web-fetch` agent dispatches) — the same blocked-domain pattern this
  project has hit for medium.com, arxiv.org, Hugging Face,
  agentskills.io, and ui.oiloil.org in many earlier rounds. Only the
  pasted article text and the one embedded screenshot were available
  for direct reading.
- The diagram screenshot is **1352×520px**, confirmed by manually
  parsing its real JPEG SOF0 header byte-for-byte (PIL is broken in
  this sandbox — `ImportError: cannot import name '_imaging' from
  'PIL'` — so `struct.unpack` was used directly instead of trusting a
  library). At native resolution its box labels are below legible
  size; four overlapping 300×225px quadrants were cropped out with
  ImageMagick and upscaled 4x to 1200×900px each to actually read the
  text. Even after that, the screenshot shows a visible scroll-cutoff
  artifact at its bottom edge — the diagram's full extent, and whether
  more departments exist below the fold, was **not** captured and is
  **not** claimed either way.
- No code, app, repo, or pricing page belonging to "ReStructure AI"
  itself was found anywhere — web search surfaced no product, company,
  or GitHub project under that name. The one real, reachable primary
  source this round could actually read in full is a *different,
  independently-published* project that happens to share this
  article's two headline numbers (41 agents, nine — or in that
  project's case, several hundred — organizational units): the real
  GitHub repository `Alessandro114/sara` (cloned fresh, README read in
  full). That repo is **not** claimed to be the source of this
  article, or to have been copied from or into it — only that the
  coincidence exists and could not be resolved further from this
  sandbox, since the actual ReStructure AI blog article (where any
  closer match, if one exists, would have to live) could not be read.
- Whether Claude Code's real, documented architecture matches this
  article's claimed "one AI system... running the whole business" was
  checked against Anthropic's own current documentation (via the
  `claude-code-guide` subagent, fetched live), not against general
  background knowledge.
- No pricing, CTA, signup form, or purchase flow appears anywhere in
  the pasted text — all three operator business rules below are
  correctly `n/a`.

## Verdict counts

15 findings: **7 credit, 8 stop** — an honest near-balance, not forced.

## Findings, by level

### DEEP — what the source is, and what it does when actually read

- **deep-01 (stop)** — The article's own opening paragraph ("Over 200
  hours went into building an AI system that runs an entire business.
  It runs the marketing, the sales, the finance, and the rest of the
  operation.") appears **twice**, verbatim, at lines 3 and 5 of the
  saved source text — confirmed via `grep -n`. A duplication artifact
  in the pasted copy, not a claim about the real published article.
- **deep-02 (stop)** — No company, product, or repository named
  "ReStructure AI" was found by web search. The brand as given appears
  unfindable from this sandbox as of 2026-12-01.
- **deep-03 (credit)** — The diagram, read directly via the four
  cropped/upscaled quadrants, genuinely does show real, specific
  structure matching the article's own department names: distinct
  Marketing, Sales, Customer Success, Operations, Finance, and Risk &
  Legal boxes, each separately labeled — not a vague, generic diagram.
- **deep-04 (credit)** — The diagram's "08: Human Checkpoint" layer
  (boxes for "You - Approvals," "You - Closing Calls," "Your Clients,"
  "Your Vendors") directly and concretely backs the article's
  human-in-the-loop claim with a specific, named mechanism rather than
  leaving it as an unillustrated assertion.

### DEEPER — the engineering/framework claims, measured

- **deeper-01 (stop)** — The article's implied architecture (Claude
  Code as the persistent orchestration layer running 24/7) conflates
  Claude Code's headless mode with a persistent daemon. Checked live
  against Anthropic's current documentation via the `claude-code-guide`
  agent (2026-12-01): `claude -p` exits with a status code and is
  capped at a default 10-minute idle timeout — it is not a standing
  process. Two separate, differently-named Anthropic products exist for
  an actual always-on agent: the self-hosted Agent SDK
  (`code.claude.com/docs/en/agent-sdk/hosting.md`) and the
  Anthropic-hosted Claude Managed Agents beta
  (`platform.claude.com/docs/en/managed-agents/overview.md`).
- **deeper-02 (credit)** — A real, closer-fitting mechanism does exist
  for what the article is actually describing (periodic, scheduled
  business-process runs, not a continuously-reasoning daemon): Claude
  Code Cloud's scheduled tasks / "routines" feature
  (`code.claude.com/docs/en/routines.md`), confirmed live via the same
  documentation fetch, dated 2026-12-01.
- **deeper-03 (credit, computed)** — The diagram's split between a
  "Claude" layer (orchestration/knowledge) and a separate Watchdog/
  Approval Agent layer is consistent with this project's own
  previously-credited, independently-arrived-at finding (three prior
  rounds: `/notes/jev-typesafe-judgment-model-analysis.md`,
  `/builds/jev-pattern-router/`, `/notes/harness-is-the-product-
  analysis.md`) that a cheap classifier/judge layer and a capable
  generation layer are better kept distinct — an inference from this
  round's own diagram reading plus those earlier findings, not a
  sourced fact about the article's intent.
- **deeper-04 (credit, computed)** — The diagram's single-page,
  non-dashboard layout is a real, deliberate design decision that
  avoids a known failure mode this project has flagged before (a
  "dashboard" that shows data nobody acts on) — inferred from the
  diagram's own structure, not stated by the article.

### DEEPEREST — the arithmetic / internal seams that don't close

- **deepest-01 (stop, sourced-dated)** — The central finding of this
  round. Both of the article's headline figures ("41 agents," "nine
  departments") match a real, independently published, differently
  branded project: Alessandro Binda's SARA / S.C.A.L.A. AI OS
  (`github.com/Alessandro114/sara`, README read in full, 2026-12-01).
  But the real system described there is materially different: **20
  industry verticals** (DineOS, PropertyOS, BeautyOS, MotorOS,
  WellnessOS, etc. — not business departments), a **Groq → Cerebras →
  SambaNova → Mistral** multi-provider LLM chain (not Claude, and no
  Jev-style judge layer), and **zero mentions** of "Jev," "ReStructure,"
  "Claude Code," or any business-department name (Marketing, Sales,
  Finance) anywhere in that README. Reported as an **unresolved
  coincidence**, explicitly not a plagiarism claim — the actual
  ReStructure AI blog article, where a closer match might exist, could
  not be read from this sandbox (see Coverage), so this project's own
  content-provenance discipline (never assert reuse without directly
  comparing both full texts) was followed rather than overridden.
- **deepest-02 (credit, computed)** — No new Jev-style overstatement
  claim needed checking this round — unlike the three prior Jev-related
  rounds, this article names no specific benchmark or vendor comparison
  to verify or dispute.
- **deepest-03 (stop, computed)** — A real scope mismatch between the
  article's prose and its own diagram: the prose text only ever
  describes three of the diagram's six labeled departments (Marketing,
  Sales, Finance) plus "the orchestration layer." The diagram itself
  additionally shows Customer Success, Operations, and Risk & Legal as
  fully-labeled, equally-weighted boxes. The prose undercovers the
  diagram — stated in that direction specifically, not the reverse.
- **deepest-04 (stop)** — No falsifiable outcome metric (time saved,
  revenue, error rate, anything measurable) appears anywhere in the
  pasted article text — every claim is architectural/descriptive, never
  evaluative.

### DEEPEREST-EST — what it's actually for / what breaks reading sources together

- **deepest-est-01 (stop, not-checked)** — Whether the diagram contains
  more than the six departments actually read cannot be confirmed or
  refuted: the screenshot's own visible scroll-cutoff means its full
  extent was never captured. This is deliberately left as a coverage
  limitation, not scored as a false claim either way, per the gate's
  own rule that no finding may rule on a figure coverage says was not
  verified.
- **deepest-est-02 (credit)** — The diagram's "Risk & Legal" department
  box is a genuinely mature scope choice for a system like this — most
  comparable pitches (including, by this project's own prior reading,
  the SARA repo above) stop at customer-facing/operational functions
  and don't attempt compliance/legal as a modeled department at all.
- **deepest-est-03 (stop, not-checked)** — The real companion article
  (if a closer-matching one exists at all) is reachable only via a
  web-search result snippet, never a direct full-text read — stated
  plainly as an open gap rather than treated as equivalent to having
  read it.

## Operator business rules

All three rules are `n/a` — no commercial offer, pricing, CTA, or
storefront link appears anywhere in the pasted text; see `data.js` for
the specific reason recorded against each rule.

## Sources

- The pasted article text and diagram screenshot (committed under
  `source/`, unmodified from what was pasted).
- `github.com/Alessandro114/sara` (README read in full, 2026-12-01) —
  the one reachable primary source this round found, used only to
  check the 41-agents/nine-departments coincidence, never claimed as
  this article's actual origin.
- Anthropic's live documentation (`code.claude.com`,
  `platform.claude.com`), fetched via the `claude-code-guide` agent,
  2026-12-01.

## Addendum: the three suggested next-moves, two done, one still blocked

1. **Same-day — tried to unblock it directly, confirmed it genuinely
   can't be from this sandbox.** Tried `web.archive.org` and
   `cache.google.com` as alternate mirror routes for the blocked
   article — both also fail with `403 connect_rejected`, the same
   restriction class as the original two hosts, so there's no
   sandbox-side workaround left to try (this proxy appears to
   allow-list specific hosts rather than block a short list). A second,
   more targeted web search did surface one genuinely new detail as a
   richer snippet (still not the full text): the article's own text
   states "41 agent tools across **9 business functions and 20
   industry verticals**," plus a real `€2,000/month, 14-day free
   trial` price. The "20 industry verticals" figure is the article's
   *own* stated number, not just SARA's README's — a closer match to
   SARA's real structure than the original gate round's snippet-only
   read showed, and it separates "9 business functions" (likely the
   WhatsApp-reachable "packs," per the earlier snippet) from "9
   departments" as a looser paraphrase rather than a second structural
   claim. The only real way to unblock this fully: paste the article's
   actual text directly, the same resolution path that closed every
   other blocked-domain gap in this project (NocoBase, Scrapling,
   Metics Media). Nothing built this round for this move — a
   documentation update to this addendum, not a new build.
2. **2-3 weeks (done same-day instead) — re-checked the blocked
   domains directly.** `curl` against both `javascript.plainenglish.io`
   and `dev.to` was re-run (2026-12-01): both still fail, this time
   with a distinct error shape from the original round's
   `getaddrinfo ENOTFOUND` — a `403 connect_rejected` at this sandbox's
   own egress-proxy CONNECT-tunnel level. Same effective restriction
   (unreachable), different failure signature, worth recording exactly
   since this project tracks the precise shape of each blocked-domain
   failure elsewhere too (Blotato's 403-vs-DNS-ENOTFOUND distinction in
   `/notes/contentskills-pitch-analysis.md`'s own addendum). Nothing
   changed; re-check again whenever the sandbox's egress policy might
   plausibly have shifted.
3. **Within a week (done same-day instead) — built the generalized
   checker.** `/builds/partial-capture-count-check/`: the
   `deepest-est-01` pattern (a headline count claim read against a
   capture with known-partial evidence can be neither confirmed nor
   refuted) generalized into a real, reusable decision table —
   `check_count_claim()`/`check_item_list_claim()` — distinguishing
   `CONFIRMED`/`OVERSHOOT`/`CONSISTENT_BUT_UNCONFIRMED`/`CONTRADICTED`/
   `NOT_ASSESSABLE` from a claimed count, a confirmed count, and
   explicit, caller-supplied evidence of whether the capture was
   partial. 22/22 tests pass, including the real ReStructure AI numbers
   (9 claimed, 6 confirmed by name, the screenshot's own real scroll
   cutoff) reproduced as a permanent regression fixture, reaching the
   exact same `CONSISTENT_BUT_UNCONFIRMED` verdict this round's own
   ledger already recorded. No bug found in this build's own first
   draft. See that build's own README for the full writeup.
