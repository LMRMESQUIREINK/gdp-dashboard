"""Evaluator-optimizer, applied for real to this build's own policy set.

Repeatedly proposes a tool-call payload and asks this project's REAL
`PolicyEvaluator` (reused directly -- no stand-in needed, policy
evaluation is already deterministic, model-free production code) whether
it clears to ALLOW outright, with zero human approval needed. Only the
GENERATOR half of the loop is a scripted stand-in (`propose_fn`) -- there
is no live model in this sandbox to actually invent new payload values,
so the caller supplies the proposal strategy, matching this project's
established convention for a model-free generator (dsh-thread-mandate's
scripted Assessor, ai-agent-testing-framework's mocked LLMClient).

See /builds/orchestrator-evaluator-primitives/evaluator_optimizer.py for
the generic mechanism (copied in unmodified) -- this file is the one
real wiring of it into an existing pipeline.

Extended with an opt-in compressing mode
(`optimize_payload_for_allow_with_compression`), from a pasted article,
"The $800k AI Skill Stanford Just Open-Sourced And Why Your Agents Still
Crash" (/notes/stanford-cs329a-reflection-circuit-analysis.md). The
plain `optimize_payload_for_allow()` above threads only the single most
recent feedback string forward, so it never actually accumulates
unbounded context -- but a longer real negotiation (many proposals,
each rejected for a different reason) against the real PolicyEvaluator
could still grow the same way the article's own worked failure mode
describes, if a caller fed the FULL rejection history back into
propose_fn instead of just the last line. The compressing mode is for
exactly that case: it accumulates the real rejection history between
compressions and verifies each compression against the real
compaction-loss check (copied in unmodified as `compaction_loss_check.py`)
before trusting it, rather than trusting a summary silently.
"""
from __future__ import annotations

import ast
import re
from typing import Callable

from compaction_loss_check import FailedAttempt
from compressing_evaluator_optimizer import CompressingResult, run_compressing_evaluator_optimizer
from evaluator_optimizer import Evaluation, EvaluatorOptimizerResult, run_evaluator_optimizer
from policy.evaluator import PolicyEvaluator
from policy.model import Effect


def optimize_payload_for_allow(
    evaluator: PolicyEvaluator,
    *,
    agent: str,
    tool: str,
    operation: str,
    initial_payload: dict,
    propose_fn: Callable[[dict, str | None], dict],
    max_attempts: int = 5,
) -> EvaluatorOptimizerResult[dict]:
    """accepted=True means a payload was found that clears to ALLOW with
    no approval step needed. accepted=False (attempts exhausted) means
    every proposed payload still needed approval or was denied outright
    -- this function never silently treats "needs human approval" as a
    success state to optimize away.
    """

    def generate_fn(task, feedback):
        return propose_fn(task, feedback)

    def evaluate_fn(task, payload):
        decision = evaluator.evaluate(agent=agent, tool=tool, operation=operation, context=payload)
        if decision.effect == Effect.ALLOW:
            return Evaluation(accepted=True, feedback=f"ALLOW: {decision.reason}")
        return Evaluation(
            accepted=False,
            feedback=f"{decision.effect.value}: {decision.reason} | payload was {payload!r}",
        )

    return run_evaluator_optimizer(initial_payload, generate_fn, evaluate_fn, max_attempts=max_attempts)


def parse_payload_from_feedback(feedback: str) -> dict:
    """Helper for a propose_fn: pulls the last proposed payload back out
    of this module's own feedback text. A real model reading unstructured
    evaluator feedback would do the equivalent by understanding the
    sentence; this scripted stand-in does it with a literal split+parse,
    which is honest about what it is -- a stand-in, not a claim of real
    language understanding."""
    return ast.literal_eval(feedback.split("payload was ")[1])


def parse_last_payload_from_context(context_text: str) -> dict | None:
    """The compressing mode's equivalent of `parse_payload_from_feedback`,
    for a propose_fn that must read either the raw, growing rejection
    transcript (while under the compression threshold) or a compressed
    summary (right after a compression fires) -- not just the single
    last feedback string. Both shapes embed every tried payload's own
    flat dict literal verbatim somewhere in the text (the raw transcript
    via both `tried {action!r}` and `payload was {...}`;
    `_default_payload_compress_fn`'s own summary via its `(tried: ...)`
    list -- it has to, or the real compaction-loss check would refuse
    the compression), so finding every bare `{...}` literal in the text
    and taking the last one gives the most recently tried payload under
    either representation. Assumes flat, non-nested payload dicts, same
    as the rest of this demo. Returns None only for an empty context
    (the first attempt, before anything has been tried)."""
    matches = re.findall(r"\{[^{}]*\}", context_text)
    if not matches:
        return None
    return ast.literal_eval(matches[-1])


