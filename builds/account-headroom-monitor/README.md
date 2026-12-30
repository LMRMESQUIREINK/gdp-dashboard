# Account Headroom Monitor

A standalone, dependency-free Python reimplementation of the real
multi-account subscription-usage monitoring rules documented in
`omacom/omarchy`'s AI-agents manual page (`manual/32-ai.md`) -- full
analysis in `/notes/week26-oss-repos-analysis.md`.

Omarchy (DHH's Linux distribution) lets a developer sign in to several
subscription accounts for the same AI coding-agent provider at once
(a personal Claude plan and a work one, say) and switch between them.
Its manual states three specific, checkable rules for how that
monitoring behaves -- reproduced here as enforced code, not just
documentation:

## The three rules

1. **Notify, never auto-switch.** "Omarchy notifies you when the
   active account passes 95% of a limit, and clicking the
   notification switches to the account with the most headroom. It
   never switches on its own." `notify()` only ever recommends a
   target -- nothing in this module has any way to mutate which
   account is active, and `test_notify_never_mutates_any_account`
   proves it by checking the input accounts are bit-for-bit unchanged
   after the call, backed structurally by every `AccountUsage` being
   a frozen dataclass.
2. **Adaptive polling near the threshold.** "While an active account
   is within 15 points of its threshold (80% at the default), its
   limits are checked every three minutes rather than every 15."
   `polling_interval_seconds()` reproduces this exactly: at the
   default 95% threshold and 15-point margin, the fast 3-minute
   window starts precisely at 80% usage, matching the manual's own
   worked example to the point.
3. **When every account is out of room, say which frees up first.**
   "If every account is over the threshold, you'll hear about it
   once, along with which account frees up first." `notify()`'s
   `ALL_OVER` outcome and `soonest_to_free_up()` implement this,
   ordered by each account's own reset time.

```python
from headroom_monitor import AccountUsage, notify

personal = AccountUsage("personal", used=96, limit=100, reset_at=100)
work = AccountUsage("work", used=10, limit=100, reset_at=200)

result = notify(personal, [personal, work])
# NotifyOutcome.SWITCH_RECOMMENDED, target=work
```

## The "most headroom" rule compares percentages, not raw counts

`most_headroom()` matches what the real panel actually shows (a
percentage meter per account, not a raw token count): a small-plan
account at 80% used (20 units left) correctly loses to a big-plan
account at 10% used (50 units left) in absolute terms, but a small
account with *more remaining percentage* correctly wins over a big
account with less -- `test_picks_the_account_with_most_fractional_
headroom_not_most_raw_headroom` proves the comparison is fraction-based,
not unit-based, with a fixture deliberately built so the two orderings
disagree.

## Checked `/builds/` first

`ai-system-design-toolkit/provider_breaker.py` is a failure-triggered
circuit breaker, not usage-based. `policy-control-plane/
policy/token_budget_gateway.py` enforces hard per-request/day/month
token caps for one account, with no concept of several accounts or a
"switch to whichever has more room" recommendation. Nothing in this
project does multi-account headroom comparison, adaptive polling
proximity to a threshold, or a notify-only (never-auto-switch)
design.

## Proven

```bash
python3 -m unittest test_headroom_monitor -v
```

**20/20 tests pass**, including:

- Headroom reported honestly even when negative (a provider reporting
  usage past its own stated limit), never silently clamped to zero.
- `most_headroom()`'s percentage-vs-raw-count discrimination case.
- `soonest_to_free_up()`'s earliest-reset-wins rule, with ties broken
  by more headroom.
- The exact 80%-start fast-polling boundary from the manual's own
  worked numbers (95% threshold, 15-point margin), including the
  one-unit-under-the-boundary and exactly-at-the-boundary cases.
- A single-account-over-threshold case correctly falling through to
  `ALL_OVER` rather than ever recommending switching an account to
  itself.
- `notify()`'s proven lack of any mutating side effect.

No bug found in this round's build, stated plainly rather than
manufactured.

## Deliberately not built

- The real per-provider usage-fetching/polling loop itself (`omarchy
  agent usage update`, a real system cron-like job hitting each
  provider's own usage endpoint every 15 or 3 minutes) -- this module
  is the decision logic that loop would call, not the loop or any
  live provider integration.
- The cross-machine usage-sync feature ("the panel can even merge
  usage from your other machines via a synced folder") -- a real but
  separate distributed-sync concern, out of scope for the monitoring
  rules themselves.
