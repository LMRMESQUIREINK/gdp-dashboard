# ═══════════════════════════════════════════════════════════════
#  ♛  RUTHLESS TRADING GOLD  ♛
#  ───────────────────────────────────────────────────────────
#  Tests for jarvis_model_router.py and its wiring into
#  ask_jarvis()'s single client.messages.create() call. No live
#  Anthropic access from this sandbox -- every failure path below is
#  a real anthropic SDK exception TYPE, constructed directly (real
#  httpx2.Request/Response objects), never a live network call.
#
#  Run with: python3 test_jarvis_model_router.py
# ═══════════════════════════════════════════════════════════════
import datetime
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "contextual-bandit-router"))

import anthropic
import httpx2

os.environ.setdefault("ANTHROPIC_API_KEY", "test-key-not-a-real-credential")

from jarvis_model_router import (  # noqa: E402
    JarvisModelRouter,
    ModelExhausted,
    candidates_from_env,
    classify_exception,
    response_is_empty_completion,
)
from failure_classifier import ErrorKind  # noqa: E402

passed = 0
failed = 0


def check(cond, name, detail=""):
    global passed, failed
    if cond:
        print(f"ok   - {name}")
        passed += 1
    else:
        print(f"FAIL - {name}  {detail}")
        failed += 1


def _api_status_error(exc_cls, status_code, headers=None):
    req = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    resp = httpx2.Response(status_code, request=req, headers=headers or {})
    return exc_cls("boom", response=resp, body=None)


def _connection_error():
    req = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    return anthropic.APIConnectionError(request=req)


class _FakeResponse:
    def __init__(self, stop_reason, content):
        self.stop_reason = stop_reason
        self.content = content


class _TextBlock:
    def __init__(self, text):
        self.type = "text"
        self.text = text


class _ToolUseBlock:
    def __init__(self):
        self.type = "tool_use"


# ---------------------------------------------------------------------
# candidates_from_env
# ---------------------------------------------------------------------

os.environ.pop("JARVIS_MODEL_FALLBACKS", None)
check(
    candidates_from_env("claude-opus-5") == ["claude-opus-5"],
    "candidates_from_env with JARVIS_MODEL_FALLBACKS unset returns exactly [primary] -- today's single-model behavior",
)

os.environ["JARVIS_MODEL_FALLBACKS"] = "claude-sonnet-5-5, claude-opus-5"
check(
    candidates_from_env("claude-opus-5") == ["claude-opus-5", "claude-sonnet-5-5"],
    "candidates_from_env puts the primary first and drops a fallback that duplicates it",
)
del os.environ["JARVIS_MODEL_FALLBACKS"]


# ---------------------------------------------------------------------
# classify_exception -- real Anthropic SDK exception types
# ---------------------------------------------------------------------

check(
    classify_exception(_api_status_error(anthropic.AuthenticationError, 401)) == ErrorKind.INVALID_KEY,
    "401 AuthenticationError classifies as INVALID_KEY",
)
check(
    classify_exception(_api_status_error(anthropic.PermissionDeniedError, 403)) == ErrorKind.MODEL_FORBIDDEN,
    "403 PermissionDeniedError classifies as MODEL_FORBIDDEN (this build's own choice, not ACCOUNT_SUSPENDED)",
)
check(
    classify_exception(_api_status_error(anthropic.NotFoundError, 404)) == ErrorKind.MODEL_FORBIDDEN,
    "404 NotFoundError (bad/retired model id) classifies as MODEL_FORBIDDEN",
)
check(
    classify_exception(_api_status_error(anthropic.RequestTooLargeError, 413)) == ErrorKind.CONTEXT_TOO_LARGE,
    "413 RequestTooLargeError classifies as CONTEXT_TOO_LARGE",
)
for exc_cls, code in [
    (anthropic.OverloadedError, 529),
    (anthropic.ServiceUnavailableError, 503),
    (anthropic.InternalServerError, 500),
]:
    check(
        classify_exception(_api_status_error(exc_cls, code)) == ErrorKind.SERVER_ERROR,
        f"{exc_cls.__name__} ({code}) classifies as SERVER_ERROR",
    )
check(
    classify_exception(_connection_error()) == ErrorKind.SERVER_ERROR,
    "APIConnectionError (transport failure, no response at all) classifies as SERVER_ERROR",
)
check(
    classify_exception(_api_status_error(anthropic.BadRequestError, 400)) is None,
    "400 BadRequestError has no principled mapping and classifies as None -- not guessed into a row",
)

