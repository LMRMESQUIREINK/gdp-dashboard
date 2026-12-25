# Skill invocation-authority guard

A standalone, dependency-free Python module generalizing one real,
directly-verified mechanism from Matt Pocock's open-source
`mattpocock/skills` repo (cloned fresh for this round at
`.agents/invocation.md`): a skill/tool registry that enforces who may
reach a given skill, and how a dependency on it must be expressed.

See `/notes/matt-pocock-agentic-engineering-workflow-analysis.md` for the
full round write-up — what checked out in the source article, what
didn't, and why this specific mechanism was the one worth extracting.

## The two real rules this implements

1. **Invocation authority.** Every skill is either `USER_ONLY`
   ("user-invoked" in the real repo's own vocabulary — reachable only by
   a human typing its name) or `MODEL_OR_USER` ("model-invoked" —
   reachable by the model, autonomously or on an explicit instruction
   from another skill, or by a human). The real repo's own
   `.agents/invocation.md` states the rule in full, unqualified form:

   > "Each harness excludes a user-invoked skill from the model's reach
   > in its own way, so nothing but the human can fire it: no other
   > skill can. A user-invoked skill may invoke model-invoked skills,
   > but it can never reach another user-invoked skill."

   Note what this does *not* say: there's no special carve-out for a
   `USER_ONLY` skill calling another `USER_ONLY` skill specifically — the
   rule is universal. Nothing except a human typing a name directly may
   ever reach a `USER_ONLY` skill, whatever tier the caller itself is.
   `check_call()` enforces exactly this, with no narrower reading.

2. **One skill per dispatch.** A separate, independent rule about how a
   dependency is *phrased*, not who may hold it:

   > "The Skill tool takes one skill per call. A step that needs two
   > skills is two calls, not one call with two names."

   `validate_dispatch()` enforces this as a pure arity check.

## What the article got wrong or left out

Full analysis in the `/notes/` file linked above. In short: the
newsletter piece this round analyzed calls these "Ability Skills" and
"Procedure Skills" — terminology that doesn't match the real repo's own
vocabulary (`user-invoked` / `model-invoked`) at all — and never mentions
either of the two rules above. It presents "procedure skills" as nothing
more than developer-sequenced steps, when the real, structurally-enforced
property that makes the system safe is the universal reachability rule,
set in actual frontmatter (`disable-model-invocation: true` in Claude
Code, `policy.allow_implicit_invocation: false` in Codex's
`agents/openai.yaml`) — not developer discipline alone.

## Checked `/builds/` first

Nothing in this project already models invocation-authority tiers for a
skill/tool registry. `skill-md-validator` and `agent-md-validator` check
frontmatter *structure*; `policy-control-plane`'s write tiers model
*risk* of a write action; `orchestration-decision-engine` is a pluggable
rule router. None of them enforce who may call what, or how many names
one dispatch call may hold. This is a genuinely new, narrow mechanism.

## Proven against real text, not synthetic fixtures alone

Every fixture in `test_invocation_authority.py` is real data copied
verbatim from the cloned `mattpocock/skills` repo, not invented:

- Real tier assignments for ~24 actual skills (confirmed directly from
  each `SKILL.md`'s own frontmatter, and cross-checked against
  `engineering/README.md`'s own "User-invoked" / "Model-invoked"
  bucketing).
- `grill-with-docs/SKILL.md`'s real body (`Call the Skill tool twice,
  for "grilling" and "domain-modeling"`) — proves the extractor reads
  the "twice" form as two separate single-name calls, and both audit
  clean.
- `implement/SKILL.md`'s real body (two separate `Call the Skill tool
  with "X"` instructions, for `tdd` and `code-review`) — same proof, a
  second real instance.
- `to-spec/SKILL.md`'s real body (`tell the user to run
  /setup-matt-pocock-skills`) — proves the extractor correctly does
  **not** treat this as an operative dispatch call at all, matching the
  real repo's own documented workaround for a `USER_ONLY` precondition
  (phrase it as a human instruction, never a Skill-tool call).
- One deliberately malformed fixture built verbatim from the real doc's
  own named counter-example (`"not 'call it with X and Y,' which reads
  as a single call taking both"`) — proves the detector actually fires
  on exactly the anti-pattern the primary source calls out, not just on
  an invented worst case.
- A discrimination test: a hypothetical (never actually written this
  way in the real repo) call from one `USER_ONLY` skill into another is
  caught as an authority violation even though it's syntactically a
  valid single-name dispatch — proving the two checks are independent
  and neither one papers over the other.

21/21 checks pass on the real run. No bug found in this build's own
first draft, stated plainly rather than manufactured.

## Deliberately not built

- A real Claude Code / Codex harness integration reading actual
  `disable-model-invocation` frontmatter and `agents/openai.yaml`
  policy blocks directly off disk — this module takes a caller-supplied
  tier registry, the same "caller supplies what it already knows, the
  module never guesses" discipline as `pitch_cost_disclosure_check`'s
  feature keyword and `assessment.AssessmentRequest.gate_declined_scopes`
  elsewhere in this project.
- A Kanban-style task-queue state machine (the article's separate
  "BACKLOG → READY → IN PROGRESS → REVIEW → DONE" section) — a real,
  different mechanism, left as a named next-move rather than rushed in
  alongside this one.
