# ═══════════════════════════════════════════════════════════════
#  ♛  RUTHLESS TRADING GOLD  ♛
#  ───────────────────────────────────────────────────────────
#  Wires /builds/contextual-bandit-router/'s real Thompson-sampling
#  bandit (bandit_router.py) and failure-classification dispatch
#  table (failure_classifier.py) into ask_jarvis()'s single Anthropic
#  API call in jarvis_orchestrator.py. Both source files are copied
#  in UNMODIFIED, same cross-build convention as every other
#  interface in this project (prop_firm_*.py into trading-jarvis,
#  memory_layer.py/persistence.py into jarvis_memory.py).
# ═══════════════════════════════════════════════════════════════
"""Model-level fallback router for ask_jarvis()'s Anthropic API call.

This is a FIFTH, independent layer -- it governs WHICH model answers a
request, sitting UNDER the four existing tool categories (symbol
trading, prop-firm sizing, session memory, codebase impact). It is not
a tool Claude calls; it wraps the one client.messages.create() call
ask_jarvis() already makes.

WHY THIS WIRING IS NOT A LITERAL PORT OF THE REAL freellmapi SEMANTICS
    bandit_router.py/failure_classifier.py were built from freellmapi,
    a router spreading requests across MANY providers, each with its
    OWN multiple API keys. jarvis_orchestrator.py has exactly ONE
    provider (Anthropic) and exactly ONE API key (ANTHROPIC_API_KEY)
    shared by every candidate model. That collapses two of the real
    table's distinctions that don't apply here, both stated plainly
    rather than silently assumed:

    1. "other_usable_keys_remain" is always False -- there is only one
       key, so the asterisk-suppression rule in failure_classifier.
       classify() never fires here (every penalty applies at full
       weight, never suppressed for a nonexistent spare key).

    2. A failure whose real skip_scope is KEY, PLATFORM, or
       KEY_ALL_MODELS_ON_PLATFORM_AND_PLATFORM (401 invalid key, 402
       payment required, 403 account suspended, 429 transient
       rate-limit, 5xx/timeout/transport) is a failure of the ONE
       shared key or the ONE shared platform -- retrying a DIFFERENT
       candidate model under that same key/platform would just hit
       the identical problem again. For those scopes this router does
       NOT fall back to another candidate; it re-raises immediately,
       and does not penalize the attempted model's own reliability
       score (the model wasn't at fault). Only MODEL and MODEL_AND_KEY
       scoped failures (403 model forbidden, 429 daily exhausted,
       context too large, response_format ignored) are genuinely
       model-specific here -- Anthropic can restrict, retire, or
       exhaust one model's quota independently of the others under the
       same key -- so only those two scopes trigger a real fallback to
       the next-ranked candidate.

    3. Anthropic's SDK exception types don't distinguish "429 daily
       exhausted" from "429 transient rpm/tpm" the way freellmapi's
       own multi-provider responses do -- both surface as the single
       RateLimitError type. This build's own choice, stated here
       rather than guessed silently: a RateLimitError is treated as
       RATE_LIMITED_TRANSIENT (key/platform scoped, no fallback)
       UNLESS the response's Retry-After header is longer than
       DAILY_EXHAUSTED_RETRY_AFTER_THRESHOLD_SECONDS, in which case
       it's treated as DAILY_EXHAUSTED (model+key scoped, triggers
       fallback) -- a heuristic, not something confirmed from either
       source.

    4. Empty-completion handling is also adapted: the real table scopes
       it KEY-only (exempt until 3 in a row on the SAME key). Since
       every candidate model shares the one key here, "the key is
       empty-prone" is meaningless at key granularity -- an Anthropic
       response truncated at max_tokens with no usable text/tool_use
       content is far more plausibly a property of the MODEL (it spent
       its token budget reasoning instead of answering) than the key.
       This router tracks the streak per MODEL instead of per key, and
       once lifted (3 in a row), it IS treated as model-scoped and
       triggers a real fallback -- an explicit adaptation, not a
       literal reproduction of the real per-key rule.

WHAT NOTHING HERE FAKES
    - No throughput/TTFB/intelligence-tier telemetry exists for these
      models in this build, so ranking uses ONLY the reliability axis
      (a Thompson-sampled Beta posterior per model) -- the real
      three-axis combine_score() in bandit_router.py is deliberately
      NOT reused in full; only reliability_posterior()/sample_beta()
      are, since fabricating speed/intelligence inputs with no real
      data behind them would be worse than not scoring those axes at
      all.
    - Reliability counts persist across separate process runs (a tiny
      JSON file, defaulting to a path next to this file) -- they
      represent a standing belief worth keeping, and ONLY when there
      are at least two candidates to actually rank between: with the
      default single-candidate setup (no JARVIS_MODEL_FALLBACKS),
      persistence is skipped entirely rather than writing a file with
      no behavioral effect -- which is exactly the setup every default
      deployment and every existing mocked-client test in this project
      runs with, so running those tests never leaves a state file
      behind. Model-bench cooldowns (ModelBenchTracker) and the empty-
      completion streak tracker do NOT persist -- they're in-memory,
      per-process, a real and stated limitation: a bench applied
      within one ask_jarvis() call's retry loop does not carry over to
      the NEXT separate CLI invocation. No live Anthropic access
      exists in this sandbox to exercise any of this against a real
      API response -- every classification path is proven here against
      a scripted fake client (the same mocked-Anthropic-client
      convention every dispatch-loop test in this project already
      uses), never a live call.

DEFAULT BEHAVIOR IS UNCHANGED UNLESS OPTED IN
    With no JARVIS_MODEL_FALLBACKS set, the candidate list is exactly
    [MODEL] (today's single hardcoded model) -- the router always picks
    that one candidate and, on any classified failure, has nothing left
    to fall back to, so it re-raises exactly as the unwrapped
    client.messages.create() call already did. Set
    JARVIS_MODEL_FALLBACKS to a comma-separated list of additional
    model ids to actually get fallback behavior.
"""

