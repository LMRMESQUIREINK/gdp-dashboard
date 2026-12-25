"""
price_drift_check -- a scoped follow-up to pitch_cost_check.py, closing
the one gap its own README named rather than built: this project's
Blotato finding records a web-verified price ("$29/month minimum for
MCP access", /notes/contentskills-pitch-analysis.md) as a fixed fact at
one point in time. A vendor's real price can change after that; nothing
in this build re-checks it.

This does NOT crawl the live page automatically on a schedule -- that
was explicitly cut in pitch_cost_check's own README, for a real,
checked reason: this sandbox's egress proxy currently refuses
blotato.com outright (a 403 CONNECT-tunnel refusal at the proxy, and a
DNS-level ENOTFOUND failure from the WebFetch path -- both confirmed
directly, not assumed, the same day this module was written). What
this gives instead: a real `fetch_page_text()` that tries the real
network path and fails with a typed, clean `FetchUnavailable` instead
of a raw exception or a silent guess, plus a real comparison function
that a human (or a future round, once egress allows it, or run from
outside this sandbox) can run against freshly-fetched page text to see
whether a recorded price claim has drifted.
"""
from __future__ import annotations

import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import date

# Matches a dollar-per-month price statement, e.g. "$29/month",
# "$29 per month", "$29.00/mo" -- deliberately narrower than
# pitch_cost_check.PAID_SIGNAL_RE's broader paid-signal regex, since
# this module's one job is extracting the actual number, not just
# detecting that *some* paid signal exists.
PRICE_RE = re.compile(
    r"\$(\d+(?:\.\d{1,2})?)\s*(?:/|per\s+)\s*(?:mo\b|month)",
    re.IGNORECASE,
)


class FetchUnavailable(Exception):
    """Raised when the live page genuinely couldn't be fetched -- never
    silently swallowed, and never a reason to fall back to a guessed or
    remembered price."""


@dataclass(frozen=True)
class RecordedClaim:
    feature: str
    price_text: str  # e.g. "$29/month" -- exactly as recorded
    recorded_on: str  # ISO date string, e.g. "2026-11-28"
    source_note: str  # where/how this was verified, for a human to re-check


VERDICT_CONFIRMED = "CONFIRMED"
VERDICT_DRIFTED = "DRIFTED"
VERDICT_NOT_FOUND = "NOT_FOUND"


@dataclass(frozen=True)
class DriftResult:
    claim: RecordedClaim
    verdict: str
    current_prices_found: list[str] = field(default_factory=list)


def extract_prices(page_text: str) -> list[str]:
    """Every distinct dollar-per-month price statement found in the
    text, in the order first seen, deduplicated. Deliberately reports
    ALL matches rather than guessing which one is "the cheapest plan
    with API access" -- that judgment needs reading the surrounding
    plan-name context, which a human (or a future round) should do
    against the real rendered page, not something this module should
    fabricate from text alone."""
    seen: list[str] = []
    for m in PRICE_RE.finditer(page_text):
        amount = m.group(1)
        if amount not in seen:
            seen.append(amount)
    return seen


def check_price_drift(claim: RecordedClaim, current_page_text: str) -> DriftResult:
    """Compares a previously-recorded price claim against freshly-
    fetched page text. Three outcomes:
      - CONFIRMED: the recorded number still appears as a $/month price
        on the current page.
      - DRIFTED: the current page has $/month prices, but none of them
        match the recorded number -- the vendor's real pricing changed.
      - NOT_FOUND: the current page has no $/month price statement at
        all -- either the page structure changed (plans now priced
        differently, e.g. annual-only) or this isn't actually the
        pricing page; either way, a human needs to look, not this
        module guessing.
    """
    recorded_amount_match = PRICE_RE.search(claim.price_text)
    recorded_amount = recorded_amount_match.group(1) if recorded_amount_match else None

    current_prices = extract_prices(current_page_text)

    if not current_prices:
        return DriftResult(claim, VERDICT_NOT_FOUND, current_prices)

    if recorded_amount is not None and recorded_amount in current_prices:
        return DriftResult(claim, VERDICT_CONFIRMED, current_prices)

    return DriftResult(claim, VERDICT_DRIFTED, current_prices)


def fetch_page_text(url: str, timeout: float = 10.0) -> str:
    """Attempts a real HTTP GET and returns the raw response text.
    Raises FetchUnavailable (never a bare urllib exception, never a
    silent empty string) on any failure -- this sandbox's egress proxy
    is confirmed, as of this module's own writing, to refuse
    blotato.com outright (a 403 at the CONNECT-tunnel level), so this
    will fail here every time it's actually called; it's written for
    a context (a different sandbox, a later round once egress allows
    it, or a human running this file directly) where it can succeed."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError) as exc:
        raise FetchUnavailable(f"could not fetch {url}: {exc}") from exc


BLOTATO_CLAIM = RecordedClaim(
    feature="Blotato",
    price_text="$29/month",
    recorded_on="2026-11-28",
    source_note=(
        "Web-verified during /notes/contentskills-pitch-analysis.md: "
        "no permanent free tier with API/MCP access; a card-required "
        "7-day trial; API/MCP access starts on the $29/month Starter "
        "plan. Re-check this by fetching https://www.blotato.com/pricing "
        "once egress to blotato.com is available, then run "
        "check_price_drift(BLOTATO_CLAIM, <fetched text>)."
    ),
)


def _format_result(result: DriftResult) -> str:
    lines = [
        f"feature: {result.claim.feature}",
        f"recorded: {result.claim.price_text} (on {result.claim.recorded_on})",
        f"verdict: {result.verdict}",
    ]
    if result.current_prices_found:
        lines.append(f"prices currently on the page: {', '.join('$' + p + '/mo' for p in result.current_prices_found)}")
    else:
        lines.append("no $/month price statement found on the current page")
    if result.verdict == VERDICT_DRIFTED:
        lines.append(
            f"DRIFT: the recorded ${result.claim.price_text} no longer matches "
            "any current price -- the analysis/build fixtures citing this "
            "number should be re-checked and updated."
        )
    elif result.verdict == VERDICT_NOT_FOUND:
        lines.append(
            "UNCLEAR: the page has no $/month statement at all -- either its "
            "structure changed or this wasn't the pricing page; check by eye "
            "before concluding anything about drift."
        )
    return "\n".join(lines)


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 2 and sys.argv[1] == "--try-fetch":
        # Demonstrates the real, currently-blocked path rather than a mock.
        try:
            text = fetch_page_text("https://www.blotato.com/pricing")
            result = check_price_drift(BLOTATO_CLAIM, text)
            print(_format_result(result))
        except FetchUnavailable as exc:
            print(f"FETCH_UNAVAILABLE: {exc}")
            print(
                "This sandbox's egress proxy refuses blotato.com as of "
                f"{date.today().isoformat()} -- confirmed directly, not assumed. "
                "Re-run this from an environment where the host is reachable."
            )
            sys.exit(2)
    elif len(sys.argv) == 3:
        with open(sys.argv[2], encoding="utf-8") as f:
            text = f.read()
        claim = BLOTATO_CLAIM if sys.argv[1] == "blotato" else None
        if claim is None:
            print(f"unknown claim key: {sys.argv[1]!r} (known: blotato)")
            sys.exit(2)
        print(_format_result(check_price_drift(claim, text)))
    else:
        print(__doc__)
        print("Usage:")
        print("  python3 price_drift_check.py --try-fetch")
        print("  python3 price_drift_check.py blotato <path-to-fetched-page-text>")
        sys.exit(2)
