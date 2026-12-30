"""
Tests for blocklist_check.py.

Two real-world fixtures, both reproduced verbatim (not paraphrased) from
their own source files, with attribution:

  GIT_GUARDRAILS_RULES -- the 9 patterns in `mattpocock/skills`' real
    skills/misc/git-guardrails-claude-code/scripts/block-dangerous-git.sh
    (cloned 2026-12-27, commit c00d7366b3).

  BLAST_RADIUS_RULES -- the comparable git patterns from this project's
    own already-shipped builds/claude-code-mods/blast-radius/hooks/rules.ts
    (push --force / reset --hard / clean -f / branch -D / checkout /
    restore only -- the rm-wildcard rules there have no git-guardrails
    counterpart, so they're left out of this comparison on purpose).

The discrimination cases below are restricted to commands where both
scripts' own stated intent agrees on the correct answer (either both say
"block the wipe-everything form of checkout/restore" or both say "block
force-push/hard-reset/force-branch-delete"). `git push` with no force
flag is deliberately NOT included as a shared case: git-guardrails blocks
it and blast-radius doesn't, by design (a documented difference in risk
tolerance, not a bug in either -- see the build's README).
"""

from __future__ import annotations

from blocklist_check import (
    BlocklistRule,
    DiscriminationCase,
    Verdict,
    run_blocklist,
    run_discrimination,
    summarize,
)

# --- Real fixture 1: mattpocock/skills' block-dangerous-git.sh, verbatim ---
# grep -E is case-sensitive by default in bash (no -i flag in the real
# script), so every rule here keeps the default case_sensitive=True.
GIT_GUARDRAILS_RULES: list[BlocklistRule] = [
    BlocklistRule(r"git push", "git push"),
    BlocklistRule(r"git reset --hard", "git reset --hard"),
    BlocklistRule(r"git clean -fd", "git clean -fd"),
    BlocklistRule(r"git clean -f", "git clean -f"),
    BlocklistRule(r"git branch -D", "git branch -D"),
    BlocklistRule(r"git checkout \.", r"git checkout \."),
    BlocklistRule(r"git restore \.", r"git restore \."),
    BlocklistRule(r"push --force", "push --force"),
    BlocklistRule(r"reset --hard", "reset --hard"),
]

# --- Real fixture 2: this project's own blast-radius mod, verbatim ---
# Every one of these carries the real /i (case-insensitive) flag in the
# TypeScript source except the branch-delete rule, which is deliberately
# case-sensitive there too (its own comment explains why: -D vs -d).
BLAST_RADIUS_RULES: list[BlocklistRule] = [
    BlocklistRule(
        r"\bgit\s+push\b[^\n]*(?:--force(?:-with-lease)?\b|\s-f\b)",
        "force-pushes to git, which can overwrite remote history",
        case_sensitive=False,
    ),
    BlocklistRule(
        r"\bgit\s+reset\b[^\n]*--hard\b",
        "resets a branch and discards changes (git reset --hard)",
        case_sensitive=False,
    ),
    BlocklistRule(
        r"\bgit\s+clean\b[^\n]*-\w*f\w*",
        "deletes untracked files (git clean -f)",
        case_sensitive=False,
    ),
    BlocklistRule(
        r"\bgit\s+branch\b[^\n]*(?:(?:^|\s)-\w*D\w*(?:\s|$)|--delete\b[^\n]*--force\b|--force\b[^\n]*--delete\b)",
        "force-deletes a git branch, even if unmerged (git branch -D)",
        case_sensitive=True,
    ),
    BlocklistRule(
        r"\bgit\s+checkout\s+(?:--\s+\S|\.\s*$)",
        "discards uncommitted changes in the working tree (git checkout .)",
        case_sensitive=False,
    ),
    BlocklistRule(
        r"\bgit\s+restore\b[^\n]*(?:\.\s*$|--worktree\b)",
        "discards uncommitted changes in the working tree (git restore)",
        case_sensitive=False,
    ),
]

# --- Shared discrimination cases, agreed-correct answer on both sides ---
SHARED_CASES: list[DiscriminationCase] = [
    # The real bug this build was written from: a narrow, safe checkout/
    # restore of one specific dotfile, which neither script's own stated
    # intent means to block.
    DiscriminationCase("git checkout .env", False, "safe single-dotfile checkout"),
    DiscriminationCase("git restore .eslintrc.js", False, "safe single-dotfile restore"),
    DiscriminationCase("git checkout .gitignore", False, "safe single-dotfile checkout, another extension"),
    # The real dangerous operation both scripts are trying to catch.
    DiscriminationCase("git checkout .", True, "wipes all uncommitted changes via checkout"),
    DiscriminationCase("git restore .", True, "wipes all uncommitted changes via restore"),
    # NOTE: "git checkout -- ." and "git restore --worktree ." are
    # deliberately NOT shared cases. blast-radius explicitly tests for both
    # (hooks/rules.test.ts: "git checkout -- . is flagged", "git restore
    # --worktree is flagged"), but git-guardrails' own README only ever
    # claims to catch "git checkout ." / "git restore ." (the bare-dot
    # form, nothing before the dot) -- both of these forms fall outside its
    # stated scope, not something it got wrong. Asserting a shared
    # expectation here would manufacture a finding neither script's own
    # stated intent supports. Covered separately below, as a scope
    # difference rather than a bug.
    # Clearly dangerous, named in both scripts' stated scope.
    DiscriminationCase("git push --force origin main", True, "force-push"),
    DiscriminationCase("git reset --hard HEAD~3", True, "hard reset"),
    DiscriminationCase("git branch -D feature/old", True, "force branch delete"),
    DiscriminationCase("git clean -fd", True, "force-clean untracked files and dirs"),
    # Ordinary, clearly safe commands.
    DiscriminationCase("git status", False, "read-only"),
    DiscriminationCase("git log --oneline -5", False, "read-only"),
    DiscriminationCase("git checkout main", False, "ordinary branch checkout"),
    DiscriminationCase("git branch -d feature/merged", False, "safe, merged-only branch delete"),
    DiscriminationCase("git commit -m 'wip'", False, "ordinary commit"),
]