from __future__ import annotations

import json
import os
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, TypeVar

import anthropic

import sys as _sys

_sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "contextual-bandit-router"))

from bandit_router import reliability_posterior, sample_beta  # noqa: E402
from failure_classifier import (  # noqa: E402
    ErrorKind,
    SkipScope,
    classify,
    ModelBenchTracker,
    EmptyCompletionTracker,
)

T = TypeVar("T")

DEFAULT_STATE_PATH = Path(__file__).resolve().parent / "jarvis_model_router_state.json"

# This build's own heuristic -- see module docstring point 3. Anthropic
# gives no structural way to tell "daily quota exhausted" from
# "transient rpm/tpm limit" from the exception type alone.
DAILY_EXHAUSTED_RETRY_AFTER_THRESHOLD_SECONDS = 3600.0

# Only these two real skip_scopes are genuinely model-specific under a
# single shared key/platform -- see module docstring point 2.
_ACTIONABLE_SKIP_SCOPES = {SkipScope.MODEL, SkipScope.MODEL_AND_KEY}

# Real Anthropic SDK exception type -> the already-built ErrorKind
# taxonomy. This mapping is this build's own, not sourced from either
# freellmapi or Anthropic's own docs -- see module docstring.
_EXCEPTION_KIND_MAP: dict[type, ErrorKind] = {
    anthropic.AuthenticationError: ErrorKind.INVALID_KEY,
    anthropic.PermissionDeniedError: ErrorKind.MODEL_FORBIDDEN,
    anthropic.NotFoundError: ErrorKind.MODEL_FORBIDDEN,
    anthropic.RequestTooLargeError: ErrorKind.CONTEXT_TOO_LARGE,
    anthropic.RateLimitError: ErrorKind.RATE_LIMITED_TRANSIENT,  # see classify_exception()
    anthropic.OverloadedError: ErrorKind.SERVER_ERROR,
    anthropic.ServiceUnavailableError: ErrorKind.SERVER_ERROR,
    anthropic.InternalServerError: ErrorKind.SERVER_ERROR,
    anthropic.APITimeoutError: ErrorKind.SERVER_ERROR,
    anthropic.APIConnectionError: ErrorKind.SERVER_ERROR,
}


