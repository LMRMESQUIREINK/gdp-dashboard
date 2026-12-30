# Analysis: `boringmarketer/open-marketing-brain`

Source: a bare zip upload, `ee054262-open-marketing-brain-main.zip`, no
accompanying instruction — per this project's established convention, a
bare upload IS the instruction, triggering the `/analyze-and-ship` loop.

## Measured first

- Zip sha256: `29288a1fd68c1926be080dd276ab27b0107e59a0920e1c023e93815beed4eb2d`
- 43 files, 229,082 bytes, 1,418 total lines.
- Folder fingerprint (sorted filename+sha256 rows, sha256'd, first 16
  chars): `62c7a63e28d70e93`.
- The zip's own embedded commit: `79f077c85e9edd015dc369d4ef2b43baaa9a0b8a`.
- Confirmed real and current via `git ls-remote
  https://github.com/boringmarketer/open-marketing-brain.git`: both
  `HEAD` and `refs/heads/main` resolve to that exact same commit — this
  is a byte-identical GitHub archive export of the real repo's live HEAD,
  not a stale or doctored copy.

## What it is

"Open Marketing Brain" — a plain folder (`brand/`, `log.csv`,
`goals.csv`, `brain/check.py`, `brain/compare.py`, `CONNECT.md`, five
`jobs/*.md` weekly runbooks) meant to be dropped into any AI coding
agent's working directory so the agent can run a small business's
marketing: log what was tried, judge whether it actually worked with
code (not the AI's own opinion), track goals, and know how to fetch real
numbers. MIT-licensed, copyright "Boring Marketing" (matching the
`boringmarketing.com` operator named throughout).

Five parts, matching the README's own framing, each backed by real
files: Knowledge (`brand/*.md`, all blank templates — the same "empty
template waiting to be filled in through conversation" pattern this
project's own `business-brain.md` uses), Memory (`log.csv` +
`brain/lessons.md`'s Works/Maybe/Stopped-working tiers), Goal
(`goals.csv`, capped at three goals), Judge (`brain/check.py`,
`brain/compare.py` — explicitly marked "no AI may edit"), and Tools
(`CONNECT.md`, naming `treg`, `Zernio`, and a generic custom-tool path).

## Verified: the exact "101 days" claim

The README states: "It compares the days after a change with the days
before it, and asks how often an ordinary stretch gets that good by
itself. For a 14 day change it needs about 101 days of numbers from
before."

Re-derived algebraically from the code's own constants
(`BEFORE=28`, `MIN_ORDINARY=60`) rather than trusted on sight: the
sliding-window "ordinary stretches" count is
`D - BEFORE - n + 1`, and requiring that to clear `MIN_ORDINARY` gives
`D >= MIN_ORDINARY + BEFORE + n - 1 = 60 + 28 + 14 - 1 = 101`. **Exact
match** — the README's prose and the code's real logic agree precisely,
not approximately.

## Verified: CSV schema consistency

Every one of the seven shipped CSV template headers
(`goals.csv`, `log.csv`, `backlog.csv`, `numbers/ads.csv`,
`numbers/daily.csv`, `numbers/posts.csv`, `numbers/search.csv`) was
checked against both its documented meaning in `AGENTS.md`/`CONNECT.md`/
the relevant `jobs/*.md` file and the exact column names
`brain/check.py`'s `read_numbers()`/`read_log()`/`read_goals()` and
`brain/compare.py`'s `KINDS` dict actually expect. **Zero mismatches
anywhere** — a genuinely clean result, notably unlike several prior
sources this project has analyzed that had real doc/code/schema drift.

## Resolved: the `updates`-remote reading

`SETUP.md` step 1 tells the setting-up agent to run
`git remote rename origin updates`, "so this copy is theirs and nothing
of theirs can be pushed to the public repo." `AGENTS.md` separately says
"If this brain has a remote called `origin`, it's shared... Never push
to the remote called `updates`."

Read together rather than in isolation, these are consistent, not in
tension: `SETUP.md`'s rename permanently removes the original public
upstream from the conventional `origin` name (to `updates`), so `origin`
is free to be repurposed later if the team sets up its own private
shared remote. `AGENTS.md`'s rule is a backstop that holds either way —
whatever `origin` ends up meaning later, `updates` always means "the
public upstream," and it's always off-limits to push to. A small, real,
deliberate piece of security-minded design, not a naming bug.

## Verified: the three named external tools, and the operator

Direct access to `treg.to`, `docs.zernio.com`, `t3.codes`, and
`boringmarketing.com` was blocked by this sandbox's egress proxy
(`403 connect_rejected` on all four) — extending the long list of
domains this project has documented as blocked. Verified via web search
instead:

- **treg / treg.to** — real. Described independently by several
  third-party sources (eesel.ai, theaiagentindex.com, navtools.ai) as
  "the OpenRouter for agent tools": one sign-in token, pay-per-use calls
  across a catalog of 40+ data providers covering SEO, backlinks,
  social, enrichment, and ads data. Source-reported catalog size varies
  (2,600+ to 4,400 tools across different listings), reported as such
  rather than resolved to one number.
- **Zernio / docs.zernio.com** — real. A hosted MCP server
  (`mcp.zernio.com`) with 280+ tools across posting, comments, DMs,
  analytics, and ads, covering 15 social networks and 7 ad platforms per
  Zernio's own blog. A documented tool-visibility cap (~50 tools stay
  visible to a client at once) matches the general shape of real MCP
  tool-list limits this project has seen flagged elsewhere.
- **T3 Code / t3.codes** — real. A unified control surface for running
  Claude Code and Codex (and other coding agents) side by side, using
  the user's own existing logins for each tool rather than reselling
  tokens — matching the README's "a free app that runs Claude and Codex
  side by side" description closely.
- **Boring Marketing / boringmarketing.com** — real, as a genre: multiple
  independent third-party case studies (Fueler portfolio pages, Clutch,
  DesignRush, GoodFirms) describe "Boring Marketing" as a real SEO/growth
  agency for eCommerce and SaaS businesses, with self-reported results
  (e.g. a 181% clicks/impressions increase for one client). **One
  genuine naming-confusion risk found**: several unrelated agencies share
  very similar names worldwide — BORING SEO Co. (Miami Beach), Boring
  Growth (Romania), The Boring Digital Co. (San Diego), Boring Marketing
  GmbH (Germany) — worth noting for anyone trying to verify the operator
  independently, since a search for "boring marketing" surfaces all of
  them interchangeably. The README's signup link carries UTM tracking
  (`utm_source=github&utm_medium=social&utm_campaign=marketing-brain&utm_content=readme`)
  back to the operator's own paid tool — noted per this project's
  standing pattern of documenting operator self-links, not treated as a
  flaw on its own (unlike Blotato/Metics Media/SARA rounds, nothing here
  disclosed a hidden cost or contradicted a free-use claim).

## Independently verified: the judge's own stated calibration

The README makes two specific, numeric claims about `brain/check.py`'s
"judge" with **no reproduction shipped anywhere in the repo**:

> "In our tests on made-up shops, it called something real when nothing
> had happened about 1 time in 20."
> "With eight calls a day, it caught a 60% jump more than 9 times in 10,
> but a 30% jump only about 6 times in 10."

Built and ran a real Monte Carlo replay against the actual, unmodified
`check()` function (not a reimplementation) — `/builds/
judge-calibration-replay/`. Two independent runs (different seeds,
different trial counts) both confirm all three claims, with two of the
three landing on the safe/conservative side of what's stated:

| Scenario | README's claim | Measured (2000 trials) | Measured (5000 trials) |
|---|---|---|---|
| No real change (false alarm) | ≈5% | 3.2% | 3.8% |
| Real 60% jump detected | >90% | 99.2% | 99.3% |
| Real 30% jump detected | ≈60% | 67.1% | 67.2% |

Full methodology, the vendored real judge, and the test suite are in the
build. This is the strongest finding of the round: the source's own
unverified statistical claims about its central mechanism hold up under
independent, repeatable, code-level verification — not just a reading of
the prose.

## Credited

- `AGENTS.md`'s security rules are concrete and well-placed, not
  generic advice: a hard "never save passwords, keys, or customers'
  names, phone numbers or emails in this folder" rule, a documented
  owner's-yes list (publishing, sending, spending, changing a price,
  contacting a customer, promoting a lesson to "Works"), and
  `CONNECT.md`'s explicit instruction for custom API tools — "Never ask
  for it in chat" — keeping credentials out of the one place an AI
  conversation could leak them.