def _default_payload_compress_fn(failed_attempts: list[FailedAttempt]) -> str:
    """The default compression step for
    `optimize_payload_for_allow_with_compression`: groups failed
    attempts by their CORE rejection reason -- the real
    `PolicyEvaluator`'s own `policy {id!r} (priority=N) matched` text,
    which is identical across every distinct payload the same policy
    rejects, since the policy's own reason never mentions the payload
    value -- not by the full feedback text (which also embeds the
    rejected payload and so differs on every attempt). This is what
    makes the summary an actual compression: several rejections against
    the same policy collapse into one line naming every payload tried,
    rather than one line per attempt. Every distinguishing payload value
    still survives verbatim in that line's `(tried: ...)` list, which is
    what `check_compaction_preserves_failure_reasons()` actually checks
    for (it only requires each attempt's own significant words to appear
    SOMEWHERE in the compacted text, not on their own dedicated line)."""
    grouped: dict[str, list[str]] = {}
    for attempt in failed_attempts:
        core_reason = attempt.reason.split(" | payload was ")[0]
        grouped.setdefault(core_reason, []).append(attempt.action)
    lines = [f"{len(failed_attempts)} payload(s) tried and rejected against the real policy set:"]
    for core_reason, payloads in grouped.items():
        lines.append(f"- {core_reason} (tried: {'; '.join(payloads)})")
    return "\n".join(lines)


def optimize_payload_for_allow_with_compression(
    evaluator: PolicyEvaluator,
    *,
    agent: str,
    tool: str,
    operation: str,
    initial_payload: dict,
    propose_fn: Callable[[dict, str], dict],
    max_attempts: int = 10,
    compress_after_consecutive_failures: int = 3,
    compress_fn: Callable[[list[FailedAttempt]], str] | None = None,
    min_overlap_fraction: float = 0.5,
) -> CompressingResult[dict]:
    """Opt-in compressing mode of `optimize_payload_for_allow()`, for a
    long negotiation against the real `PolicyEvaluator` that might
    otherwise grow unbounded the same way the Stanford CS329A article's
    own reflection-circuit failure mode describes: every rejected
    payload's feedback accumulates in the context text handed to
    `propose_fn` until `compress_after_consecutive_failures` consecutive
    rejections fires a compression, verified against the real
    compaction-loss check before the raw history is wiped and the
    generator resumes from the compressed summary alone.

    `propose_fn(task, context_text)` differs from `optimize_payload_for_
    allow()`'s `propose_fn(task, feedback_or_none)`: `context_text` is
    `""` on the first attempt (not `None`), and afterward is either the
    raw growing rejection transcript or a compressed summary, never just
    the single last feedback string -- use
    `parse_last_payload_from_context()` above to read "what was tried
    most recently" out of either shape.

    Same honest acceptance semantics as `optimize_payload_for_allow()`:
    `accepted=True` only when a payload cleared to ALLOW outright;
    `accepted=False` (attempts exhausted) means every proposal still
    needed approval or was denied, never silently treated as a success.
    """
    compress = compress_fn if compress_fn is not None else _default_payload_compress_fn

    def generate_fn(task, context_text):
        return propose_fn(task, context_text)

    def evaluate_fn(task, payload):
        decision = evaluator.evaluate(agent=agent, tool=tool, operation=operation, context=payload)
        if decision.effect == Effect.ALLOW:
            return Evaluation(accepted=True, feedback=f"ALLOW: {decision.reason}")
        return Evaluation(
            accepted=False,
            feedback=f"{decision.effect.value}: {decision.reason} | payload was {payload!r}",
        )

    return run_compressing_evaluator_optimizer(
        initial_payload, generate_fn, evaluate_fn, compress,
        max_attempts=max_attempts,
        compress_after_consecutive_failures=compress_after_consecutive_failures,
        min_overlap_fraction=min_overlap_fraction,
    )