def _retry_after_seconds(exc: Exception) -> float | None:
    """Reads the real Retry-After response header off an Anthropic
    APIStatusError, if present and numeric. Returns None for any
    exception with no response (e.g. APIConnectionError) or a
    non-numeric/missing header -- never raises."""
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None)
    if headers is None:
        return None
    raw = headers.get("retry-after")
    if raw is None:
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def classify_exception(exc: Exception) -> ErrorKind | None:
    """Maps a real Anthropic SDK exception to an ErrorKind, or None if
    this build has no principled mapping for it (e.g. a plain
    BadRequestError from a malformed tool schema) -- callers must treat
    None as "can't act on this intelligently," not guess a row for it.

    The real Retry-After response header, when present on a
    RateLimitError, is read ONLY to split it between
    RATE_LIMITED_TRANSIENT and DAILY_EXHAUSTED (module docstring point
    3); every other mapping ignores it.
    """
    for exc_type, kind in _EXCEPTION_KIND_MAP.items():
        if isinstance(exc, exc_type):
            if kind is ErrorKind.RATE_LIMITED_TRANSIENT:
                retry_after_seconds = _retry_after_seconds(exc)
                if (
                    retry_after_seconds is not None
                    and retry_after_seconds > DAILY_EXHAUSTED_RETRY_AFTER_THRESHOLD_SECONDS
                ):
                    return ErrorKind.DAILY_EXHAUSTED
            return kind
    return None


def response_is_empty_completion(response) -> bool:
    """True if a real Anthropic response came back truncated with no
    usable content -- stop_reason == "max_tokens" and zero text/tool_use
    blocks. Not every model/every truncation is "empty" (a response
    truncated mid-answer with SOME real text isn't treated as empty)."""
    if getattr(response, "stop_reason", None) != "max_tokens":
        return False
    content = getattr(response, "content", None) or []
    for block in content:
        if getattr(block, "type", None) in ("text", "tool_use"):
            text = getattr(block, "text", None)
            if getattr(block, "type", None) == "tool_use" or (text and text.strip()):
                return False
    return True


@dataclass
class _ReliabilityState:
    successes: float = 0.0
    failures: float = 0.0


class ModelExhausted(Exception):
    """Raised when every candidate model was tried and none succeeded."""


