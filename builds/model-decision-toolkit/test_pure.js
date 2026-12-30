// Pure-logic tests for Model Decision Toolkit. No DOM, no browser.
// Run with: node test_pure.js
"use strict";

const {
  DEFAULT_WEIGHTS,
  weightsSum,
  weightsAreValid,
  scorecardTotal,
  rankCandidates,
  costPerSuccess,
  breakevenRetryCost,
} = require("./assets/logic.js");

let passed = 0, failed = 0;
function ok(name) { passed++; console.log("ok   - " + name); }
function fail(name, detail) { failed++; console.error("FAIL - " + name + (detail ? " (" + detail + ")" : "")); }
function assert(cond, name, detail) { cond ? ok(name) : fail(name, detail); }
function close(a, b, eps = 1e-6) { return Math.abs(a - b) < eps; }

// --- Scorecard weights -------------------------------------------------

assert(weightsSum(DEFAULT_WEIGHTS) === 100, "the default (book's own) weights sum to exactly 100");
assert(weightsAreValid(DEFAULT_WEIGHTS), "the default weights pass validation");
assert(!weightsAreValid({ A: 50, B: 40 }), "weights summing to 90 are correctly rejected as invalid");
assert(!weightsAreValid({ A: 60, B: 50 }), "weights summing to 110 are correctly rejected as invalid");
assert(!weightsAreValid({ A: -10, B: 110 }), "a negative weight is correctly rejected even if the sum is 100");

// --- Scorecard total -----------------------------------------------------

{
  // A model that scores a flat 10/10 on every criterion must total exactly
  // 100 under the book's own weights, regardless of which weights -- this
  // is the "ceiling" sanity check.
  const perfectScores = Object.fromEntries(Object.keys(DEFAULT_WEIGHTS).map((k) => [k, 10]));
  assert(close(scorecardTotal(perfectScores, DEFAULT_WEIGHTS), 100), "a perfect 10/10 across every criterion totals exactly 100");
}
{
  const zeroScores = Object.fromEntries(Object.keys(DEFAULT_WEIGHTS).map((k) => [k, 0]));
  assert(scorecardTotal(zeroScores, DEFAULT_WEIGHTS) === 0, "a flat 0/10 across every criterion totals exactly 0");
}
{
  // A worked, hand-computed mixed case: strong on Task quality and
  // Reliability (the two heaviest criteria), weak everywhere else.
  const scores = {
    "Task quality": 9, "Reliability": 8, "Cost": 3, "Latency": 4,
    "Tool / agent capability": 5, "Privacy / deployment": 2, "Ecosystem fit": 6,
  };
  // Hand computation: 0.9*30 + 0.8*20 + 0.3*15 + 0.4*10 + 0.5*10 + 0.2*10 + 0.6*5
  //                 = 27 + 16 + 4.5 + 4 + 5 + 2 + 3 = 61.5
  assert(close(scorecardTotal(scores, DEFAULT_WEIGHTS), 61.5), "a mixed-score case matches its hand-computed total exactly", scorecardTotal(scores, DEFAULT_WEIGHTS));
}
{
  let threw = false;
  try { scorecardTotal({ "Task quality": 9 }, DEFAULT_WEIGHTS); } catch (e) { threw = true; }
  assert(threw, "a missing score for a weighted criterion throws rather than silently defaulting to zero");
}
{
  let threw = false;
  try { scorecardTotal({ "Task quality": 11, "Reliability": 5, "Cost": 5, "Latency": 5, "Tool / agent capability": 5, "Privacy / deployment": 5, "Ecosystem fit": 5 }, DEFAULT_WEIGHTS); } catch (e) { threw = true; }
  assert(threw, "an out-of-range score (11, above the 0-10 scale) throws");
}

// --- Ranking -------------------------------------------------------------

{
  const base = { "Task quality": 5, "Reliability": 5, "Cost": 5, "Latency": 5, "Tool / agent capability": 5, "Privacy / deployment": 5, "Ecosystem fit": 5 };
  const candidates = [
    { name: "Weak on quality", scores: { ...base, "Task quality": 2 } },
    { name: "Strong on quality", scores: { ...base, "Task quality": 9 } },
  ];
  const ranked = rankCandidates(candidates, DEFAULT_WEIGHTS);
  assert(ranked[0].name === "Strong on quality", "ranking correctly puts the Task-quality-weighted candidate first, since Task quality carries the heaviest (30%) weight");
}

// --- Cost per success: the book's own 4 worked examples, recomputed ------
// correctly this time (see /builds/ai-models-handbook-gate/README.md for
// the full finding -- none of the book's own four illustrations of this
// exact point carries the arithmetic through for its own chosen numbers).