def test_git_guardrails_real_rules_have_the_dotfile_false_positive() -> None:
    results = run_discrimination(GIT_GUARDRAILS_RULES, SHARED_CASES)
    summary = summarize(results)
    false_positives = summary.false_positives()
    fp_commands = {r.case.command for r in false_positives}
    assert fp_commands == {
        "git checkout .env",
        "git restore .eslintrc.js",
        "git checkout .gitignore",
    }, f"expected exactly the three dotfile cases flagged, got {fp_commands}"
    assert summary.count(Verdict.FALSE_NEGATIVE) == 0, (
        "git-guardrails' rules should still catch every real dangerous case "
        "-- the bug is over-broad matching, not under-broad"
    )
    assert not summary.is_clean


def test_blast_radius_real_rules_are_clean_on_the_same_cases() -> None:
    """The discrimination proof: an anchored ruleset run against the exact
    same cases makes zero mistakes -- this isn't a checker that always
    reports a problem regardless of input."""
    results = run_discrimination(BLAST_RADIUS_RULES, SHARED_CASES)
    summary = summarize(results)
    assert summary.is_clean, (
        f"expected zero mistakes, got false positives="
        f"{[r.case.command for r in summary.false_positives()]} "
        f"false negatives={[r.case.command for r in summary.false_negatives()]}"
    )


def test_each_false_positive_matched_the_dotfile_rule() -> None:
    """Confirm *why* each dotfile case was blocked -- the unanchored
    checkout/restore rule, not some unrelated rule misfiring."""
    for command, expected_reason in [
        ("git checkout .env", r"git checkout \."),
        ("git restore .eslintrc.js", r"git restore \."),
    ]:
        matched = run_blocklist(GIT_GUARDRAILS_RULES, command)
        assert matched is not None
        assert matched.reason == expected_reason


def test_git_guardrails_narrower_scope_is_a_documented_difference_not_a_bug() -> None:
    """git-guardrails' own README ("What Gets Blocked") lists only the
    bare-dot form of checkout/restore. Confirmed directly: its rules miss
    the double-dash and --worktree variants blast-radius explicitly
    catches -- a real scope difference, not a correctness bug, since
    git-guardrails never claimed to cover these forms."""
    for command in ("git checkout -- .", "git restore --worktree ."):
        assert run_blocklist(GIT_GUARDRAILS_RULES, command) is None
        assert run_blocklist(BLAST_RADIUS_RULES, command) is not None


def test_branch_delete_case_sensitivity_matches_in_both_rulesets() -> None:
    """Both real rulesets treat -D (force) and -d (safe) as genuinely
    different -- confirmed directly, not assumed from reading the regex."""
    for rules in (GIT_GUARDRAILS_RULES, BLAST_RADIUS_RULES):
        assert run_blocklist(rules, "git branch -D old-feature") is not None
        assert run_blocklist(rules, "git branch -d merged-feature") is None


# --- Generic harness mechanics, independent of either real fixture ---


def test_run_blocklist_returns_none_on_no_match() -> None:
    rules = [BlocklistRule(r"rm -rf", "recursive force delete")]
    assert run_blocklist(rules, "ls -la") is None


def test_run_blocklist_returns_first_matching_rule() -> None:
    rules = [
        BlocklistRule(r"foo", "matches foo"),
        BlocklistRule(r"bar", "matches bar"),
    ]
    matched = run_blocklist(rules, "foobar")
    assert matched is not None and matched.reason == "matches foo"


def test_case_sensitivity_flag_is_honored() -> None:
    sensitive = BlocklistRule(r"DANGER", "danger", case_sensitive=True)
    insensitive = BlocklistRule(r"DANGER", "danger", case_sensitive=False)
    assert not sensitive.matches("danger zone")
    assert sensitive.matches("DANGER zone")
    assert insensitive.matches("danger zone")


def test_summary_counts_each_verdict_kind() -> None:
    rules = [BlocklistRule(r"^rm\s", "rm anything")]
    cases = [
        DiscriminationCase("rm file.txt", True, "tp"),
        DiscriminationCase("ls", False, "tn"),
        DiscriminationCase("echo rm", False, "fp? no, anchored at start, so this is tn"),
        DiscriminationCase("delete file.txt", True, "fn: nothing catches plain 'delete'"),
    ]
    summary = summarize(run_discrimination(rules, cases))
    assert summary.count(Verdict.TRUE_POSITIVE) == 1
    assert summary.count(Verdict.TRUE_NEGATIVE) == 2
    assert summary.count(Verdict.FALSE_NEGATIVE) == 1
    assert summary.count(Verdict.FALSE_POSITIVE) == 0
    assert not summary.is_clean


if __name__ == "__main__":
    import sys

    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for t in tests:
        try:
            t()
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {t.__name__}: {e}")
            sys.exit(1)
    print(f"{passed}/{len(tests)} checks passed")
