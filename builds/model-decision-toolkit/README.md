# Model Decision Toolkit

A real, zero-dependency, local HTML/CSS/JS app built from two **credited**
findings in the `RUTHLESS GATE` audit of *The AI Models Handbook for
Developers* (2026 Edition), Vijayasekhar Deepak — see
[`/builds/ai-models-handbook-gate/`](../ai-models-handbook-gate/README.md)
for the full audit this build is derived from. No API key, no account, no
network call — `localStorage` isn't even used; every computation happens
in `assets/logic.js`.

## What it does

**Tab 1 — Model Scorecard.** Operationalizes the Handbook's own weighted
decision framework (Task quality 30% / Reliability 20% / Cost 15% /
Latency 10% / Tool-agent capability 10% / Privacy-deployment 10% /
Ecosystem fit 5% — credited in the gate for summing to exactly 100%, with
the book's own explicit caveat that weights should be tuned per product).
Enter 2+ candidates, score each 0–10 per criterion, get a ranked weighted
total. The weight inputs are live-editable and the tool refuses to
compute a ranking until they sum back to exactly 100 — closing the one
way this framework could silently go wrong if someone adjusts a weight
and forgets to rebalance the rest.

**Tab 2 — Cost Per Success.** Closes the exact gap the gate found
(`deeper-03`/`deeper-04`, a stop finding): the Handbook's own "cost per
successful outcome" teaching device appears four separate times across
three chapters, each time implying "the cheaper option might actually
cost more once you account for failures" — but never once carries the
arithmetic through for its own chosen numbers. Recomputed by hand during
the gate round, one of the four examples ties exactly and the other
three never actually produce the implied reversal; in the sharpest case
(the book's own System A/System B example), the missing number — the
retry/human-intervention cost per failure that WOULD make the reversal
real — comes out to roughly $0.28, a figure the book never states
anywhere. This tool computes that breakeven number live, for any two
candidates, closing the gap generally rather than for just that one
example.

## Design notes

- `assets/logic.js` is the one source of truth for every computation. It
  is written to run both as a Node CommonJS module (imported directly by
  `test_pure.js`, with zero DOM) and as a plain `<script>` tag in the
  browser (`assets/app.js` reads `window.ModelDecisionLogic`) — the logic
  under test is exactly the logic the page runs, not a parallel
  reimplementation.
- `scorecardTotal()` throws rather than silently defaulting a missing
  criterion score to zero — a missing rating is a data-entry gap, not a
  real zero, and should surface as an error, not a quietly wrong ranking.
- `breakevenRetryCost()` throws if handed the higher-priced option as
  "cheaper" (catches a caller mistake before it produces a nonsensical
  number) and correctly reports `reversalPossible: false` with an
  explanatory reason for two distinct edge cases: a tie already at parity
  with zero retries (the gate's own ch7 example), and a 100%-reliable
  cheaper option that can never be economically overtaken since it has no
  failures to attach a retry cost to.

## Proven

```bash
node test_pure.js      # 22/22 pure-logic assertions, no browser
node test_browser.js    # 17/17 real-Chromium UI assertions, screenshots
```

Pure-logic tests reproduce all four of the Handbook's own worked
cost-comparison examples, correctly this time: the ch7 image-generation
example recomputes to an exact $1.00/usable-output tie for both options
(matching the gate's finding that the book's own "now the economics look
different" framing doesn't actually hold); the ch13/ch15 agent and model
examples both confirm the headline-cheaper option stays cheaper per
success with zero retries factored in; and the ch15 System A/B example's
breakeven retry cost recomputes to the same ~$0.28 the gate round found
by hand. Browser tests drive the real page end to end: the default
weights render as valid on load, editing a weight away from 100 flips the
live validity indicator and blocks computation with a real error, scoring
a candidate higher on the heaviest-weighted criterion (Task quality, 30%)
correctly flips the ranking, switching tabs works, and the Cost Per
Success tab's default values (the book's own ch15 System A/B numbers)
reproduce the exact $0.1429/$0.2632 per-success figures and the ~$0.28
breakeven live in a real Chromium render. Screenshots at 1280px and
375px: zero console errors, zero overflow, clean on the first pass.

**No bug found in the UI itself** — the one real mistake this round
(swapping the two candidates' argument order in the ch7 tie-case pure
test, which immediately threw on the first real run because the higher-
priced option was passed as "cheaper") was caught in the test file during
authoring, not in `logic.js` or the rendered app, and fixed before this
round's own first full passing run.
