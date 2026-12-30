# S.C.A.L.A. / SARA pitch analysis

**Source**: "14 Industries, 1 Platform: Why We Built an AI Operating
System Instead of Another CRM" (Medium, Alessandro Binda), pasted
verbatim (80 lines, 870 words, 5617 chars; sha256
`b435ed5b...e62752`). This is a different, companion source to the
already-blocked "We Built 41 AI Agents That Run an Entire Business"
article this project's `/builds/restructure-ai-gate/` addendum
identified as the real remaining gap for finding `deepest-est-03` —
that domain (`javascript.plainenglish.io`) is still blocked from this
sandbox (confirmed 403 `connect_rejected` again this round), and this
article is not that one. This is a genuinely new, separate Medium
piece by the same author describing the real commercial product
(S.C.A.L.A. / SARA) behind the GitHub repo
(`github.com/Alessandro114/sara`) already fully cloned and read in the
original `restructure-ai-gate` round.

## Measure first

Re-cloned the real SARA repo fresh this round
(`GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1`, commit `a4462c19c`, dated
2026-11-20) to confirm it hadn't drifted since the original gate
round's read before using it as ground truth here — confirmed
byte-identical in substance (same 20-vertical table, same provider
chain, zero mentions of "Jev"/"ReStructure"/"Claude Code"/any business
department name beyond a false-positive "Salesforce" hit on a
substring match for "sales").

## The central finding: a direct, checkable architecture contradiction

The pitch's own stated privacy/cost case rests on one sentence: "She
runs on a self-hosted LLaMA model — no per-token API costs, no data
leaving our servers."

The real SARA repo — confirmed by direct grep against the live
clone — documents a different real mechanism entirely:

> Multi-provider LLM chain (Groq → Cerebras → SambaNova → Mistral) with
> automatic failover — zero downtime when one provider is
> rate-limited

Groq, Cerebras, SambaNova, and Mistral are all third-party cloud
inference APIs — the opposite of "no data leaving our servers." The
repo's env-var table does mention Ollama (`OLLAMA_BASE_URL`), but only
"if using local embeddings" — a separate RAG-retrieval concern, never
named as the primary chat/reasoning engine anywhere in the file. The
repo's own "Self-hosted vs Cloud" comparison table states the AI chat
engine is identically `Yes` for both the self-hosted and the paid
`get-scala.com` cloud tier — the same domain this article's own pitch
names (`app.get-scala.com`) — which, read at face value, means the
commercial cloud product documented in the author's own more-technical
source runs the same provider chain, not a self-hosted LLaMA model.

This isn't an unverifiable claim about a closed product — it's
checkable directly against the author's own open-source documentation
of the same system, and it doesn't hold up as stated. Stated plainly
rather than certain either way: it remains possible (though neither
source says so) that the paid cloud tier's actual production traffic
genuinely does run a self-hosted model via Ollama separately from what
the public repo defaults to for self-hosters — but that would directly
contradict the same README's own "AI chat engine: Yes/Yes" row, so the
burden sits with the pitch, not with this finding.

## The second finding: 3 of 14 "pre-configured" modules aren't

The pitch frames all 14 named verticals uniformly: "each pre-configured
for its industry... Vertical tools work out of the box." The real
repo's own 20-row vertical table marks each one's actual status
(`Yes` = has a dedicated brain; `Definition only` = schema only, no
brain). Of the pitch's 14 named verticals, 3 — **ShopOS, WellnessOS,
ServiceOS** — are marked `Definition only` in the repo's own table, the
exact same "schema exists, no dedicated brain yet" category the repo's
README already applies honestly to 8 of its 20 total verticals. The
pitch's narrative (fully descriptive paragraphs for PropertyOS, DineOS,
BeautyOS, MotorOS, PraxisOS, CleanOS, then "and 8 more" naming the
remaining 8 in a bare list with no description, ShopOS/WellnessOS/
ServiceOS among them) doesn't distinguish any of the 14 by completeness
— it reads as if all 14 are equally built.