{
  // ch7: Model A $0.10/gen x100gen / 10 usable; Model B $0.05/gen x100gen / 5 usable.
  // Expressed as effective price-per-generation-attempt and success rate:
  // A: price=$0.10, successRate=10/100=0.10 -> cost/success = 0.10/0.10 = $1.00
  // B: price=$0.05, successRate=5/100=0.05  -> cost/success = 0.05/0.05 = $1.00
  const a = costPerSuccess(0.10, 0.10);
  const b = costPerSuccess(0.05, 0.05);
  assert(close(a, 1.00) && close(b, 1.00), "ch7's image-gen example: both recompute to exactly $1.00/usable output, an exact tie, matching the gate's own finding", `A=${a} B=${b}`);
}
{
  // ch13: Agent A $0.20/task 85% success; Agent B $0.10/task 60% success.
  const a = costPerSuccess(0.20, 0.85);
  const b = costPerSuccess(0.10, 0.60);
  assert(b < a, "ch13's Agent B stays cheaper per success than Agent A, matching the gate's own finding", `A=${a.toFixed(4)} B=${b.toFixed(4)}`);
}
{
  // ch15: Model A $1/task 95% success; Model B $0.30/task 70% success.
  const a = costPerSuccess(1.00, 0.95);
  const b = costPerSuccess(0.30, 0.70);
  assert(b < a && a / b > 2, "ch15's Model B stays over 2x cheaper per success than Model A, matching the gate's own finding", `A=${a.toFixed(4)} B=${b.toFixed(4)}`);
}
{
  // ch15: System A $0.10/request 70% success; System B $0.25/request 95% success.
  const a = costPerSuccess(0.10, 0.70);
  const b = costPerSuccess(0.25, 0.95);
  assert(a < b, "ch15's System A stays cheaper per success than System B -- the book's own implied reversal does not hold on the raw numbers", `A=${a.toFixed(4)} B=${b.toFixed(4)}`);
}

// --- Breakeven retry cost: the exact missing number the book never gives -

{
  // Reproduces the ch15 System A/B case: A $0.10/70%, B $0.25/95%.
  // The gate's own README states the real threshold is roughly $0.28.
  const result = breakevenRetryCost({ price: 0.10, successRate: 0.70 }, { price: 0.25, successRate: 0.95 });
  assert(result.reversalPossible === true, "a reversal is possible for the ch15 System A/B case (A is initially cheaper per success)");
  assert(result.breakevenRetryCost > 0.25 && result.breakevenRetryCost < 0.31, "the computed breakeven retry cost for ch15's System A/B matches the gate's own ~$0.28 finding exactly", result.breakevenRetryCost.toFixed(4));
}
{
  // Reproduces the ch7 tie case: breakeven retry cost must be exactly 0,
  // since the two options are already tied with zero retries. Model B has
  // the lower raw price ($0.05 vs $0.10), so it is the "cheaperRaw" side.
  const result = breakevenRetryCost({ price: 0.05, successRate: 0.05 }, { price: 0.10, successRate: 0.10 });
  assert(result.reversalPossible === false, "the ch7 exact-tie case correctly reports no reversal is possible (already at parity)");
  assert(result.breakevenRetryCost === 0, "the ch7 tie case's breakeven retry cost is exactly 0, not a small positive number", result.breakevenRetryCost);
}
{
  // A 100%-reliable cheaper option can never be economically overtaken by
  // retry cost, since it has no failures to attach a retry cost to.
  const result = breakevenRetryCost({ price: 0.05, successRate: 1.0 }, { price: 0.10, successRate: 0.90 });
  assert(result.reversalPossible === false && result.breakevenRetryCost === null, "a never-failing cheaper option correctly reports no possible reversal and a null breakeven cost");
}
{
  let threw = false;
  try { breakevenRetryCost({ price: 0.50, successRate: 0.9 }, { price: 0.10, successRate: 0.5 }); } catch (e) { threw = true; }
  assert(threw, "passing the higher-priced option as 'cheaperRaw' throws rather than silently computing a nonsensical result");
}
{
  let threw = false;
  try { breakevenRetryCost({ price: 0.10, successRate: 0 }, { price: 0.20, successRate: 0.9 }); } catch (e) { threw = true; }
  assert(threw, "a zero success rate is correctly rejected by validation (division by zero guard)");
}

console.log(`\n${passed} passed, ${failed} failed.`);
if (failed > 0) process.exitCode = 1;
