# "I Reverse Engineered a $60K MRR AI Startup with NotebookLM and Claude Code" — analysis

Source: a pasted article, learnwithmeai.com
(`https://www.learnwithmeai.com/p/reverse-engineer-startup-claude-code`),
no other instruction attached — per this project's standing deep-
analysis-and-ship loop. The domain is confirmed blocked from this
sandbox (`getaddrinfo ENOTFOUND www.learnwithmeai.com`, via a dedicated
`web-fetch` agent dispatch), extending this project's long blocked-
domain list; all verification this round went through web search
instead.

## What it is

A content-marketing/lead-magnet post for the "LearnWithMeAI" Substack
newsletter: the author finds an AI startup with publicly verified revenue
on TrustMRR, studies it with NotebookLM, writes one large build prompt,
and rebuilds "the engine" (not the full commercial product) with Claude
Code in an afternoon — then pitches a downloadable Claude Code skill
("Reverse Engineer") implementing the same five-step pipeline
(Discovery, Research, NotebookLM, one build prompt, Build). The skill
file itself is not included in what was pasted — it's a Substack-hosted
attachment ("Download the skill below") this conversation has no access
to, so nothing from it was vendored, audited, or claimed to have been
seen.

## Checked `/builds/` and CLAUDE.md first

Grepped this project's whole history for "reverse engineer" + "startup"/
"MRR director"/"competitor clon" — the only hits were unrelated
(`morluto/rea`, "Reverse Engineer Anything," a completely different
product this project has analyzed five times). Confirmed genuinely new
territory; the author and both named products (TrustMRR, SEOBOT) have no
prior entry in this project.

## Verified

- **TrustMRR is real** — a legitimate startup directory verifying
  revenue against payment-provider data (Stripe, RevenueCat, Whop,
  Paddle) rather than founder self-reports. Its AI category page states
  "4,247 startups with verified revenue."
- **SEOBOT (seobotai.com) is real** — a genuine AI SEO agent product,
  $49/month, founded September 2023, with a real TrustMRR profile.
- **The $60,098 MRR / 807 subscriptions / $1.7M all-time figures the
  article quotes are a real historical TrustMRR reading**, not
  fabricated — at least one independent snapshot corroborates it existed
  at some earlier point.
- **The article's own "Not the full product. The engine." framing is
  honest** — the screenshot it shows of its own build is a bare chat
  interface asking for a URL, and the text explicitly says "I bet the
  SEO Bot has many more features... for now, my [existing SEO skill]...
  is enough for me" rather than claiming a full commercial clone.
  Credited directly, the same honest-scope-admission class this project
  has praised in other sources (Jev's own negative Bitcoin test,
  `i-have-adhd`'s FAIL gate).

## The two real findings

1. **A title-vs-body numeric mismatch.** The article's own page title,
   as indexed by search engines (and likely still the live title), reads
   "**$50K** MRR" — the pasted body text uses "**$60K**" consistently
   throughout, including the quoted TrustMRR figures ($60,098). Two
   numbers for what's presented as the same fact in the same artifact,
   neither cross-referencing the other — the same class of finding this
   project has flagged repeatedly (Metics Media's "9 prompts"/10-item
   table-of-contents mismatch, the Solo Bot Business PDF's "$1M+"/
   "$850,000"/"$800,000" headline arithmetic, the Codex-skills round's
   "~4 million"/"3 million" weekly-active-user contradiction).
2. **An undated, dramatically stale live-metric citation.** The article
   gives no "as of" date for its TrustMRR screenshot anywhere. Re-
   checking the real, live profile (`trustmrr.com/startup/seobot`) found
   MRR at **$26,319** as of a Dec 22, 2026 sync — a real **56% drop**
   from the claimed $60,098, just five days before this analysis (today,
   per this session, is 2026-12-27). SEOBOT's own real MRR is reported
   independently as declining ~14% over the last 30 days at the time of
   the search, consistent with the gap found here, not an isolated
   anomaly. The article's own all-time-revenue figure ($1,705,091) is
   similarly behind the current reading (~$1,970,140). The credibility
   pitch of the piece ("I didn't just say it — I used TrustMRR to find a
   company that does $60K MRR") rests on a number that, by the time a
   reader actually checks it, shows the target doing less than half that.

Also found: a related, separate skill from the same author, "Moat
Breaker" (distinct from this article's "Reverse Engineer" — targets
several competitors at once rather than one), is distributed as a Google
Drive folder plus a single paste-and-run install prompt per independent
sources — worth noting as a general caution about this author's
distribution pattern (read the folder before running an unseen install
prompt), though not independently confirmed for THIS article's own
skill, which this conversation never received.

## Built

Checked `/builds/` first for both findings before writing anything new.
Finding 1 is an exact match for `/builds/partial-capture-count-check/`'s
pre-existing `check_metric_value_consistency()` — reused with zero code
changes, a clean fourth real-world application of that function (after
the Codex-skills weekly-active-user contradiction, the DevOps-hub
guide-count mismatch, and its original ReStructure-AI source).

Finding 2 is genuinely new: `/builds/listicle-integrity-checker/`'s
cross-snapshot check flags a GitHub star count *decreasing* between two
dated article snapshots (because stars essentially never go down on
their own — the decrease IS the anomaly); MRR is a different kind of
metric entirely — it legitimately rises and falls, so a drop by itself
proves nothing. The real risk here is presenting a volatile number as
current evidence with **no snapshot date**, so a reader checking the
primary source later has no way to know when — or whether — the figure
was ever accurate.

**Built**: `/builds/volatile-citation-staleness-check/` —
`staleness_check.py`'s `check_staleness()`, computing signed drift
between a claim and a current re-check and returning one of five
distinct verdicts (`CURRENT`/`DRIFTED_UNDATED`/`DRIFTED_DISCLOSED`/
`IMPROVED_UNDATED`/`NOT_ASSESSABLE`), direction always stated explicitly.
`partial_capture_check.py` copied in unmodified for finding 1's
reproduction. **19/19 checks pass**, including the real SEOBOT numbers
reproduced exactly (drift ≈ -56.2%, correctly `DRIFTED_UNDATED`) and a
discrimination control showing the identical drift with a disclosed
snapshot date reaching a different verdict. **One real bug found and
fixed in this build's own first test draft, not the module**: a
tolerance-sensitivity test used a value *increase* and wrongly expected
`DRIFTED_UNDATED` (growth correctly routes to a separate, milder verdict
branch) — caught by the suite's first run, fixed by testing a drop
instead.

## Deliberately not built

- A clone of the "Reverse Engineer" skill or its 5-step pipeline — this
  project's own CLAUDE.md already documents a structurally similar
  technique (the "deep-analysis-and-ship loop" + "Build Brain method"
  TECHNIQUES sections), so there is nothing narrow and genuinely new in
  the pipeline description itself to extract; the skill file was never
  provided to vendor or audit.
- Live automated re-polling of TrustMRR — this sandbox has no standing
  mechanism to check an external site on a schedule; the current reading
  used here is a one-time, web-search-sourced snapshot.