## The third finding: a four-way, unreconciled headline-count spread

Checked for other self-published statements of the same metric by the
same author via web search (`WebSearch`, not an independent full
fetch of either page — both domains weren't directly re-fetched this
round, so these two figures are reported as what a search-result
summary states, not independently re-verified primary text):

| Surface | Stated count | Evidence |
|---|---|---|
| GitHub README (`Alessandro114/sara`) | 20 verticals defined / 13 brains | direct clone, confirmed this round |
| This Medium article | 14 vertical modules | fully enumerated in the pasted text |
| Product Hunt listing | "roughly 20 tools" | web-search summary |
| Malt freelance profile | "11 vertical AI deployments" | web-search summary |

None of these four surfaces cross-references another. The spread (11
to 20) is real and unreconciled, not necessarily a lie on any single
surface — but it's the fourth time in this project's history a vendor
has stated a different headline figure about the same thing across
different self-published channels with no cross-reference
(`bytedance/deer-flow`'s star count across secondary sources;
`morluto/rea`'s star count across trackers; n8n's "1500+ integrations"
vs. its real node count) — here, uniquely, all four conflicting
figures trace to the same single person.

## Other claims checked

- **"SARA speaks Italian, English, Spanish, and Portuguese"** —
  matches the real repo's `src/prompts/vertical.<lang>.json` file
  convention exactly. **Credit.**
- **"We decided... We built..." (first-person plural throughout)** —
  the Malt freelance profile (per the web-search summary) describes
  S.C.A.L.A. as "his solo build," a real, if minor, tension against
  this article's consistent team framing — not resolved either way,
  stated as found.
- **The "SCALA Score" tool, "6 million businesses across UK, Italy,
  USA, Spain, Portugal"** — `get-scala.com` and `get-scala.com/score/`
  both returned a real `403 connect_rejected` from this sandbox's
  egress proxy (the same restriction class as Blotato,
  `javascript.plainenglish.io`, and dev.to). A web search for "SCALA
  Score" found no independent page or coverage at all —
  `source-is-silent`, not disputed.
- **"290 database tables... two Hetzner servers... Ollama for AI
  inference"** — these describe the proprietary commercial SCALA
  codebase, which isn't the open-source SARA repo and isn't otherwise
  accessible from this sandbox. Not independently checkable;
  `source-is-silent` except where it directly intersects the
  architecture finding above (the "Ollama for AI inference" framing,
  checked against the repo's "local embeddings only" documented
  scope).
- **Pricing (97€/197€ per month, free 30-day plan, 19€/month API)** —
  unverifiable from this sandbox (the pricing page is blocked); not
  disputed, reported as source-stated.
- **"enterprise prospects... worth over 350,000 euros annually"** — a
  forward-looking, unverifiable business claim; `source-is-silent`.

## Build

Checked `/builds/` first — nothing existing checks a pitch's claim
against the same project's own more-authoritative technical
documentation for a specific architectural fact, or a completeness
claim against an authoritative per-item status table, or a headline
count across several of one entity's own self-published surfaces.
`pitch_cost_disclosure_check` is the nearest relative (checks a cost
*disclosure*, a narrower axis) and `listicle_integrity_checker`'s
cross-snapshot metric-drift check is the nearest relative for the
third mechanism (but keyed to dated listicle snapshots about *other*
projects, not an entity's own several self-published surfaces about
itself). Built `/builds/self-pitch-fact-check/` — see that build's
README for the full mechanism, limits, and the one real
test-authoring bug found and fixed while building it (a false-positive
substring check on the word "unreconciled" inside its own negated
clause, the same false-positive class already documented elsewhere in
this project). 15/15 tests pass, including all three real findings
above reproduced as permanent regression fixtures.

## Deliberately not built

A live re-fetch of the Product Hunt/Malt pages (stated as an honest
limit in the build's README rather than silently treated as fully
verified); a generalized NLP claim-extractor that would read a pitch's
free text and infer which items it implicitly presents as complete
(this module takes the claimed list as explicit input, by design).