- `GROW.md`'s agency-safety rule ("If they run marketing for clients,
  every client gets a separate database. Never mix them") is a real,
  specific client-isolation instruction, not boilerplate.
- `brain/compare.py`'s Bonferroni-style correction
  (`LUCK / 2 / len(items)`) is explicitly commented as existing so "a
  long list doesn't make lucky ones look good" — a real, correctly-
  reasoned multiple-comparisons safeguard, stated plainly in the code's
  own comment rather than left implicit.
- Both judge scripts state their own limitations honestly rather than
  overselling: `compare.py`'s closing caveat ("It can't see who each one
  was shown to... try the good ones again before you count on them") and
  `check.py`'s explicit `UNKNOWN` verdict whenever data is missing
  (never silently treated as zero).

## Not independently verified

- `everywhere.py`'s "is this AI tool installed" heuristic
  (`f.parent.is_dir()`, i.e. does `~/.claude/` already exist) was read
  but not run against a real multi-tool-installed environment.
- The specific binomial-tail arithmetic in `brain/compare.py` was read
  and understood as standard, correctly-applied math, but not hand-
  recomputed against a worked numeric example the way `check.py`'s
  "101 days" claim was.
- `treg`'s/`Zernio`'s exact current tool/provider counts (both reported
  inconsistently across third-party sources) — reported as source-stated
  ranges, not resolved to one number.