# RateLimitError: plain (no Retry-After) -> transient; long Retry-After -> daily-exhausted
check(
    classify_exception(_api_status_error(anthropic.RateLimitError, 429)) == ErrorKind.RATE_LIMITED_TRANSIENT,
    "429 RateLimitError with no Retry-After header classifies as RATE_LIMITED_TRANSIENT",
)
check(
    classify_exception(
        _api_status_error(anthropic.RateLimitError, 429, headers={"retry-after": "60"})
    )
    == ErrorKind.RATE_LIMITED_TRANSIENT,
    "429 RateLimitError with a short Retry-After (60s) still classifies as RATE_LIMITED_TRANSIENT",
)
check(
    classify_exception(
        _api_status_error(anthropic.RateLimitError, 429, headers={"retry-after": "7200"})
    )
    == ErrorKind.DAILY_EXHAUSTED,
    "429 RateLimitError with a long Retry-After (7200s, over the 1h threshold) classifies as DAILY_EXHAUSTED",
)
check(
    classify_exception(
        _api_status_error(anthropic.RateLimitError, 429, headers={"retry-after": "not-a-number"})
    )
    == ErrorKind.RATE_LIMITED_TRANSIENT,
    "a malformed Retry-After header is ignored, not crashed on",
)


# ---------------------------------------------------------------------
# response_is_empty_completion
# ---------------------------------------------------------------------

check(
    response_is_empty_completion(_FakeResponse("max_tokens", [])) is True,
    "stop_reason=max_tokens with zero content blocks is an empty completion",
)
check(
    response_is_empty_completion(_FakeResponse("max_tokens", [_TextBlock("   ")])) is True,
    "stop_reason=max_tokens with only whitespace text is an empty completion",
)
check(
    response_is_empty_completion(_FakeResponse("max_tokens", [_TextBlock("partial answer")])) is False,
    "stop_reason=max_tokens with real (if truncated) text is NOT treated as empty",
)
check(
    response_is_empty_completion(_FakeResponse("max_tokens", [_ToolUseBlock()])) is False,
    "stop_reason=max_tokens with a real tool_use block is NOT treated as empty",
)
check(
    response_is_empty_completion(_FakeResponse("end_turn", [])) is False,
    "a normal end_turn stop_reason is never treated as empty, regardless of content",
)


# ---------------------------------------------------------------------
# JarvisModelRouter.call -- the real fallback/no-fallback distinction
# ---------------------------------------------------------------------

NOW = datetime.datetime(2026, 12, 13, 12, 0, tzinfo=datetime.timezone.utc)


def _single_candidate_router():
    return JarvisModelRouter(["model-a"], state_path=None)


def _two_candidate_router():
    return JarvisModelRouter(["model-a", "model-b"], state_path=None)


# A single-candidate router with no error propagates its own exception,
# never silently swallowed into ModelExhausted.
router = _single_candidate_router()
try:
    router.call(lambda m: (_ for _ in ()).throw(_api_status_error(anthropic.BadRequestError, 400)), NOW)
    check(False, "an unclassifiable exception (None from classify_exception) re-raises as-is", "no exception raised")
except anthropic.BadRequestError:
    check(True, "an unclassifiable exception (None from classify_exception) re-raises as-is, not wrapped")

# A single-candidate router on a successful call returns the response.
router = _single_candidate_router()
ok_response = _FakeResponse("end_turn", [_TextBlock("fine")])
result = router.call(lambda m: ok_response, NOW)
check(result is ok_response, "a successful call on the only candidate returns that response directly")

# KEY/PLATFORM-scoped failure (429 transient, SERVER_ERROR) does NOT
# fall back to a second candidate -- same shared key/platform problem.
router = _two_candidate_router()
calls = []


def _always_rate_limited(model_id):
    calls.append(model_id)
    raise _api_status_error(anthropic.RateLimitError, 429)


try:
    router.call(_always_rate_limited, NOW)
    check(False, "a key/platform-scoped failure (429 transient) re-raises immediately", "no exception raised")
except anthropic.RateLimitError:
    check(
        len(calls) == 1,
        "a key/platform-scoped failure (429 transient) is tried on exactly ONE candidate, never falls back to a second -- same shared key would fail identically",
        f"calls={calls}",
    )

# MODEL-scoped failure (403 model forbidden) DOES fall back to the next
# candidate, and that candidate's success is returned.
router = _two_candidate_router()
calls = []


def _first_forbidden_second_ok(model_id):
    calls.append(model_id)
    if len(calls) == 1:
        raise _api_status_error(anthropic.PermissionDeniedError, 403)
    return ok_response


