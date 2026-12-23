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
"""
from __future__ import annotations

import ast
from typing import Callable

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
