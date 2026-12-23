"""The Stanford CS329A "robust verification" unit, as its own mechanism
-- from a pasted article, "The $800k AI Skill Stanford Just Open-Sourced
And Why Your Agents Still Crash" (see
/notes/stanford-cs329a-reflection-circuit-analysis.md):

    "The best systems don't just ask an LLM 'does this code look right?'
    They use a sandboxed environment where the generated code is
    actually executed. The Evaluator checks the stack trace, not just
    the vibe."

The article's own worked Evaluator, "Node 2," is described as checking
TWO things in a fixed order: does the code actually run (a deterministic,
sandboxed execution), and only then does an LLM judge the result for
semantic correctness. Nothing in this build's own `evaluator_optimizer.py`
or `compressing_evaluator_optimizer.py` enforces that ordering today --
an `evaluate_fn` is just whatever the caller supplies, deterministic or
not, and nothing stops a caller from wiring up an LLM-only evaluator
that never actually runs the generated code at all. (This is a
genuinely new gap, distinct from `/builds/defender-loop-verifier/`,
which already does real subprocess detonation -- but only for compiled
ASan binaries being checked for a crash signature, not for gating a
live generate-evaluate loop's SEMANTIC judgment behind a prior
deterministic execution check.)

This module makes the ordering STRUCTURAL, not a convention a caller
has to remember: `run_sandboxed()` is a real subprocess execution (a
fresh Python process, not an in-process `exec()` sharing this process's
own state/imports with the candidate), and `gate_before_llm_judgment()`
composes it with a caller-supplied semantic evaluator so the semantic
evaluator is PHYSICALLY UNREACHABLE on a deterministic failure -- the
function returns before the call site that would invoke it, not merely
skipped by a flag the semantic evaluator could ignore.
"""
from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from typing import Callable

from evaluator_optimizer import Evaluation


@dataclass(frozen=True)
class SandboxResult:
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool

    @property
    def crashed(self) -> bool:
        return self.timed_out or self.exit_code != 0

    @property
    def stack_trace(self) -> str:
        """The real traceback a crashing candidate printed to stderr --
        never fabricated. Empty if the candidate didn't crash, or if it
        only timed out (a hang has no traceback to show)."""
        return self.stderr if (self.exit_code != 0 and not self.timed_out) else ""


def run_sandboxed(code: str, *, stdin_text: str = "", timeout: float = 5.0) -> SandboxResult:
    """Actually executes `code` as a fresh Python subprocess and reports
    what really happened: exit code, captured stdout/stderr, and whether
    it timed out. This is the deterministic half of the article's own
    Evaluator -- real execution deciding pass/fail, not a model guessing
    whether code would work."""
    try:
        proc = subprocess.run(
            [sys.executable, "-c", code],
            input=stdin_text, capture_output=True, text=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        return SandboxResult(
            exit_code=-1, stdout=exc.stdout or "", stderr=exc.stderr or "",
            timed_out=True,
        )
    return SandboxResult(
        exit_code=proc.returncode, stdout=proc.stdout, stderr=proc.stderr,
        timed_out=False,
    )


def gate_before_llm_judgment(
    task: object,
    candidate: object,
    extract_code_fn: Callable[[object], str],
    llm_evaluate_fn: Callable[[object, object, SandboxResult], Evaluation],
    *,
    run_fn: Callable[..., SandboxResult] = run_sandboxed,
    stdin_text: str = "",
    timeout: float = 5.0,
) -> Evaluation:
    """The ordering this module exists to enforce. `run_fn` (real
    sandboxed execution by default) ALWAYS runs first. If the candidate
    crashes or times out, `llm_evaluate_fn` is never called at all --
    not skipped by convention, but structurally unreachable, since this
    function returns on the deterministic-failure branch before the
    line that would call it.

    `llm_evaluate_fn(task, candidate, sandbox_result)` only runs when
    the real execution succeeded, and receives the real captured
    stdout/stderr alongside the candidate -- a semantic judgment that
    never even sees what the code actually printed is exactly the
    "vibe check" the article's own quote above warns against.

    Use this as the `evaluate_fn` passed to
    `run_evaluator_optimizer()`/`run_compressing_evaluator_optimizer()`
    (via `functools.partial` or a small closure) -- wiring it into a
    specific loop is the caller's job; this module only owns the gate.
    """
    code = extract_code_fn(candidate)
    result = run_fn(code, stdin_text=stdin_text, timeout=timeout)
    if result.crashed:
        reason = "timed out" if result.timed_out else f"exited {result.exit_code}"
        trace = result.stack_trace or result.stderr or "(no output captured)"
        return Evaluation(
            accepted=False,
            feedback=(
                f"DETERMINISTIC FAILURE ({reason}) -- the LLM evaluator was never "
                f"consulted. Real stack trace:\n{trace}"
            ),
        )
    return llm_evaluate_fn(task, candidate, result)
