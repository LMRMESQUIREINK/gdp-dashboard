// Pure logic for Model Decision Toolkit -- no DOM, no dependencies.
// Both the browser UI (assets/app.js) and the Node test suite
// (test_pure.js) import this exact module, so the logic under test is
// the logic that actually runs in the page.
//
// Built from two credited, generalizable mechanisms in the
// RUTHLESS GATE audit of "The AI Models Handbook for Developers" (2026
// Edition), Vijayasekhar Deepak -- see /builds/ai-models-handbook-gate/:
//
//   1. The book's own "Model Scorecard" weighted-criteria framework
//      (deeper-01, credited: 7 weights summing to exactly 100%).
//   2. The book's own "cost per successful outcome" teaching device
//      (deeper-03, a stop: the book states this metric four separate
//      times across three chapters but never once carries the
//      arithmetic through for its own worked numbers -- in one case the
//      numbers tie exactly, in the other three the headline-cheaper
//      option stays cheaper per success even after the adjustment, and
//      the one number that WOULD make the book's own implied reversal
//      hold -- the retry/human-intervention cost per failure -- is never
//      supplied anywhere in 600 pages). `breakevenRetryCost` below
//      computes exactly that missing number for any two candidates.
"use strict";

const DEFAULT_WEIGHTS = {
  "Task quality": 30,
  "Reliability": 20,
  "Cost": 15,
  "Latency": 10,
  "Tool / agent capability": 10,
  "Privacy / deployment": 10,
  "Ecosystem fit": 5,
};

function weightsSum(weights) {
  return Object.values(weights).reduce((s, w) => s + w, 0);
}

function weightsAreValid(weights) {
  const keys = Object.keys(weights);
  if (keys.length === 0) return false;
  if (keys.some((k) => typeof weights[k] !== "number" || weights[k] < 0)) return false;
  return Math.abs(weightsSum(weights) - 100) < 1e-9;
}

// scores: { criterion: 0-10 }. Every criterion in `weights` must have a
// matching score, or this throws rather than silently treating a missing
// score as zero (a missing rating is a data-entry gap, not a real zero).
function scorecardTotal(scores, weights) {
  if (!weightsAreValid(weights)) {
    throw new Error("weights must be non-negative and sum to exactly 100");
  }
  let total = 0;
  for (const criterion of Object.keys(weights)) {
    const score = scores[criterion];
    if (typeof score !== "number" || score < 0 || score > 10) {
      throw new Error(`missing or out-of-range score for "${criterion}" (expected 0-10)`);
    }
    total += (score / 10) * weights[criterion];
  }
  return total;
}

function rankCandidates(candidates, weights) {
  return candidates
    .map((c) => ({ ...c, total: scorecardTotal(c.scores, weights) }))
    .sort((a, b) => b.total - a.total);
}

// --- Cost per successful outcome -------------------------------------

function validateRate(rate, label) {
  if (typeof rate !== "number" || rate <= 0 || rate > 1) {
    throw new Error(`${label} success rate must be a number in (0, 1]`);
  }
}

function validatePrice(price, label) {
  if (typeof price !== "number" || price < 0) {
    throw new Error(`${label} price must be a non-negative number`);
  }
}

// The metric the book itself names as correct (deeper-03/deeper-04):
// total cost actually paid per successful outcome, not sticker price.
function costPerSuccess(pricePerTask, successRate) {
  validatePrice(pricePerTask, "pricePerTask");
  validateRate(successRate, "successRate");
  return pricePerTask / successRate;
}

// Closes the exact gap found in the Handbook: given two candidates where
// `cheaperRaw` has the lower raw price-per-task, compute the retry/
// human-intervention cost per FAILED cheaperRaw task that would have to
// be true for cheaperRaw to actually become more expensive per success
// than `pricierRaw` -- the number the book's own four worked examples
// always imply exists but never state.
//
// Solves: (cheaperRaw.price + (1 - cheaperRaw.successRate) * r) / cheaperRaw.successRate
//         = pricierRaw.price / pricierRaw.successRate
// for r.
function breakevenRetryCost(cheaperRaw, pricierRaw) {
  validatePrice(cheaperRaw.price, "cheaperRaw.price");
  validateRate(cheaperRaw.successRate, "cheaperRaw.successRate");
  validatePrice(pricierRaw.price, "pricierRaw.price");
  validateRate(pricierRaw.successRate, "pricierRaw.successRate");
  if (cheaperRaw.price > pricierRaw.price) {
    throw new Error("cheaperRaw must have the lower (or equal) raw price-per-task");
  }

  const cheaperCps = costPerSuccess(cheaperRaw.price, cheaperRaw.successRate);
  const pricierCps = costPerSuccess(pricierRaw.price, pricierRaw.successRate);
  const failureRate = 1 - cheaperRaw.successRate;

  if (failureRate === 0) {
    // A 100%-reliable cheaper option can never be flipped by a retry
    // cost, since it never fails.
    return { reversalPossible: false, reason: "cheaperRaw never fails (successRate = 1); no retry cost can change the comparison", breakevenRetryCost: null, cheaperCostPerSuccess: cheaperCps, pricierCostPerSuccess: pricierCps };
  }
  if (cheaperCps >= pricierCps) {
    // Already at or past the point of being equally/more expensive per
    // success with ZERO retry cost -- the book's implied reversal has
    // already happened on the raw numbers alone, no threshold needed.
    return { reversalPossible: false, reason: "cheaperRaw is already at or above pricierRaw's cost per success with zero retry cost", breakevenRetryCost: 0, cheaperCostPerSuccess: cheaperCps, pricierCostPerSuccess: pricierCps };
  }

  const r = (pricierCps * cheaperRaw.successRate - cheaperRaw.price) / failureRate;
  return { reversalPossible: true, breakevenRetryCost: r, cheaperCostPerSuccess: cheaperCps, pricierCostPerSuccess: pricierCps };
}

const EXPORTS = {
  DEFAULT_WEIGHTS,
  weightsSum,
  weightsAreValid,
  scorecardTotal,
  rankCandidates,
  costPerSuccess,
  breakevenRetryCost,
};

// Usable both as a Node CommonJS module (test_pure.js) and as a plain
// <script> tag in the browser (assets/app.js), without a bundler.
if (typeof module !== "undefined" && module.exports) {
  module.exports = EXPORTS;
}
if (typeof window !== "undefined") {
  window.ModelDecisionLogic = EXPORTS;
}