## Build: `/builds/judge-calibration-replay/`

See that build's own README for full detail. In short: the real
`brain/check.py` vendored byte-for-byte unmodified, a Monte Carlo
harness that builds synthetic Poisson daily-count series and feeds them
through the real `check()` function, and 8 real tests (deterministic
edge cases plus a live Monte Carlo smoke test) — all passing on the
first real run.

## Addendum 1: `brain/compare.py`'s own calibration, and a real crash bug

Same-day follow-up, per the suggested next-move below. Extended
`/builds/judge-calibration-replay/` with `compare_calibration_replay.py`
and `test_compare_calibration_replay.py`, vendoring `brain/compare.py`
unmodified alongside `check.py` (sha256
`6d6c30166698b9ac59fc6f4a67f749fd253f38d1b46e2e9d11a2cee5341b1976`).

**Verified the Bonferroni correction's own stated purpose**: `compare()`'s
code comment says `LUCK` is divided by `len(items)` "so a long list
doesn't make lucky ones look good" — i.e. the family-wise false-positive
rate (the chance at least one item is falsely flagged when nothing is
really different) should stay near 5% regardless of list length, rather
than climbing the way an uncorrected test would. Measured directly against
the real, unmodified `compare()` function with synthetic null data (every
item's true conversion rate set equal to its per-dollar/per-view share):
4.2% at 3 items, 3.3% at 10 items, 3.3% at 30 items — flat, not climbing.
The correction works exactly as claimed. Detection power when one item's
true rate really is elevated: 93.4% at 10 items with a 2x true lift, 99.4%
at 10 items with a 3x lift, and 89.7% at 30 items with a 3x lift.

**Found a real, reproducible crash bug while building this**:
`tails()` computes the exact central binomial coefficient
`math.comb(n, n // 2)` as a Python integer, then multiplies it by a
float. Once the total count exceeds **1,029** (confirmed by binary
search, independent of `share`), that integer is too large to convert
to a float, and `tails()` raises a raw, unhandled `OverflowError` at a
total count of **1,030** — before the mathematically tiny real
probability is ever computed. This is practically reachable: a
quarter's worth of post clicks or a longer-running ad comparison could
easily cross 1,000 in combined total, at which point `compare.py`
crashes outright rather than reporting any graceful result. Reproduced
as a permanent regression test. Full detail, including the exact
measured boundary, in `/builds/judge-calibration-replay/README.md`.

## Addendum 2: does the judge hold up against realistic, not flat-Poisson, data?

Within-a-week follow-up, per the suggested next-move below. Built
`seasonal_trend_replay.py` and `test_seasonal_trend_replay.py`, extending
the original series generator with weekly seasonality (weekends at 60%
of a weekday's rate) and a slow organic trend (+50% over the whole
series), rather than pure flat Poisson noise. Both are real, named
limitations the original build's own README flagged honestly as
untested.

**The calibration holds up cleanly across every tested shape**: the
false-positive rate stays in a 2.5%-3.8% band whether the noise is flat
Poisson, seasonal only, trending only, or both together — no inflation
from either complication. Detection power for a real 60% jump stays at
98.3%-99.6% across the same four scenarios. Checked the one boundary
condition that could plausibly break calibration — a change-window
length that isn't a multiple of 7 (so weekly seasonality can't cancel
cleanly between the 14-day-or-not "after" window and the 28-day
"before" window) — and found one reading (20-day window, 6.2%) that
looked like it might be a real effect, but three fresh-seed re-runs
(5.2%/4.8%/5.0%) confirmed it was sampling noise, not a reproducible
pattern. The honest caveat from the original round is resolved
favorably: the judge's calibration genuinely holds up against more
realistic marketing-data shapes, not just idealized flat noise.

