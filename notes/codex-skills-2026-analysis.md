# Analysis: "9 Must-Have Skills for Codex in 2026" (unicodeveloper, Medium)

Source: a pasted Medium article, no accompanying instruction. A listicle
of OpenAI Codex CLI skills/MCP servers, framed by a narrative about
Claude Code rate-limit issues driving the author to adopt Codex
alongside it. Measured first: saved the full text, 138 lines / 2,139
words / 13,907 bytes.

## Two real, internal contradictions found by measuring before reading for meaning

**Weekly-active-user count.** The body text states OpenAI Codex CLI has
"~4 million weekly active users... confirmed by Sam Altman on April 8,
2026." The article's own FAQ states "3 million weekly active users as
of April 2026" — the same metric, the same stated reference point
(early/mid April 2026), two different numbers, inside one document,
with neither claim citing or reconciling the other. Confirmed by direct
grep on the saved source (lines 11 and 119).

**Skill count.** The article's title is "9 Must-Have Skills for Codex,"
and exactly 9 items are numbered 1 through 9 — but the body text's own
lead-in reads "Here are the **ten** skills you can also install." Worse,
item #9 (Codex Security) is explicitly disqualified by the article's own
text: "Note: This is not a skill. This is feature baked into Codex
Cloud!" — so by the article's own account, at most 8 of the 9 numbered
items are even candidates for being a real skill, against a stated "ten."

## The strongest finding: a Claude Code plugin recommended as a Codex skill, with Claude Code's own install flow

Item #8, "Superpowers," is presented as one of nine Codex skills, with
these install steps given verbatim: "Open the plugin search interface
`/plugins`. Search for Superpowers `superpowers`. Select Install Plugin
and then it installs."

Checked directly via web search, not assumed from the name:
`obra/superpowers` is a real, popular **Claude Code** plugin (a
subagent-driven-development methodology shipped as Claude Code skills),
installed via `claude plugin install superpowers@claude-plugins-official`
or `npx skills add obra/superpowers`. `/plugins` and "Install Plugin"
are Claude Code's own plugin-marketplace command and UI — OpenAI Codex
has no such mechanism anywhere in its documented interface; every other
entry in this same article gives genuinely Codex-appropriate install
steps instead (a `~/.agents/skills/` or `~/.codex/skills/` path, a
`config.toml` MCP block, or a `$skill-installer` call). This is a real,
isolated, checkable instance of a Codex listicle recommending the wrong
tool's install flow for the platform it claims to cover — not a pattern
across the whole piece, confirmed by checking the other 8 entries too
(all clean).

## Other claims checked

- GitHub issue `anthropics/claude-code#38335` — real, title matches
  almost exactly ("[BUG] Claude Max plan session limits exhausted
  abnormally fast since March 23, 2026 (CLI usage)"), independently
  corroborated by secondary coverage as one of the repo's most-commented
  issues.
- Thariq Shihipar's March 26, 2026 statement about peak-hours session
  limits tightened for ~7% of users — real, multiply corroborated by
  independent trade coverage (gHacks, InfoWorld, Forbes, officechai),
  though the exact population the "~7%" figure describes varies slightly
  by outlet (Forbes narrows it to "7% of Claude Code users" specifically).
- WarpGrep's "59.1% on SWE-bench Pro, +3.1 points" — confirmed to trace
  **exactly** to Morph's own self-reported launch announcement
  ("Codex 5.3 (cli) → 59.1 (+3.1)"), labeled by Morph's own page as
  "Morph internal benchmarks" — a vendor-self-reported figure, not
  independently reproduced, same treatment this project gives every
  other vendor benchmark claim.
- OpenAI Codex CLI's Apache-2.0 license — confirmed real.
- Codex Security (launched March 6, 2026 research preview; 1.2 million
  commits scanned, 792 critical, 10,561 high-severity findings) —
  confirmed real and matching, though secondary sources disagree on
  exact plan eligibility (one lists Pro/Enterprise/Business/Edu matching
  the article, another omits Pro) — `source-is-silent` on that detail.
- `vipulgupta2048/codex-skills`, `hardikpandya/stop-slop`,
  `VoltAgent/awesome-agent-skills`, `ussumant/cc2codex` — all confirmed
  real, matching repos.

## Checked `/builds/` first

`/builds/listicle-integrity-checker/` and `/builds/self-pitch-fact-
check/` are the nearest adjacent tools, but neither covers a single
document's own two numeric claims about the *same* metric and reference
point disagreeing with each other (listicle-integrity-checker's drift
check is for *dated, cross-document* snapshots where some difference is
expected). `/builds/partial-capture-count-check/`'s existing
`check_item_list_claim()` already covers the skill-count-vs-claimed
mismatch exactly — run against this round's real numbers as a second,
independent regression, confirming `CONTRADICTED` without any code
change needed.

## Built / extended

- **Extended `/builds/partial-capture-count-check/`** with
  `check_metric_value_consistency()` — a new, different-shaped mechanism
  (two of a document's own claims about the same metric, not a claim
  checked against an external count), proven against the real 4-million-
  vs-3-million contradiction and a discrimination control (the article's
  launch date, stated identically twice, correctly not flagged). Also
  added a regression test running the pre-existing, unmodified
  `check_item_list_claim()` against this article's real "ten skills" vs.
  9-numbered-items finding. 29/29 tests pass (up from 22).
- **Built `/builds/platform-instruction-mismatch-checker/`** — a new,
  standalone, dependency-free module checking whether a tool's install
  text carries a command/path signature specific to a platform other
  than the one claimed. Proven against the real Superpowers finding
  (flagged) and a discrimination run against the article's other 8 real
  entries (all clean). One real test-design flaw caught on the first
  run and fixed in the test, not the module: a first draft expected two
  findings for an entry matching two different Claude-Code markers, but
  the module's own documented contract is one finding per wrong
  *platform*, not per matched marker — fixed by correcting the test's
  expectation and clarifying the docstring. 8/8 tests pass.

Deliberately not built: a reimplementation of the "two-agent review
loop" workflow the article describes (Claude plans, Codex reviews,
Claude executes, Codex reviews again) — that needs two live model
APIs/CLIs this sandbox has neither of, the same standing restriction as
every model-dependent build here.