result = router.call(_first_forbidden_second_ok, NOW)
check(
    result is ok_response and len(calls) == 2,
    "a model-scoped failure (403 forbidden) on the first candidate falls back to a real second candidate, which succeeds",
    f"calls={calls}",
)
check(
    router._reliability[calls[0]].failures == 1.0,
    "the failing model's own reliability failure count is incremented",
)
check(
    router._reliability[calls[1]].successes == 1.0,
    "the succeeding model's own reliability success count is incremented",
)

# A key/platform-scoped failure does NOT penalize the attempted model's
# own reliability score -- it wasn't the model's fault.
router = _two_candidate_router()
try:
    router.call(lambda m: (_ for _ in ()).throw(_api_status_error(anthropic.RateLimitError, 429)), NOW)
except anthropic.RateLimitError:
    pass
check(
    all(s.failures == 0.0 for s in router._reliability.values()),
    "a key/platform-scoped failure leaves every candidate's reliability score untouched",
)

# Every candidate failing with a MODEL-scoped error exhausts to
# ModelExhausted, not a raw propagated exception.
router = _two_candidate_router()


def _always_forbidden(model_id):
    raise _api_status_error(anthropic.PermissionDeniedError, 403)


try:
    router.call(_always_forbidden, NOW)
    check(False, "every candidate failing with a model-scoped error raises ModelExhausted", "no exception raised")
except ModelExhausted:
    check(True, "every candidate failing with a model-scoped error raises ModelExhausted")

# Demote-never-exclude: once every candidate is benched, the router still
# tries them rather than reporting them all as unusable up front.
router = _two_candidate_router()
NOW_PLUS_1 = NOW + datetime.timedelta(seconds=1)
NOW_PLUS_2 = NOW + datetime.timedelta(seconds=2)
NOW_PLUS_3 = NOW + datetime.timedelta(seconds=3)
for t in (NOW, NOW_PLUS_1, NOW_PLUS_2):
    try:
        router.call(_always_forbidden, t)
    except ModelExhausted:
        pass
check(
    router._bench.is_benched("model-a", NOW_PLUS_3) and router._bench.is_benched("model-b", NOW_PLUS_3),
    "after 3 qualifying failures each, both candidates are genuinely benched",
)
try:
    router.call(_always_forbidden, NOW_PLUS_3)
    check(False, "a fully-benched pool still gets tried (demote, never fully exclude) rather than short-circuiting", "no exception raised")
except ModelExhausted:
    check(True, "a fully-benched pool still gets tried (demote, never fully exclude) -- confirmed by reaching ModelExhausted, not some other 'nothing to try' state")


# ---------------------------------------------------------------------
# Empty-completion handling, adapted per-model (not per-key) -- see
# module docstring point 4.
# ---------------------------------------------------------------------

router = _two_candidate_router()
# Both candidates start with an identical Beta(1,1) prior, so ranking is
# genuinely random per call (Thompson sampling). This sub-test is about
# the exempt-streak/lifting logic for ONE specific model, not about
# ranking -- force a fixed rank order so the test is deterministic
# rather than flaky, same discipline as every other seeded-rng test in
# the contextual-bandit-router build this reuses.
router.rank_candidates = lambda now: ["model-a", "model-b"]
empty_response = _FakeResponse("max_tokens", [])
calls = []


def _model_a_always_empty_model_b_ok(model_id):
    calls.append(model_id)
    if model_id == "model-a":
        return empty_response
    return ok_response


# First two empty completions from model-a are within the exempt
# streak -- accepted, no fallback triggered.
for _ in range(2):
    result = router.call(_model_a_always_empty_model_b_ok, NOW)
    check(
        result is empty_response,
        "an empty completion within the exempt streak (< 3 in a row) is accepted as-is, not retried",
    )

# The 3rd consecutive empty completion lifts the exemption and falls
# back to the second candidate.
calls.clear()
result = router.call(_model_a_always_empty_model_b_ok, NOW)
check(
    result is ok_response,
    "the 3rd consecutive empty completion on one model lifts the exemption and falls back to a real second candidate",
)
check(
    router._reliability["model-a"].failures == 1.0,
    "the model whose empty-completion streak got lifted has its own reliability failure count incremented",
)


# ---------------------------------------------------------------------
# State persistence: skipped entirely with <= 1 candidate; real with 2+
# ---------------------------------------------------------------------

tmp_state = Path(tempfile.mkdtemp(prefix="jarvis-router-test-")) / "state.json"

single = JarvisModelRouter(["model-a"], state_path=tmp_state)
single.call(lambda m: ok_response, NOW)
check(
    not tmp_state.exists(),
    "a single-candidate router never writes a state file, even after a real successful call",
)