## Suggested next moves

- **Same-day**: run the same calibration replay against
  `brain/compare.py`'s Bonferroni-corrected binomial-tail comparison —
  build synthetic ad/post data with a known true click-through-rate
  difference and confirm its own multiple-comparisons-corrected false-
  positive rate holds at the stated `LUCK/2/len(items)` level, the same
  discipline just applied to `check.py`. **Done — see Addendum 1.**
- **Within a week**: extend the Monte Carlo replay to seasonal/trending
  synthetic data (weekday/weekend cycles, a slow linear trend layered
  under the step change) rather than pure Poisson noise, to see whether
  the judge's false-positive rate holds up against more realistic
  marketing-data shapes — the honest caveat already flagged in the
  build's own README. **Done — see Addendum 2.**
- **2-3 weeks**: wire `brain/check.py`'s core contract
  (`check(change, log, numbers, today) -> verdict`) into this project's
  own `/builds/gate-floor-checker/`-style distinction — a verdict of
  "TOO EARLY" for lack of ordinary stretches is structurally different
  from "COULD BE LUCK" after a full comparison ran, the same
  improvable-vs-structural distinction that build already generalizes
  in a different domain, and a real cross-build interface worth adding.
  **Done — see Addendum 3.**

## Addendum 3: wiring `check.py` into `gate-floor-checker`'s improvable-vs-structural distinction

`gate_bridge.py` maps AGENTS.md's own "require the judge's verdict
twice before promotion to Works" rule onto `gate-floor-checker`'s
`CaseTrials`/`check_gate_floor` model concretely: one trial per weekly
re-check, "blocked" unless the verdict is `LOOKS REAL`, and
`known_structural` set only from four real architectural facts
confirmed directly from the data — a metric never logged at all, a
metric long-stopped (reusing `check.py`'s own `run()` arithmetic), a
metric whose best-ever recorded window still falls short of
`MIN_COUNT` (so no window of this length could ever clear `TOO SMALL`),
or a `SHARED` verdict where both overlapping changes' windows are
already fully in the past.

**A real finding, surfaced by feeding realistic cases through the real,
unmodified `gate-floor-checker` rather than a contrived always-clean
demo**: with the real, low trial counts `check.py`'s weekly-recheck
cadence actually produces (2 per case in the test scenario), a
genuinely improvable change that simply hasn't cleared `LOOKS REAL`
*yet* — reading `COULD BE LUCK` both times, by ordinary bad luck, at
the project's own previously-measured ~3-4% false-positive rate —
reads EMPIRICALLY IDENTICAL, under `gate-floor-checker`'s own
`never_cleared` rule, to a change confirmed never-promotable. Its
`excluding_never_cleared` sub-report excludes both, reporting a false
`PASS` where a real, still-open problem remains. This is exactly the
"three trials is few, per-case SD reaches 0.95" risk that build's own
README already names — now reproduced concretely with `check.py`'s own
real verdicts, not a hypothetical.

`check_gate_floor_confirmed_structural_only()` is the fix: the same
verdict logic, with "structural" meaning only the explicit
`known_structural` fact, never inferred from trial history alone. Run
on the same three cases, it correctly excludes only the confirmed-
never-logged metric, leaving the genuinely-still-unresolved case
visible as `FAIL_IMPROVABLE` rather than silently dropped into a false
`PASS`. 25/25 new assertions pass in `test_gate_bridge.py`; all 46
tests across the whole build (prior rounds plus this one) remain
green, and `gate-floor-checker`'s own original 30/30 suite at its
source build is untouched. Full writeup:
`/builds/judge-calibration-replay/README.md`.