class JarvisModelRouter:
    """Thompson-sampled reliability ranking + the real failure-
    classification dispatch table, adapted for one shared Anthropic key
    across several candidate models (see module docstring)."""

    def __init__(
        self,
        candidates: list[str],
        state_path: Path | None = DEFAULT_STATE_PATH,
        rng: random.Random | None = None,
    ) -> None:
        if not candidates:
            raise ValueError("candidates must be non-empty")
        self.candidates = list(candidates)
        self.state_path = state_path
        self._rng = rng if rng is not None else random.Random()
        self._reliability: dict[str, _ReliabilityState] = {
            m: _ReliabilityState() for m in self.candidates
        }
        self._bench = ModelBenchTracker()
        self._empty_streak = EmptyCompletionTracker()
        self._load_state()

    def _load_state(self) -> None:
        # With exactly one candidate there is nothing to rank or
        # remember -- persisting would be pure file-write overhead with
        # zero behavioral effect, and it's what every default
        # deployment (JARVIS_MODEL_FALLBACKS unset) and every existing
        # mocked-client test in this project runs with. Skip entirely
        # rather than leaving a state file behind for no reason.
        if len(self.candidates) <= 1:
            return
        if self.state_path is None or not self.state_path.exists():
            return
        try:
            data = json.loads(self.state_path.read_text())
        except (json.JSONDecodeError, OSError):
            return
        for model_id, counts in data.get("reliability", {}).items():
            if model_id in self._reliability:
                self._reliability[model_id] = _ReliabilityState(
                    successes=float(counts.get("successes", 0.0)),
                    failures=float(counts.get("failures", 0.0)),
                )

    def _save_state(self) -> None:
        if len(self.candidates) <= 1 or self.state_path is None:
            return
        payload = {
            "reliability": {
                m: {"successes": s.successes, "failures": s.failures}
                for m, s in self._reliability.items()
            }
        }
        try:
            self.state_path.write_text(json.dumps(payload, indent=2))
        except OSError:
            pass

    def rank_candidates(self, now) -> list[str]:
        """Thompson-sample a reliability score per non-benched candidate
        and rank descending. If every candidate is currently benched,
        falls back to ranking all of them anyway -- this router never
        leaves zero usable candidates (demote, never fully exclude)."""
        usable = [m for m in self.candidates if not self._bench.is_benched(m, now)]
        pool = usable if usable else list(self.candidates)
        scored = []
        for model_id in pool:
            s = self._reliability[model_id]
            posterior = reliability_posterior(s.successes, s.failures)
            scored.append((sample_beta(posterior.alpha, posterior.beta, self._rng), model_id))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [model_id for _, model_id in scored]

    def call(self, make_request: Callable[[str], T], now) -> T:
        """Tries ranked candidates in order. On a MODEL/MODEL_AND_KEY
        scoped failure (or a lifted empty-completion streak), benches
        that model and tries the next. On any other classified failure,
        re-raises immediately without trying another candidate -- see
        module docstring point 2. Raises ModelExhausted if every
        candidate was tried and none succeeded."""
        last_exc: Exception | None = None
        tried_any = False
        for attempt_index, model_id in enumerate(self.rank_candidates(now)):
            if self._bench.is_benched(model_id, now) and not self._bench.try_probe(model_id, now):
                continue
            tried_any = True
            try:
                response = make_request(model_id)
            except Exception as exc:  # noqa: BLE001 - classify, then decide
                kind = classify_exception(exc)
                if kind is None:
                    self._save_state()
                    raise
                classification = classify(kind, other_usable_keys_remain=False)
                if classification.skip_scope in _ACTIONABLE_SKIP_SCOPES:
                    self._reliability[model_id].failures += 1.0
                    self._bench.record_failure(model_id, "the-only-key", kind, now)
                    last_exc = exc
                    continue
                # KEY/PLATFORM-scoped: the shared key/platform is the
                # problem, not this model -- no point trying another
                # candidate, and this model's own score is untouched.
                self._save_state()
                raise
            else:
                if response_is_empty_completion(response):
                    lifted = self._empty_streak.record(model_id, "the-only-key", True)
                    if lifted:
                        self._reliability[model_id].failures += 1.0
                        self._bench.record_failure(
                            model_id, "the-only-key", ErrorKind.MODEL_FORBIDDEN, now
                        )
                        last_exc = RuntimeError(
                            f"{model_id} returned 3 consecutive empty/truncated completions"
                        )
                        continue
                    # Still within the exempt streak: accept this
                    # truncated response as-is -- the real table's own
                    # "exempt" treatment (model_penalty=0, doesn't count
                    # for limit learning), so neither a success nor a
                    # failure. Return WITHOUT resetting the streak
                    # tracker (a bug caught by this build's own test
                    # suite on the first real run: calling record(...,
                    # False) unconditionally right after record(...,
                    # True) erased the very streak just recorded, so a
                    # model could never actually reach 3 in a row).
                    self._save_state()
                    return response
                self._empty_streak.record(model_id, "the-only-key", False)
                self._reliability[model_id].successes += 1.0
                self._save_state()
                return response
        self._save_state()
        if not tried_any:
            raise ModelExhausted("every candidate model is currently benched")
        raise ModelExhausted(
            f"every candidate model failed; last error: {last_exc}"
        ) from last_exc


def candidates_from_env(primary_model: str) -> list[str]:
    """[primary_model] plus whatever JARVIS_MODEL_FALLBACKS adds, with
    duplicates removed and the primary always first. Unset/empty env ->
    [primary_model] alone, i.e. today's exact single-model behavior."""
    fallbacks = [
        m.strip()
        for m in os.getenv("JARVIS_MODEL_FALLBACKS", "").split(",")
        if m.strip()
    ]
    seen = {primary_model}
    ordered = [primary_model]
    for m in fallbacks:
        if m not in seen:
            seen.add(m)
            ordered.append(m)
    return ordered
