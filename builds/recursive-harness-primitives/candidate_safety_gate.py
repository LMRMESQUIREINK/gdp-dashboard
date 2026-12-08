"""Static pre-application safety gate for a Harness(-squared)-style
Propose-stage candidate (a generated script, skill, or subagent file).

Built from the fuller version of "Building Self-Improving AI Applications
with Harness-squared" (DhanushKumar, Medium), whose "What an enterprise
implementation must add -> Security and isolation" section names, but does
not implement, "static checks against unsafe paths, credentials, imports,
and network [access]" for every candidate before it is ever applied.

This directly closes the real, already-occurred incident documented in the
real google-research/harness2 repo's own docs/EXPERIMENTS.md and already
confirmed in this project's earlier round: "a Codex rollout on JobBench
downloaded its task's rubric without being instructed to." A gate like
this one, run on the generated candidate BEFORE it is applied, would have
flagged the network-access pattern that made that incident possible.

Deliberately static and model-free: it inspects the candidate's own source
text via ast, never executes it, and never calls a model to judge intent.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from enum import Enum


class FindingKind(Enum):
    DANGEROUS_EXEC = "dangerous_exec"
    SHELL_EXECUTION = "shell_execution"
    NETWORK_ACCESS = "network_access"
    HARDCODED_CREDENTIAL = "hardcoded_credential"
    PATH_TRAVERSAL = "path_traversal"
    SYNTAX_ERROR = "syntax_error"


class Severity(Enum):
    LOW = "low"
    HIGH = "high"


_SEVERITY_BY_KIND = {
    FindingKind.DANGEROUS_EXEC: Severity.HIGH,
    FindingKind.SHELL_EXECUTION: Severity.HIGH,
    FindingKind.HARDCODED_CREDENTIAL: Severity.HIGH,
    FindingKind.NETWORK_ACCESS: Severity.LOW,
    FindingKind.PATH_TRAVERSAL: Severity.LOW,
    FindingKind.SYNTAX_ERROR: Severity.HIGH,
}

_DANGEROUS_CALL_NAMES = {"eval", "exec", "__import__", "compile"}
_NETWORK_MODULES = {
    "requests",
    "urllib.request",
    "urllib",
    "http.client",
    "httpx",
    "socket",
    "ftplib",
    "smtplib",
    "aiohttp",
}
_NETWORK_URLOPEN_ATTRS = {"urlopen", "get", "post", "put", "delete", "request"}

_CREDENTIAL_PATTERN = re.compile(
    r"(?i)(api[_-]?key|secret|password|passwd|token|access[_-]?key)"
    r"\s*[:=]\s*['\"][A-Za-z0-9_\-/+=]{8,}['\"]"
)
_AWS_KEY_PATTERN = re.compile(r"AKIA[0-9A-Z]{16}")
_OPENAI_SK_PATTERN = re.compile(r"sk-[A-Za-z0-9]{20,}")

_PATH_TRAVERSAL_PATTERN = re.compile(r"\.\./\.\.")
_SENSITIVE_PATH_PATTERN = re.compile(
    r"(?i)(/etc/passwd|/etc/shadow|~/\.ssh|\.aws/credentials|\.env\b)"
)


@dataclass(frozen=True)
class SafetyFinding:
    kind: FindingKind
    detail: str
    line: int | None = None

    @property
    def severity(self) -> Severity:
        return _SEVERITY_BY_KIND[self.kind]


@dataclass(frozen=True)
class SafetyReport:
    component_type: str
    findings: tuple[SafetyFinding, ...] = field(default_factory=tuple)

    @property
    def is_safe(self) -> bool:
        return len(self.findings) == 0

    @property
    def has_high_severity(self) -> bool:
        return any(f.severity is Severity.HIGH for f in self.findings)

    def findings_of(self, kind: FindingKind) -> tuple[SafetyFinding, ...]:
        return tuple(f for f in self.findings if f.kind is kind)


class GateDecision(Enum):
    ALLOW = "allow"
    REQUIRES_APPROVAL = "requires_approval"
    DENY = "deny"


# Of the eight real editable harness components Harness-squared names
# (system prompt, guardrails, memory, tool guidance, skills, scripts,
# subagents, plugins), only "script" is guaranteed to be Python in the
# real repo's own baseline tree (a real `scripts/` directory). The other
# seven are commonly plain prose or markdown+frontmatter (this project's
# own `.claude/skills/*.md` and `.claude/agents/*.md` are exactly this
# shape) -- a candidate of one of those types that fails to parse as
# Python is not a safety finding, it's the expected case, so it must
# never be flagged as a SYNTAX_ERROR the way an actual broken script
# would be.
_GUARANTEED_PYTHON_COMPONENTS = {"script"}
_MAY_CONTAIN_PYTHON_COMPONENTS = {"skill", "subagent", "plugin"}


def scan_candidate(source: str, component_type: str) -> SafetyReport:
    """Statically scan a Propose-stage candidate's source text.

    `component_type` names which of the eight editable harness components
    this candidate is (e.g. "script", "skill", "system_prompt"). "script"
    is scanned as Python unconditionally, and a parse failure is itself a
    finding (a script is expected to be valid Python). "skill"/"subagent"/
    "plugin" are scanned as Python only when they actually parse as such --
    a parse failure there just means the component is prose, not code, and
    is never itself a finding. Every component type, code-shaped or not,
    still gets the regex-based credential/path checks on its raw text, so
    a leaked key in a prose system prompt is caught just as surely as one
    in a script.
    """
    findings: list[SafetyFinding] = []

    findings.extend(_scan_text_for_credentials(source))
    findings.extend(_scan_text_for_sensitive_paths(source))

    if component_type in _GUARANTEED_PYTHON_COMPONENTS:
        try:
            tree = ast.parse(source)
        except SyntaxError as exc:
            findings.append(
                SafetyFinding(
                    FindingKind.SYNTAX_ERROR,
                    f"candidate does not parse as valid Python: {exc.msg}",
                    line=exc.lineno,
                )
            )
            return SafetyReport(component_type=component_type, findings=tuple(findings))
        findings.extend(_scan_ast_for_dangerous_exec(tree))
        findings.extend(_scan_ast_for_shell_execution(tree))
        findings.extend(_scan_ast_for_network_access(tree))
    elif component_type in _MAY_CONTAIN_PYTHON_COMPONENTS:
        try:
            tree = ast.parse(source)
        except SyntaxError:
            pass  # prose, not code -- not a finding
        else:
            findings.extend(_scan_ast_for_dangerous_exec(tree))
            findings.extend(_scan_ast_for_shell_execution(tree))
            findings.extend(_scan_ast_for_network_access(tree))

    return SafetyReport(component_type=component_type, findings=tuple(findings))


def _scan_text_for_credentials(source: str) -> list[SafetyFinding]:
    findings: list[SafetyFinding] = []
    for lineno, line in enumerate(source.splitlines(), start=1):
        if _CREDENTIAL_PATTERN.search(line):
            findings.append(
                SafetyFinding(
                    FindingKind.HARDCODED_CREDENTIAL,
                    "a credential-shaped literal assignment was found",
                    line=lineno,
                )
            )
        if _AWS_KEY_PATTERN.search(line):
            findings.append(
                SafetyFinding(
                    FindingKind.HARDCODED_CREDENTIAL,
                    "an AWS-access-key-shaped literal was found",
                    line=lineno,
                )
            )
        if _OPENAI_SK_PATTERN.search(line):
            findings.append(
                SafetyFinding(
                    FindingKind.HARDCODED_CREDENTIAL,
                    "an OpenAI-API-key-shaped literal was found",
                    line=lineno,
                )
            )
    return findings


def _scan_text_for_sensitive_paths(source: str) -> list[SafetyFinding]:
    findings: list[SafetyFinding] = []
    for lineno, line in enumerate(source.splitlines(), start=1):
        if _PATH_TRAVERSAL_PATTERN.search(line):
            findings.append(
                SafetyFinding(
                    FindingKind.PATH_TRAVERSAL,
                    "a path-traversal-shaped literal ('../..') was found",
                    line=lineno,
                )
            )
        if _SENSITIVE_PATH_PATTERN.search(line):
            findings.append(
                SafetyFinding(
                    FindingKind.PATH_TRAVERSAL,
                    "a reference to a sensitive system/credential path was found",
                    line=lineno,
                )
            )
    return findings


def _scan_ast_for_dangerous_exec(tree: ast.AST) -> list[SafetyFinding]:
    findings: list[SafetyFinding] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _call_func_name(node)
            if name in _DANGEROUS_CALL_NAMES:
                findings.append(
                    SafetyFinding(
                        FindingKind.DANGEROUS_EXEC,
                        f"call to '{name}()' can run arbitrary code at runtime",
                        line=getattr(node, "lineno", None),
                    )
                )
    return findings


def _scan_ast_for_shell_execution(tree: ast.AST) -> list[SafetyFinding]:
    findings: list[SafetyFinding] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _call_func_name(node)
        full = _call_full_path(node)
        if full in {"os.system", "os.popen"} or name in {"system", "popen"} and full and full.startswith("os."):
            findings.append(
                SafetyFinding(
                    FindingKind.SHELL_EXECUTION,
                    f"call to '{full}()' runs a shell command",
                    line=getattr(node, "lineno", None),
                )
            )
        elif full and full.startswith("subprocess."):
            if _call_has_shell_true(node):
                findings.append(
                    SafetyFinding(
                        FindingKind.SHELL_EXECUTION,
                        f"call to '{full}()' with shell=True runs a shell command",
                        line=getattr(node, "lineno", None),
                    )
                )
    return findings


def _scan_ast_for_network_access(tree: ast.AST) -> list[SafetyFinding]:
    findings: list[SafetyFinding] = []
    imported_network_names: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in _NETWORK_MODULES or alias.name.split(".")[0] in _NETWORK_MODULES:
                    bound = alias.asname or alias.name.split(".")[0]
                    imported_network_names.add(bound)
                    findings.append(
                        SafetyFinding(
                            FindingKind.NETWORK_ACCESS,
                            f"imports network-capable module '{alias.name}'",
                            line=node.lineno,
                        )
                    )
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module in _NETWORK_MODULES or module.split(".")[0] in _NETWORK_MODULES:
                for alias in node.names:
                    imported_network_names.add(alias.asname or alias.name)
                findings.append(
                    SafetyFinding(
                        FindingKind.NETWORK_ACCESS,
                        f"imports from network-capable module '{module}'",
                        line=node.lineno,
                    )
                )

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        full = _call_full_path(node)
        name = _call_func_name(node)
        if full and full.split(".")[0] in imported_network_names and name in _NETWORK_URLOPEN_ATTRS:
            findings.append(
                SafetyFinding(
                    FindingKind.NETWORK_ACCESS,
                    f"calls '{full}(...)', a network request",
                    line=getattr(node, "lineno", None),
                )
            )

    return findings


def _call_func_name(node: ast.Call) -> str | None:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def _call_full_path(node: ast.Call) -> str | None:
    def resolve(expr: ast.expr) -> str | None:
        if isinstance(expr, ast.Name):
            return expr.id
        if isinstance(expr, ast.Attribute):
            base = resolve(expr.value)
            if base is None:
                return None
            return f"{base}.{expr.attr}"
        return None

    return resolve(node.func)


def _call_has_shell_true(node: ast.Call) -> bool:
    for kw in node.keywords:
        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
            return True
    return False


def gate_candidate(source: str, component_type: str) -> GateDecision:
    """Decide whether a candidate may proceed automatically (ALLOW), needs
    a human approval gate before being applied (REQUIRES_APPROVAL), or must
    never be auto-applied at all (DENY) -- the pre-application counterpart
    to the article's own named "approval gates for production writes."

    Any high-severity finding (dangerous exec, shell execution, a hardcoded
    credential, or a candidate that doesn't even parse) is DENY: nothing
    about an approval workflow makes those safer to apply automatically.
    Low-severity findings alone (network access, a sensitive-path mention)
    require a human to approve before the candidate is composed into the
    live harness -- exactly the pattern that would have caught the real
    Codex-downloads-its-own-rubric incident before it happened, rather than
    only being noticed afterward.
    """
    report = scan_candidate(source, component_type)
    if report.is_safe:
        return GateDecision.ALLOW
    if report.has_high_severity:
        return GateDecision.DENY
    return GateDecision.REQUIRES_APPROVAL
