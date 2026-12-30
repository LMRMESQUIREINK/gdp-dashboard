"""Orchestrator-workers, applied for real to this build's own policy set
-- not a toy example. Breaks "audit this policy domain" into one subtask
per DISTINCT (agent, tool, operation) selector that actually exists in
the policy list right now (dynamic -- the number of subtasks changes as
policies are added or removed, never fixed in advance, which is exactly
the property the source article names as what separates Orchestrator-
workers from Parallelization's fixed sectioning), evaluates each
operation's real default-context behavior through the REAL
`PolicyEvaluator` (no stand-in needed -- policy evaluation is already
deterministic, model-free production code), and synthesizes one
compliance report.

See /builds/orchestrator-evaluator-primitives/orchestrator.py for the
generic mechanism (copied in unmodified) -- this file is the one real
wiring of it into an existing pipeline, per this project's standing
"extraction proven against a real pipeline, not just a toy" discipline.
"""
from __future__ import annotations

from dataclasses import dataclass

from orchestrator import OrchestrationResult, Subtask, orchestrate
from policy.evaluator import PolicyEvaluator
from policy.model import Effect, Policy


@dataclass(frozen=True)
class OperationAudit:
    agent: str
    tool: str
    operation: str
    default_effect: Effect  # evaluated under an EMPTY context
    has_approval_gate: bool  # True iff any policy for this op can require approval
    has_deny_rule: bool      # True iff any policy for this op can outright deny


@dataclass(frozen=True)
class ComplianceReport:
    operations_audited: int
    default_allow_count: int
    default_deny_count: int
    operations_with_no_approval_gate_anywhere: list[str]
    audits: dict[str, OperationAudit]


def _distinct_operations(policies: list[Policy]) -> list[tuple[str, str, str]]:
    seen: list[tuple[str, str, str]] = []
    for p in policies:
        key = (p.agent, p.tool, p.operation)
        if key not in seen:
            seen.append(key)
    return seen


def audit_policy_domain(evaluator: PolicyEvaluator, policies: list[Policy]) -> OrchestrationResult[ComplianceReport]:
    def breakdown_fn(_task: object) -> list[Subtask]:
        return [
            Subtask(id=f"{agent}::{tool}::{op}", description=f"audit {agent}/{tool}/{op}",
                    input=(agent, tool, op))
            for agent, tool, op in _distinct_operations(policies)
        ]

    def worker_fn(subtask: Subtask) -> OperationAudit:
        agent, tool, op = subtask.input
        decision = evaluator.evaluate(agent=agent, tool=tool, operation=op, context={})
        matching = [p for p in policies if p.enabled and p.matches_selector(agent, tool, op)]
        return OperationAudit(
            agent=agent, tool=tool, operation=op,
            default_effect=decision.effect,
            has_approval_gate=any(p.effect == Effect.REQUIRES_APPROVAL for p in matching),
            has_deny_rule=any(p.effect == Effect.DENY for p in matching),
        )

    def synthesize_fn(worker_outputs: dict[str, OperationAudit]) -> ComplianceReport:
        audits = worker_outputs
        no_gate = [a.operation for a in audits.values() if not a.has_approval_gate and not a.has_deny_rule]
        return ComplianceReport(
            operations_audited=len(audits),
            default_allow_count=sum(1 for a in audits.values() if a.default_effect == Effect.ALLOW),
            default_deny_count=sum(1 for a in audits.values() if a.default_effect == Effect.DENY),
            operations_with_no_approval_gate_anywhere=no_gate,
            audits=audits,
        )

    return orchestrate(policies, breakdown_fn, worker_fn, synthesize_fn, require_all=True)
