"""A TTL-bounded "this server is handing off to the next one" signal,
ported directly from the real `packages/core/src/codemode/
handoff-signal.ts` in anomalyco/opencode (read in full during the
original round -- see /notes/opencode-codemode-handoff-analysis.md).

This is a SEPARATE concern from the rest of `handoff.py`, on purpose,
matching the real source: `handoff.py`'s `park_for_restart`/
`discard_parked` are about what happens to a call ALREADY in flight
when the process dies. `ServerHandoff` is about whether a BRAND NEW
call should even be allowed to *start* while a restart is imminent --
and the real source gives those two situations genuinely different,
easily-confused advice:

  - A call already running, now backgrounded: "Don't poll, sleep, or
    run it again" (DONT_POLL_TEMPLATE, in handoff.py) -- re-running it
    would duplicate real, already-in-flight work.
  - A call that never started at all, refused during a handoff window:
    "Run it again after the restart" (REFUSED_MESSAGE, here) -- nothing
    happened yet, so retrying is not only safe, it's the correct thing
    to do.

The real `ServerHandoff` is "Set by the persistent PTY handoff endpoint
whether or not a process daemon exists, so a script with no terminals
is still saved instead of being interrupted" -- i.e. it's raised
proactively ahead of an orchestrated restart, not only in reaction to
one already happening.
"""

from __future__ import annotations

import time
from typing import Callable


DEFAULT_TTL_SECONDS = 120.0

REFUSED_MESSAGE = (
    "The server is restarting, so this script was not started. "
    "Run it again after the restart."
)


class HandoffRefused(Exception):
    """Raised when a new call is attempted while a restart handoff
    signal is active. The call was never started at all -- no job row,
    no thread, nothing to park or resume."""


class ServerHandoff:
    """Visible-for-testing clock injection matches the real source's own
    stated design ("Visible for tests so the clock and lifetime can be
    controlled")."""

    def __init__(self, ttl_seconds: float = DEFAULT_TTL_SECONDS, now: Callable[[], float] = time.monotonic):
        self._ttl = ttl_seconds
        self._now = now
        self._expires_at = 0.0

    def begin(self) -> None:
        """Starts a handoff whose signal stays active until it expires
        or is cleared."""
        self._expires_at = self._now() + self._ttl

    def clear(self) -> None:
        self._expires_at = 0.0

    def active(self) -> bool:
        return self._now() < self._expires_at
