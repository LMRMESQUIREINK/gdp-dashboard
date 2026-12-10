"""Tests for price_drift_check.py.

Run with: python3 test_price_drift_check.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from price_drift_check import (
    BLOTATO_CLAIM,
    VERDICT_CONFIRMED,
    VERDICT_DRIFTED,
    VERDICT_NOT_FOUND,
    FetchUnavailable,
    check_price_drift,
    extract_prices,
    fetch_page_text,
)

FAILURES: list[str] = []


def check(label: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {label}" + (f" -- {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(label)


def main() -> None:
    # === extract_prices: the basic parsing primitive =====================
    print("=== extract_prices ===")
    check("finds a simple $X/month price",
          extract_prices("Starter plan: $29/month") == ["29"])
    check("finds '$X per month' phrasing too",
          extract_prices("costs $29 per month for API access") == ["29"])
    check("finds '$X.XX/mo' with cents",
          extract_prices("Pro: $19.99/mo") == ["19.99"])
    check("dedupes repeated mentions of the same price",
          extract_prices("$29/month now, $29/month later") == ["29"])
    check("finds multiple distinct plan prices in order",
          extract_prices("Starter $29/month, Growth $79/month") == ["29", "79"])
    check("returns empty list when no price is present",
          extract_prices("This plan has no stated monthly price.") == [])
    check("does not match a bare dollar amount with no /month unit",
          extract_prices("A one-time fee of $29 applies.") == [])

    # === check_price_drift against the real recorded Blotato claim ======
    print("\n=== check_price_drift: the real recorded claim ===")
    confirmed = check_price_drift(BLOTATO_CLAIM, "Starter: $29/month -- includes API and MCP access.")
    check("an unchanged current price is CONFIRMED",
          confirmed.verdict == VERDICT_CONFIRMED, detail=str(confirmed))
    check("CONFIRMED still reports the current prices found",
          confirmed.current_prices_found == ["29"])

    drifted = check_price_drift(BLOTATO_CLAIM, "Starter: $39/month -- includes API and MCP access.")
    check("a changed current price is DRIFTED",
          drifted.verdict == VERDICT_DRIFTED, detail=str(drifted))
    check("DRIFTED reports the new price that was actually found",
          drifted.current_prices_found == ["39"])

    not_found = check_price_drift(BLOTATO_CLAIM, "Contact sales for pricing. No monthly rate is listed here.")
    check("a page with no $/month statement at all is NOT_FOUND, not DRIFTED",
          not_found.verdict == VERDICT_NOT_FOUND, detail=str(not_found))
    check("NOT_FOUND reports zero current prices",
          not_found.current_prices_found == [])

    # === A real multi-plan page: this module reports every price found,
    # it never guesses which one is "the floor" ==========================
    print("\n=== Multi-plan page: reports every price, picks none ===")
    multi = check_price_drift(
        BLOTATO_CLAIM,
        "Free: $0/month (no API access). Starter: $29/month (API + MCP). "
        "Growth: $79/month. Enterprise: contact us.",
    )
    check("the recorded $29 is still found among several plan prices -> CONFIRMED",
          multi.verdict == VERDICT_CONFIRMED, detail=str(multi))
    check("all three numeric prices on the page are reported, not just the matching one",
          multi.current_prices_found == ["0", "29", "79"], detail=str(multi))

    # === fetch_page_text: the real, currently-blocked network path ======
    # This sandbox's egress proxy is confirmed (as of this build's own
    # writing) to refuse blotato.com outright. This test proves the
    # failure surfaces as a clean, typed FetchUnavailable -- never a raw
    # urllib traceback, never a silent empty string pretending to be a
    # successful fetch.
    print("\n=== fetch_page_text: the real blocked-egress path ===")
    try:
        fetch_page_text("https://www.blotato.com/pricing", timeout=8.0)
        check("fetching blotato.com either succeeds or raises FetchUnavailable",
              False, detail="fetch unexpectedly succeeded -- egress may now be open; "
                             "re-check BLOTATO_CLAIM against the real current page")
    except FetchUnavailable as exc:
        check("a genuinely blocked/unreachable host raises FetchUnavailable, not a raw exception",
              True)
        check("the FetchUnavailable message names the URL that failed",
              "blotato.com" in str(exc), detail=str(exc))

    check("fetch_page_text raises FetchUnavailable (never returns silently) for a "
          "bogus host that can never resolve",
          _raises_fetch_unavailable("https://this-host-does-not-exist.invalid/"))

    # === A real CLI round trip against a real fixture file ===============
    print("\n=== A real CLI round trip ===")
    tmp_dir = Path(__file__).parent / "fixtures"
    drifted_fixture = tmp_dir / "_tmp_drifted_pricing_page.txt"
    drifted_fixture.write_text("Starter: $35/month for API access.", encoding="utf-8")
    try:
        proc = subprocess.run(
            [sys.executable, "price_drift_check.py", "blotato", str(drifted_fixture)],
            capture_output=True, text=True, cwd=Path(__file__).parent,
        )
        check("the CLI runs cleanly against a real file and reports DRIFTED",
              "DRIFTED" in proc.stdout, detail=proc.stdout)
        check("the CLI exits 0 (reporting is informational, not a pass/fail gate)",
              proc.returncode == 0, detail=f"stdout={proc.stdout!r} stderr={proc.stderr!r}")
    finally:
        drifted_fixture.unlink(missing_ok=True)

    proc_unknown = subprocess.run(
        [sys.executable, "price_drift_check.py", "not-a-real-claim", "/dev/null"],
        capture_output=True, text=True, cwd=Path(__file__).parent,
    )
    check("an unknown claim key gives a clean error, not a traceback",
          "unknown claim key" in proc_unknown.stdout and proc_unknown.returncode == 2,
          detail=proc_unknown.stdout)

    print(f"\n{'='*60}")
    if FAILURES:
        print(f"{len(FAILURES)} CHECK(S) FAILED: {FAILURES}")
        sys.exit(1)
    print("ALL CHECKS PASSED")


def _raises_fetch_unavailable(url: str) -> bool:
    try:
        fetch_page_text(url, timeout=5.0)
        return False
    except FetchUnavailable:
        return True


if __name__ == "__main__":
    main()