two = JarvisModelRouter(["model-a", "model-b"], state_path=tmp_state)
two.rank_candidates = lambda now: ["model-a", "model-b"]  # deterministic, see note above
two.call(lambda m: ok_response, NOW)
check(tmp_state.exists(), "a two-candidate router does write its state file after a real call")
saved = json.loads(tmp_state.read_text())
check(
    saved["reliability"]["model-a"]["successes"] == 1.0,
    "the saved state records the real success count for the model that was actually called",
)

# A fresh router against the SAME state path picks up the persisted
# counts -- the whole point of persisting them.
reloaded = JarvisModelRouter(["model-a", "model-b"], state_path=tmp_state)
check(
    reloaded._reliability["model-a"].successes == 1.0,
    "a freshly-constructed router loads the persisted reliability counts from disk",
)


# ---------------------------------------------------------------------
# Full wiring through ask_jarvis(), mocked Anthropic client -- same
# established convention as every other dispatch-loop test here.
# ---------------------------------------------------------------------

import jarvis_orchestrator  # noqa: E402
from unittest.mock import MagicMock  # noqa: E402

final_text_block = MagicMock()
final_text_block.type = "text"
final_text_block.text = "AAPL is flat right now, no signal."
final_response = MagicMock()
final_response.stop_reason = "end_turn"
final_response.content = [final_text_block]

# Default wiring: with no fallbacks configured, the router is exactly
# [MODEL] -- the mocked client is called once, with MODEL, same as the
# unwrapped call before this round.
jarvis_orchestrator.MODEL_ROUTER = JarvisModelRouter([jarvis_orchestrator.MODEL], state_path=None)
jarvis_orchestrator.client = MagicMock()
jarvis_orchestrator.client.messages.create.side_effect = [final_response]

answer = jarvis_orchestrator.ask_jarvis("Check AAPL for a signal.")
check(
    answer == "AAPL is flat right now, no signal.",
    "ask_jarvis's dispatch loop, routed through a single-candidate JarvisModelRouter, returns the final text turn unchanged",
)
check(
    jarvis_orchestrator.client.messages.create.call_args_list[0].kwargs["model"] == jarvis_orchestrator.MODEL,
    "the single call made was for the configured MODEL, exactly as before this round's wiring",
)

# Real fallback through the full ask_jarvis() loop: the first candidate
# raises a model-scoped error, the router falls back to the second, and
# ask_jarvis() returns the second candidate's real final answer -- not
# a raw exception and not the generic max-tool-rounds message.
router = JarvisModelRouter(["claude-opus-5", "claude-sonnet-5-5"], state_path=None)
jarvis_orchestrator.MODEL_ROUTER = router

attempt_log = []


def _fake_create(model, **kwargs):
    # Whichever candidate the (randomly Thompson-sampled) ranking tries
    # FIRST fails with a model-scoped error; the real point of this
    # test is that the OTHER candidate then gets a genuine second try
    # through the real dispatch loop -- not which specific model name
    # ends up first, which this router deliberately doesn't pin down
    # without equal priors.
    attempt_log.append(model)
    if len(attempt_log) == 1:
        raise _api_status_error(anthropic.PermissionDeniedError, 403)
    return final_response


jarvis_orchestrator.client = MagicMock()
jarvis_orchestrator.client.messages.create.side_effect = _fake_create

answer = jarvis_orchestrator.ask_jarvis("Check AAPL for a signal.")
check(
    answer == "AAPL is flat right now, no signal.",
    "ask_jarvis falls back to a real second candidate model end-to-end, through the real dispatch loop, and returns its answer",
)
check(
    len(attempt_log) == 2 and set(attempt_log) == {"claude-opus-5", "claude-sonnet-5-5"},
    "both real candidates were genuinely attempted through the real client.messages.create() call, whichever was bandit-ranked first",
    f"attempt_log={attempt_log}",
)

# When every candidate is exhausted, ask_jarvis() returns a plain-
# English message -- never a raw propagated exception reaching a CLI
# user, per this project's own non-coder communication rule.
router = JarvisModelRouter(["claude-opus-5", "claude-sonnet-5-5"], state_path=None)
jarvis_orchestrator.MODEL_ROUTER = router
jarvis_orchestrator.client = MagicMock()
jarvis_orchestrator.client.messages.create.side_effect = lambda model, **kwargs: (
    _ for _ in ()
).throw(_api_status_error(anthropic.PermissionDeniedError, 403))

answer = jarvis_orchestrator.ask_jarvis("Check AAPL for a signal.")
check(
    answer.startswith("♛ Jarvis could not reach any configured model"),
    "when every candidate is exhausted, ask_jarvis() returns a plain-English message, not a raw exception",
    answer,
)


print(f"\n{passed} passed, {failed} failed.")
if failed:
    sys.exit(1)
