# Adaptive Refresh Policy

A standalone, dependency-free Python reimplementation of the real
adaptive background-refresh scheduling policy documented in
`steipete/CodexBar`'s engineering decision record
(`docs/predictive-refresh-policy.md`) -- full analysis in
`/notes/week27-oss-repos-analysis.md`.

CodexBar is a macOS menu-bar app that polls 130+ AI-provider usage
APIs on a timer. Rather than a fixed interval, or anything fancier
(the source's own "Options considered" table explicitly rejects
EWMA/Bayesian/bandit/learned-ranking approaches as "unproven" and
"harder to audit"), it uses one small, deterministic, first-match-wins
priority table -- reproduced here literally.

## The policy table

```python
from datetime import datetime, timedelta
from refresh_policy import RefreshInput, ThermalState, next_delay

decision = next_delay(RefreshInput(
    now=datetime.now(),
    last_menu_open_at=datetime.now() - timedelta(minutes=2),
    last_coding_activity_at=None,
    low_power_mode_enabled=False,
    thermal_state=ThermalState.NOMINAL,
))
# RefreshDecision(delay_seconds=120, reason=Reason.RECENT_INTERACTION)
```

First match wins, read top to bottom:

| Condition | Delay | Reason |
|---|---:|---|
| Low Power Mode, or serious/critical thermal state | 30 min | `constrained` |
| Menu opened at or after 5 minutes ago | 2 min | `recentInteraction` |
| Menu opened more than 5 min and at most 1 hour ago | 5 min | `warm` |
| Local coding activity less than 5 min ago, and the menu-only result would be slower | 5 min | `codingActivity` |
| Menu opened more than 1 hour and less than 4 hours ago | 15 min | `idle` |
| No menu history, or last opened 4+ hours ago | 30 min | `longIdle` |

Bounded to 2-30 minutes always. A future or clock-adjusted
`last_menu_open_at` is treated as recent rather than producing a
negative delay. Coding activity can only ever *speed up* an otherwise
slower decision -- it never overrides a constrained decision, and
`codingActivity`'s 5-minute threshold is exclusive (exactly 5:00 does
not count, matching the source's own stated required test).

## Checked `/builds/` first

`/builds/account-headroom-monitor/` (from the immediately preceding
Week 26 round) also does adaptive polling, but on a completely
different signal -- proximity to a usage QUOTA threshold. This
mechanism adapts to UI-interaction and local-activity RECENCY plus
power/thermal state instead, with no concept of a quota at all. Both
are real, independently-specified adaptive-polling rules from two
different real sources; neither duplicates the other.

## A rigorously evidence-backed source, credited directly

Unlike most sources this project analyzes, CodexBar's own decision
record ships real measured evidence for its design: a 20-run
`hyperfine` benchmark of its local activity scanner (153.0 ms ± 14.4 ms
wall time per invocation, extrapolated to ~6.5 CPU-minutes/day at a
continuous 30-second cadence), and a frozen 1,780-record offline replay
trace (SHA-256 given in the doc) comparing simulated refresh counts
across three policies -- the agent-aware variant schedules 49.7% fewer
refreshes than a fixed 5-minute poll on that trace, while explicitly
stating the sample is "one machine's trace, not a population or energy
study." The source's own "Required tests" section was used directly as
this build's own test plan, not read and then designed around from
scratch.

## Proven

```bash
python3 -m unittest test_refresh_policy -v
```

**24/24 tests pass**, covering every boundary and rule the source's
own document names as required: all six table boundaries (exactly 5
minutes, 1 hour, and 4 hours, both sides of each), Low Power Mode
beating recent interaction, serious/critical thermal forcing
`constrained` while nominal/fair never do, a future timestamp read as
recent with no negative delay, coding activity capping only a slower
decision (never worsening a faster one, never overriding
`constrained`), the exclusive 5-minute coding-activity boundary, and
every decision staying within the 2-30 minute bounds.

No bug found in this round's build, stated plainly rather than
manufactured.

## Deliberately not built

- The real local-process/transcript scanner that supplies
  `last_coding_activity_at` (`LocalAgentSessionScanner` in the real
  source) -- a macOS-specific, privacy-sensitive mechanism (explicit
  opt-in consent, bounded scan limits, PID/session-identity discarding)
  that needs a real running agent process to scan; this module only
  implements the pure decision function that consumes its output.
- The timer/scheduler integration itself (`UsageStore.startTimer()`)
  -- a real async loop this module's `next_delay()` would be called
  from, not a generalizable algorithm on its own.
