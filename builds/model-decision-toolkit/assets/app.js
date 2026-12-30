// DOM wiring for Model Decision Toolkit. All real computation lives in
// logic.js (loaded before this file) -- this module only reads form
// state, calls the pure functions, and renders the result.
"use strict";

(function () {
  const L = window.ModelDecisionLogic;

  // ---------------- Tabs ----------------
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById("panel-" + btn.dataset.tab).classList.add("active");
    });
  });

  // ---------------- Scorecard: weights ----------------
  const CRITERIA = Object.keys(L.DEFAULT_WEIGHTS);
  const weightsForm = document.getElementById("weights-form");
  CRITERIA.forEach((criterion) => {
    const row = document.createElement("div");
    row.className = "weight-row";
    row.innerHTML =
      "<label>" + criterion + "</label>" +
      "<input type='number' class='weight-input' data-criterion='" + criterion + "' min='0' max='100' step='1' value='" + L.DEFAULT_WEIGHTS[criterion] + "'>";
    weightsForm.appendChild(row);
  });

  function readWeights() {
    const weights = {};
    document.querySelectorAll(".weight-input").forEach((el) => {
      weights[el.dataset.criterion] = Number(el.value);
    });
    return weights;
  }

  function renderWeightSum() {
    const weights = readWeights();
    const sum = L.weightsSum(weights);
    const el = document.getElementById("weight-sum");
    el.textContent = "Sum: " + sum + " / 100" + (sum === 100 ? " ✓" : " — must equal exactly 100");
    el.className = "weight-sum " + (sum === 100 ? "ok" : "bad");
  }
  weightsForm.addEventListener("input", renderWeightSum);
  renderWeightSum();

  // ---------------- Scorecard: candidates ----------------
  const candidatesForm = document.getElementById("candidates-form");
  let candidateCount = 0;

  function addCandidateBlock(name) {
    candidateCount++;
    const id = candidateCount;
    const block = document.createElement("div");
    block.className = "candidate-block";
    block.dataset.candidateId = id;
    let scoreRows = "";
    CRITERIA.forEach((criterion) => {
      scoreRows +=
        "<div class='score-row'><label>" + criterion + "</label>" +
        "<input type='number' class='score-input' data-criterion='" + criterion + "' min='0' max='10' step='1' value='5'></div>";
    });
    block.innerHTML =
      "<div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem'>" +
      "<input type='text' class='candidate-name' value='" + (name || "Candidate " + id) + "'>" +
      "<button class='remove' data-remove='" + id + "'>Remove</button></div>" +
      scoreRows;
    candidatesForm.appendChild(block);
    block.querySelector("[data-remove]").addEventListener("click", () => block.remove());
  }
  document.getElementById("add-candidate").addEventListener("click", () => addCandidateBlock());
  addCandidateBlock("Model A");
  addCandidateBlock("Model B");

  function readCandidates() {
    return Array.from(candidatesForm.querySelectorAll(".candidate-block")).map((block) => {
      const scores = {};
      block.querySelectorAll(".score-input").forEach((el) => {
        scores[el.dataset.criterion] = Number(el.value);
      });
      return { name: block.querySelector(".candidate-name").value || "Unnamed", scores };
    });
  }

  document.getElementById("compute-scorecard").addEventListener("click", () => {
    const resultsEl = document.getElementById("scorecard-results");
    const errorEl = document.getElementById("scorecard-error");
    resultsEl.innerHTML = "";
    errorEl.textContent = "";
    try {
      const weights = readWeights();
      const candidates = readCandidates();
      if (candidates.length < 2) throw new Error("add at least 2 candidates to rank");
      const ranked = L.rankCandidates(candidates, weights);
      ranked.forEach((c, i) => {
        const row = document.createElement("div");
        row.className = "result-row";
        row.innerHTML = "<span class='name" + (i === 0 ? " rank1" : "") + "'>#" + (i + 1) + " " + c.name + "</span><span>" + c.total.toFixed(1) + " / 100</span>";
        resultsEl.appendChild(row);
      });
    } catch (e) {
      errorEl.textContent = e.message;
    }
  });

  // ---------------- Cost per success ----------------
  const costForm = document.getElementById("cost-form");
  let costCandidateCount = 0;
  function addCostRow(name, price, rate) {
    costCandidateCount++;
    const id = costCandidateCount;
    const row = document.createElement("div");
    row.className = "candidate-block";
    row.dataset.costId = id;
    row.innerHTML =
      "<div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem'>" +
      "<input type='text' class='candidate-name' value='" + name + "'>" +
      "<button class='remove' data-remove-cost='" + id + "'>Remove</button></div>" +
      "<div class='cost-row'><label>Price per task ($)</label><input type='number' class='cost-price' min='0' step='0.01' value='" + price + "'></div>" +
      "<div class='cost-row'><label>Success rate (0–1)</label><input type='number' class='cost-rate' min='0.01' max='1' step='0.01' value='" + rate + "'></div>";
    costForm.appendChild(row);
    row.querySelector("[data-remove-cost]").addEventListener("click", () => row.remove());
  }
  addCostRow("Option A", "0.10", "0.70");
  addCostRow("Option B", "0.25", "0.95");

  function readCostCandidates() {
    return Array.from(costForm.querySelectorAll(".candidate-block")).map((block) => ({
      name: block.querySelector(".candidate-name").value || "Unnamed",
      price: Number(block.querySelector(".cost-price").value),
      successRate: Number(block.querySelector(".cost-rate").value),
    }));
  }

  document.getElementById("compute-cost").addEventListener("click", () => {
    const resultsEl = document.getElementById("cost-results");
    const breakevenEl = document.getElementById("breakeven-results");
    const errorEl = document.getElementById("cost-error");
    resultsEl.innerHTML = "";
    breakevenEl.innerHTML = "";
    errorEl.textContent = "";
    try {
      const candidates = readCostCandidates();
      if (candidates.length < 2) throw new Error("add at least 2 candidates to compare");
      const withCps = candidates
        .map((c) => ({ ...c, cps: L.costPerSuccess(c.price, c.successRate) }))
        .sort((a, b) => a.cps - b.cps);
      withCps.forEach((c, i) => {
        const row = document.createElement("div");
        row.className = "result-row";
        row.innerHTML = "<span class='name" + (i === 0 ? " rank1" : "") + "'>#" + (i + 1) + " " + c.name + "</span><span>$" + c.cps.toFixed(4) + " / success</span>";
        resultsEl.appendChild(row);
      });

      // Breakeven retry cost between the two cheapest-RAW-priced candidates
      // (the book's own worked examples always compare exactly two).
      const byRawPrice = [...candidates].sort((a, b) => a.price - b.price);
      const cheaper = byRawPrice[0], pricier = byRawPrice[1];
      if (cheaper && pricier && cheaper.price !== pricier.price) {
        const br = L.breakevenRetryCost(
          { price: cheaper.price, successRate: cheaper.successRate },
          { price: pricier.price, successRate: pricier.successRate }
        );
        const box = document.createElement("div");
        box.className = "breakeven-box";
        if (!br.reversalPossible) {
          box.textContent = cheaper.name + " (lower raw price) " + br.reason + ".";
        } else {
          box.textContent =
            cheaper.name + " has the lower raw price. For " + pricier.name +
            " to actually become the cheaper choice per successful outcome, each failed " +
            cheaper.name + " task would need to cost at least $" + br.breakevenRetryCost.toFixed(4) +
            " in retries/human intervention — the exact number the Handbook's own worked examples never state.";
        }
        breakevenEl.appendChild(box);
      }
    } catch (e) {
      errorEl.textContent = e.message;
    }
  });
})();
