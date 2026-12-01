# Analysis: "Claude Code Just Changed Video Editing Forever" (Sabrina Ramonov, Medium) + `blotato/contentskills`

Source: a pasted Medium article (Part 1/5 of a series) plus the real repo
it walks a reader through setting up, `https://github.com/blotato/contentskills`.
No other instruction attached — per this project's standing convention,
a bare pasted source is itself the instruction to run the deep-analysis-
and-ship loop.

## Measured first

- Cloned the real repo fresh (`GIT_LFS_SKIP_SMUDGE=1 git clone --depth
  1`). Real, substantial, actively maintained: 2,524 files, AGPL-3.0-only
  (`package.json`'s own `"license"` field, `LICENSE` file), `"private":
  true` (deliberately not published to npm — meant to be cloned, not
  installed as a package).
- Latest commit is dated **2026-11-28 11:12:39 -0700** — this exact
  session's own "today." One committed art-provenance note
  (`library/themes/psychedelic/art/catalog.json`) is itself dated
  "27 Nov 2026." Independently confirms the article's own "And growing
  every day!" framing, not just repeated as a claim.
- File-type breakdown: 856 `.js`, 470 `.mp4` (real example/preview
  footage, not placeholders), 369 `.json`, 245 `.ttf` fonts, 231 `.txt`,
  76 `.py`, 54 `.wav`, 2 `.onnx` (small local ML models) — a real,
  working multimedia pipeline, not a thin wrapper around a hosted API.

## Claims checked directly against the real repo, not the article's paraphrase

- **Install command**: the article's literal `setup
  https://github.com/blotato/contentskills` matches the README's own
  documented install instructions exactly, word for word.
- **Claude Code plugin install**: the README's alternate
  `/plugin marketplace add blotato/contentskills` then
  `/plugin install contentskills --marketplace blotato/contentskills`
  checked directly against the real `.claude-plugin/marketplace.json`
  (`plugins: [{"name": "contentskills", ...}]`) and `plugin.json` — an
  exact match, same shape this project already confirmed correct for
  `anthropics/skills` in an earlier round (`/notes/
  motion-sites-reference-builder-analysis.md`), and a real contrast
  with an *earlier* round that found a wrong install-command form
  (`/notes/mattpocock-skills-analysis.md`).
- **Works with multiple agents**: the article names "ChatGPT Codex,
  Grok Bot, Hermes, and Cursor" — the real README's own list is broader
  still ("Claude Code, ChatGPT Codex, Grokbot, Hermes, Cursor, OpenClaw,
  Gemini CLI, GitHub Copilot and more"). An understatement, the less
  common direction, same discipline as every other count-claim finding
  in this project.
- **"1000+ themes & video effects"** — checked precisely, not assumed
  inflated. The real repo has exactly **14** theme directories (the
  README's own table lists 14 by name, though its separate "Project
  layout" comment says "(13 themes)" — a small, real internal
  off-by-one in the repo's own README text, not the article's doing).
  Summing the real `items` arrays across all 132 of the repo's own
  `catalog.json` files (effects, overlays, text, fonts, transitions,
  lottie, d3, three, captions, scenes, sfx, hud, panels, signature,
  voiceover) gives **2,036** real, named, catalog-registered content
  pieces — genuinely exceeding "1000+," if anything an understatement
  once measured, same direction as the agent-compatibility claim above.
  One catalog file (`psychedelic/art/catalog.json`) correctly has no
  `items` key at all — it's an AI-art-prompt provenance log, not an
  asset catalog, confirmed by reading it rather than assumed from its
  filename.
- **"29 sound effects, all synthesized"** — exact match:
  `library/_shared/sfx/catalog.json` has exactly 29 items (`whoosh`,
  `whoosh_fast`, `whoosh_low`, `swish`, `riser`, ...).
- **"Free AI voices" / "local voice and transcription, so the default
  path costs nothing"** — confirmed via `pipeline/setup.mjs`: real local
  `kokoro_onnx` (text-to-speech) and `faster_whisper` (transcription)
  Python environments, downloaded and run entirely on-device, no API
  key. `kokoro-onnx` independently confirmed real via web search (MIT
  code / Apache-2.0 model, genuinely local, no external calls needed) —
  `faster-whisper` is well-known enough not to need re-confirming here
  (same "already independently famous" treatment this project gives
  TensorFlow/other ubiquitous tools in survey rounds), but wasn't
  independently re-checked this round either, stated plainly.
- **CLAUDE.md/GEMINI.md "just import" AGENTS.md** — confirmed exactly:
  both files are one line plus an `@AGENTS.md` import directive, word
  for word matching the README's own description.

## The one finding that matters

The article's headline promise, repeated three separate times in its
own text ("Claude Code edits your videos for free. You only pay for
your Claude tokens"; "the best part is it's all 'free'... the only
cost is your Claude tokens"; "Unlimited & Free (except tokens)"), **never
discloses that step 7 — posting, via Blotato — needs a real, separately-
paid product subscription.**

Checked directly, not assumed: `skills/post-scheduler/SKILL.md` states
plainly, under "Setting Up Blotato," **"Prerequisite: MCP access needs
a paid Blotato plan and at least one connected social account."**
Web-verified Blotato's real pricing (searches across Blotato's own
pricing page, Product Hunt, and third-party pricing trackers): no
permanent free tier with API/MCP access exists — the entry point is a
card-required 7-day trial, with API/MCP access starting on the **$29/
month** Starter plan. Sabrina Ramonov is confirmed, via independent
sources (her own `blotato.com/about` page, a TechMedia/ABNewswire press
release, Product Hunt's own listing), to be Blotato's real founder —
the same person writing this article is the same person who built, and
is selling, the product the article's own un-costed step 7 requires.

This is not an error introduced by the Medium paraphrase: the real
repo's **own top-level README** makes the identical blanket claim
("This all runs locally on your computer, consuming only tokens, using
any AI agent. There are no expensive 'credits'.") in the same breath as
listing "Post to Instagram and TikTok" as an ordinary usage-table row,
with the Blotato paid-plan requirement stated only one level deeper, in
a skill file most readers of either the README or the article would
never open before trying it. Checked for fairness, not just flagged:
the README's project-layout table **does** disclose a different
optional paid dependency honestly and explicitly — `generate/
Optional paid AI footage through kie.ai` — proving the project knows
how to disclose a real cost when it chooses to; Blotato's own cost just
never gets the same treatment anywhere a reader of the pitch or the
README would see it before following the walkthrough.

## Credited

- The install command, the plugin-marketplace manifest, the agent-
  compatibility list, the sound-effect count, the local-voice/
  transcription claim, and the AGENTS.md-import structure all check out
  exactly or understate the real repo, not the other direction.
- The real, independently-corroborated growth/maintenance cadence (a
  commit from the literal day of this analysis) backs the article's
  "growing every day" framing precisely.
- `kie.ai`'s disclosure is a genuine, correctly-labeled exception,
  credited directly rather than folded into the Blotato finding above.

## Built

Checked `/builds/` first: `content-provenance-check` and
`listicle-integrity-checker` are the nearest adjacent tools (textual
reuse, self-referential-ranking/link-collision/metric-drift), but
neither checks whether a pitch's own blanket cost claim is contradicted
by a feature's real, separately-stated paid prerequisite — a genuinely
new gap. `/builds/pitch-cost-disclosure-check/` generalizes the Blotato
finding: given a pitch text and a setup doc, and a caller-named feature
keyword (never auto-detected — the same "the caller supplies what it
already knows, the module never guesses" discipline
`assessment.AssessmentRequest`'s `gate_declined_scopes` already applies
to a different mechanism), it reports whether the setup doc's own
stated paid prerequisite for that feature is disclosed, undisclosed, not
mentioned at all, or doesn't exist. 21/21 tests pass, run against the
real article text and the real `contentskills` README/SKILL.md
(committed as fixtures, not synthetic stand-ins for the core finding),
proving all four real cases from this round (article×Blotato →
UNDISCLOSED; README×Blotato → UNDISCLOSED, the sharper repo-level
finding; README×kie.ai → DISCLOSED; article×kie.ai → NOT_MENTIONED),
plus a small synthetic pair proving the mechanism generalizes beyond
this one source's exact wording.

**A real bug found and fixed on the very first test run, not a
fixture-authoring mistake**: the first draft of `_split_units()` split
text on every literal `.`, which silently destroyed the feature keyword
itself whenever it contained a period — `kie.ai` was split into `kie`
and `ai` across the cut, so no resulting fragment ever contained the
literal string `kie.ai` again, and a real, correctly-worded disclosure
line (`Optional paid AI footage through kie.ai`) was invisibly missed.
Fixed by only treating a period as a sentence boundary when it's
followed by whitespace or the end of the text, confirmed directly
against both the broken and fixed behavior before trusting the suite.

## Addendum: all three suggested next-moves, one deferred honestly

Per this project's own "when all three next-moves are picked, do all
three in one round" convention. Two were done for real; the third
genuinely couldn't be, and is stated plainly rather than faked.

1. **Same-day — wired into the skill layer.** New
   `.claude/skills/pitch-cost-disclosure-check/SKILL.md`, matching the
   existing `humanizer` skill's shape (a thin pointer to the real
   `/builds/` module plus usage guidance, not a reimplementation). Wired
   as a one-line reference into `sales-page-engine`'s self-check step 6
   and `launch-pad`'s Rules section — run only when drafted copy names a
   specific third-party integration the offer depends on, same "a style
   rule is only real once it's an actual check" discipline the don't-say-
   list grep already applies. Verified with this project's own
   `skill-md-validator`: the new skill passes clean (one `description-
   over-recommended` warning, same class already carried by four other
   real skills here, not an error). Six hardcoded skill-count assertions
   across `test_skill_md_validator.py` needed updating (17→18 skills,
   and the "skills over the 500-char recommendation" set growing from
   five to six) — found and fixed by actually re-running that suite, not
   assumed clean. 37/37 tests pass there afterward.
2. **Within a week — genuinely nothing to extend yet.** Parts 2–5 of
   Sabrina Ramonov's series haven't been pasted into this project. No
   article text exists to check the Blotato non-disclosure against, so
   nothing was built or guessed at for this move — it stays queued for
   whenever (if ever) those parts arrive, same as every other "named but
   not yet supplied" gap this project states rather than fabricates
   content for.
3. **2-3 weeks — the live-pricing-drift check, built and proven against
   the real, currently-blocked path rather than skipped.** Checked
   directly before writing anything: `curl` to `blotato.com`/
   `www.blotato.com` both fail with a 403 at this sandbox's own egress-
   proxy CONNECT-tunnel level, and a separate WebFetch-agent attempt
   fails with a DNS-level `ENOTFOUND` — the same restriction class as
   EODHD/FMP/Hugging Face/arXiv/agentskills.io documented throughout
   this project, now extended to Blotato, confirmed live in this round
   rather than assumed from the original analysis's own note. Built
   `price_drift_check.py` anyway, scoped as a real, runnable comparison
   tool rather than a scheduled crawler: `extract_prices()`/
   `check_price_drift()` compare the recorded `$29/month` claim against
   freshly-fetched page text (`CONFIRMED`/`DRIFTED`/`NOT_FOUND`,
   deliberately reporting every price found rather than guessing which
   plan is "the floor"), and `fetch_page_text()` raises a typed
   `FetchUnavailable` on any failure instead of a raw exception or a
   silent guess. 19/19 tests pass, including the real blocked-fetch
   attempt run live against the actual host (not mocked) and a second
   confirmation against a bogus unreachable host, proving the clean-
   failure path generally rather than as a one-off. Re-checking the
   real live price now just needs fetching
   `https://www.blotato.com/pricing` from a reachable environment and
   running `python3 price_drift_check.py blotato <fetched-file>` — the
   mechanism is built and tested; only the one blocked network hop
   stands between it and a real answer.
