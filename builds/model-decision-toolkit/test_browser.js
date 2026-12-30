// Real-Chromium UI tests for Model Decision Toolkit, per this project's
// standing screenshot-before-done rule. Serves the app over a real local
// HTTP server (not file://), drives it with Playwright, and screenshots
// desktop + mobile widths.
//
// Run with: node test_browser.js
"use strict";

const fs = require("fs");
const path = require("path");
const http = require("http");

let passed = 0, failed = 0;
function ok(name) { passed++; console.log("ok   - " + name); }
function fail(name, detail) { failed++; console.error("FAIL - " + name + (detail ? " (" + detail + ")" : "")); }
function assert(cond, name, detail) { cond ? ok(name) : fail(name, detail); }

const HERE = __dirname;
const PORT = 8769;

async function main() {
  let chromium = null;
  try { chromium = require("playwright").chromium; }
  catch (e1) {
    try { chromium = require("playwright-core").chromium; }
    catch (e2) { chromium = null; }
  }
  if (!chromium) {
    console.error("Neither 'playwright' nor 'playwright-core' is installed.");
    console.log(`\n${passed} passed, ${failed} failed (no browser phase run).`);
    process.exitCode = 1;
    return;
  }

  const LAUNCH = process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : { executablePath: "/opt/pw-browsers/chromium" };

  const server = http.createServer((req, res) => {
    let p = req.url === "/" ? "/index.html" : req.url;
    const fp = path.join(HERE, decodeURIComponent(p.split("?")[0]));
    fs.readFile(fp, (err, buf) => {
      if (err) { res.writeHead(404); res.end(); return; }
      const ext = path.extname(fp);
      const type = ext === ".html" ? "text/html" : ext === ".js" ? "application/javascript" : ext === ".css" ? "text/css" : "application/octet-stream";
      res.writeHead(200, { "Content-Type": type });
      res.end(buf);
    });
  });
  await new Promise((resolve) => server.listen(PORT, "127.0.0.1", resolve));

  let browser;
  try {
    browser = await chromium.launch(LAUNCH);
  } catch (e) {
    console.error("Could not launch Chromium:", e.message);
    server.close();
    console.log(`\n${passed} passed, ${failed} failed (browser launch failed).`);
    process.exitCode = 1;
    return;
  }

  const reviewDir = path.join(HERE, "review", "screenshots");
  fs.mkdirSync(reviewDir, { recursive: true });

  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    const consoleErrors = [];
    page.on("console", (msg) => { if (msg.type() === "error") consoleErrors.push(msg.text()); });
    page.on("pageerror", (err) => consoleErrors.push(String(err)));
    await page.goto(`http://127.0.0.1:${PORT}/index.html`);
    await page.waitForSelector("#weights-form");

    const bodyText = await page.innerText("body");
    assert(bodyText.includes("Model Decision Toolkit"), "the real page title renders");
    const weightSumClass = await page.getAttribute("#weight-sum", "class");
    assert(weightSumClass.includes("ok"), "the default weights (summing to exactly 100) render as valid on load");

    // --- Scorecard tab: default two candidates (A/B, all 5s) tie exactly ---
    await page.click("#compute-scorecard");
    await page.waitForTimeout(100);
    let rows = await page.$$(".result-row", async () => {});
    rows = await page.$$("#scorecard-results .result-row");
    assert(rows.length === 2, "ranking renders one row per candidate", "rows=" + rows.length);
    const rowTexts = [];
    for (const r of rows) rowTexts.push(await r.innerText());
    assert(rowTexts.every((t) => t.includes("50.0 / 100")), "two identically-scored (all-5s) candidates both total exactly 50.0/100 under the default weights", JSON.stringify(rowTexts));

    // Break the weight sum and confirm the live validity indicator flips.
    await page.fill(".weight-input[data-criterion='Cost']", "99");
    await page.waitForTimeout(50);
    const brokenClass = await page.getAttribute("#weight-sum", "class");
    assert(brokenClass.includes("bad"), "editing a weight away from 100 flips the live sum indicator to invalid");
    await page.click("#compute-scorecard");
    await page.waitForTimeout(50);
    const errText = await page.innerText("#scorecard-error");
    assert(errText.length > 0 && errText.includes("100"), "computing with invalid weights shows a real error naming the requirement, not a silent wrong answer", errText);
    await page.fill(".weight-input[data-criterion='Cost']", "15"); // restore

    // Give Model A a clear edge on Task quality (the heaviest weight).
    await page.fill(".candidate-block:nth-child(1) .score-input[data-criterion='Task quality']", "10");
    await page.fill(".candidate-block:nth-child(2) .score-input[data-criterion='Task quality']", "0");
    await page.click("#compute-scorecard");
    await page.waitForTimeout(100);
    const firstRowText = await page.innerText("#scorecard-results .result-row:first-child");
    assert(firstRowText.includes("Model A"), "boosting Task quality (30% weight) for Model A correctly makes it rank #1", firstRowText);

    // --- Cost Per Success tab: the book's own ch15 System A/B case ---
    await page.click("button[data-tab='cost']");
    await page.waitForTimeout(50);
    const costPanelClass = await page.getAttribute("#panel-cost", "class");
    assert(costPanelClass.includes("active"), "switching tabs activates the Cost Per Success panel");
    await page.click("#compute-cost");
    await page.waitForTimeout(100);

    const costRows = await page.$$("#cost-results .result-row");
    assert(costRows.length === 2, "cost-per-success ranking renders one row per candidate");
    const costTexts = [];
    for (const r of costRows) costTexts.push(await r.innerText());
    assert(costTexts.some((t) => t.includes("Option A") && t.includes("0.1429")), "Option A ($0.10/70%) computes to the real $0.1429/success figure", JSON.stringify(costTexts));
    assert(costTexts.some((t) => t.includes("Option B") && t.includes("0.2632")), "Option B ($0.25/95%) computes to the real $0.2632/success figure", JSON.stringify(costTexts));
    assert(costTexts[0].includes("Option A"), "the cheaper-per-success option (Option A) ranks first", costTexts[0]);

    const breakevenText = await page.innerText("#breakeven-results");
    assert(breakevenText.includes("0.28"), "the live breakeven retry-cost calculation shows the real ~$0.28 figure matching the gate's own finding", breakevenText);
    assert(breakevenText.includes("Option B") && breakevenText.includes("Option A"), "the breakeven explanation names both real candidates by their entered names");

    assert(consoleErrors.length === 0, "zero console errors on desktop render", JSON.stringify(consoleErrors));
    await page.screenshot({ path: path.join(reviewDir, "desktop-1280.png"), fullPage: true });

    const page375 = await browser.newPage({ viewport: { width: 375, height: 800 } });
    const consoleErrors375 = [];
    page375.on("console", (msg) => { if (msg.type() === "error") consoleErrors375.push(msg.text()); });
    await page375.goto(`http://127.0.0.1:${PORT}/index.html`);
    await page375.waitForSelector("#weights-form");
    const overflow = await page375.evaluate(() =>
      Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - document.documentElement.clientWidth
    );
    assert(overflow <= 1, "no horizontal overflow at 375px viewport", "overflow=" + overflow + "px");
    assert(consoleErrors375.length === 0, "zero console errors on mobile render", JSON.stringify(consoleErrors375));
    await page375.screenshot({ path: path.join(reviewDir, "mobile-375.png"), fullPage: true });
    await page375.close();

    await page.close();
  } finally {
    await browser.close();
    server.close();
  }

  console.log(`\n${passed} passed, ${failed} failed.`);
  if (failed > 0) process.exitCode = 1;
}

main();
