# platform-instruction-mismatch-checker

A small, dependency-free Python module checking whether a tool's own
install instructions carry a command or path signature specific to a
**different** platform than the one the surrounding text claims the tool
is for. Built from
`/notes/codex-skills-2026-analysis.md` — full write-up there.

## The real finding this generalizes

"9 Must-Have Skills for Codex in 2026" (unicodeveloper, Medium) presents
"Superpowers" as item #8 of nine Codex skills to install, with these
given install steps:

> Open the plugin search interface `/plugins`. Search for Superpowers
> `superpowers`. Select Install Plugin and then it installs.

Checked directly: `obra/superpowers` is a real, popular **Claude Code**
plugin (installed via `claude plugin install
superpowers@claude-plugins-official` or `npx skills add
obra/superpowers`). `/plugins` and "Install Plugin" are Claude Code's
own plugin-marketplace UI — OpenAI Codex has no such command or flow
documented anywhere. Every *other* entry in the same article gives
Codex-appropriate install steps (a `~/.agents/skills/` or
`~/.codex/skills/` path, a `config.toml` MCP block, or a
`$skill-installer` call) — so this is one isolated, checkable instance
of a Codex listicle recommending the wrong tool's install flow, not a
pattern across the whole piece. Proven, not just asserted: this module's
own test suite runs every one of the article's real other 8 entries
through the same checker and confirms none of them are flagged.

## Design

`check_entry(ToolEntry(name, claimed_platform, install_text))` returns
every signature match for a platform **other than** the one claimed.
Signatures are deliberately narrow and literal — a command or path that
genuinely belongs to exactly one platform's documented interface
(`/plugins`, `claude plugin install`, `.claude/skills/`, `CLAUDE.md` for
Claude Code; `~/.agents/skills/`, `~/.codex/`, `codex mcp add`,
`$skill-installer`, `config.toml` for Codex) — never a bare brand-name
mention (an entry that merely says "Claude Code Explore subagent" in a
benchmark comparison is correctly *not* flagged).

Same discipline as `partial_capture_check.CaptureEvidence` and
`pitch_cost_disclosure_check`'s caller-supplied feature keyword: this
module never infers which platform a tool is "really" for — the caller
states the claimed platform, and the module only checks the install text
against known signatures.

## Proven

8/8 tests pass, including the real Superpowers finding reproduced
exactly, and a discrimination check against all 8 of the same article's
other real entries. **One real test-design flaw caught on the first
run, fixed in the test, not the module**: a first-draft test expected
two findings for a fabricated entry whose text matched two different
Claude Code markers (`CLAUDE.md` and `claude plugin install`) — but the
module's own documented contract is one finding per *wrong platform*,
not per matched marker, and with only two platforms currently defined
there's no way to exercise more than one finding on a single entry yet.
Fixed by correcting the test's expectation to match the module's actual,
documented design, and clarifying that same point in `check_entry`'s own
docstring.

```bash
python3 test_checker.py
```
