# policy-control-plane

A real, working implementation of the policy-evaluation and
payload-hash-bound approval model from an uploaded article, "Building an
Enterprise AI Control Plane for Agentic AI" (ACP) — applied to this
project's own already-proven tools, not a toy example. Full critical
analysis, including an uploaded three-part multi-tenant LLM architecture
series whose capacity-planning arithmetic was independently recomputed
and checks out, in
`/notes/ai-control-plane-and-multitenant-llm-analysis.md`.

## What's built, matching the article's own design

- **Three governance effects, not two** (`policy/model.py`'s `Effect`
  enum): `ALLOW`, `DENY`, `REQUIRES_APPROVAL` as a first-class third
  state, matching the article's own point that human approval should be
  "configuration, rather than a special-case branch hidden inside
  orchestration code."
- **The article's exact deterministic resolution rules**
  (`policy/evaluator.py`): disabled policies discarded → the
  highest-priority applicable policy wins → ties resolve by effect
  precedence `DENY > REQUIRES_APPROVAL > ALLOW` → no applicable policy
  defaults to `DENY`.
- **Parameter-level governance on the same operation**
  (`demo_policies.py`): the article's own example is
  `Billing Agent → Telco Billing MCP → createRefund → amount > 1000 →
  REQUIRES_APPROVAL → Finance`. This project's version is
  `trading-jarvis → prop-firm-mcp-server → prop_firm_size_check →
  contracts > 5 → REQUIRES_APPROVAL → Risk Desk` — same tool name, same
  operation, different governance outcome depending on the argument,
  via priority ordering between two policies on the identical selector.
- **The agent never reaches the real tool directly**
  (`governed_call.py`): `fn` (the real tool) is only ever invoked on
  `ALLOW` or on a successfully-verified resume. Proven with a call
  counter in `test_policy.py`, not just by checking the returned status
  string.
- **Payload-hash-bound approvals** (`policy/approval_store.py`): the
  one property the article names that this project's own prior HITL
  work (`/builds/agent-checkpoint-layer/`, built last round) didn't have
  — an approval is bound via canonical-JSON + SHA-256 to the *exact*
  payload it was requested for, and `verify_and_consume()` re-checks that
  hash before ever calling the real tool on resume.

## The security property this is really about

Without payload binding, a believable bug: a human approves "size check
for 10 contracts," and because the approval is only keyed by an ID, a
caller resumes it with *different* arguments — say, 999 contracts — and
that executes under the same approval. `test_policy.py` reproduces this
exact attack and shows it's rejected:

```
=== the single most important security property: payload-hash tamper detection ===
  [PASS] a resume with a TAMPERED payload (different contracts) was rejected
  [PASS] the real tool was NEVER called for the tampered payload
  [PASS] resuming with the ACTUAL approved payload (after the tamper attempt) succeeds

=== an approval can't be replayed twice ===
  [PASS] replaying an already-consumed approval is rejected
```

## A deliberate security choice worth stating explicitly

The article never says how its "condition tree evaluates to true" is
actually implemented. `policy/conditions.py` is deliberately **not**
`eval()` against a string expression — a policy condition is data a
non-engineer might plausibly edit, and `eval()` against anything short of
fully-trusted code is a real vulnerability, not a hypothetical one.
Conditions here are plain nested dicts (`{"field": "amount", "op": ">",
"value": 1000}`, `{"all": [...]}`, `{"any": [...]}`, `{"not": ...}`) —
JSON-serializable, safe to store, and interpreted by a fixed set of six
operators, never executed as code.

## Verification — real tests, no mocks for the enforcement boundary

```bash
python3 test_policy.py
```

25 checks, all passing on the real run: condition-tree evaluation
(comparisons, AND/OR/NOT, nesting, fail-closed on a missing field),
policy precedence and the default-DENY fallback, `governed_call`'s DENY
and REQUIRES_APPROVAL paths proven (via a call counter) to never reach
the real tool, the ALLOW path's result checked against a direct
`evaluate_size()` call, the full approve→resume cycle executing for
real, the payload-hash tamper rejection above, replay rejection, and
`canonical_hash`'s key-order independence.

## Using it

```python
from policy.evaluator import PolicyEvaluator
from policy.approval_store import ApprovalStore
from governed_call import governed_call, resume_governed_call
from demo_policies import POLICIES, size_check_tool

evaluator = PolicyEvaluator(POLICIES)
approvals = ApprovalStore("approvals.db")

result = governed_call(
    evaluator, approvals, agent="trading-jarvis", tool="prop-firm-mcp-server",
    operation="prop_firm_size_check", payload={"tier": "50K", "symbol": "ES", "contracts": 10},
    fn=size_check_tool,
)
# result["status"] == "pending_approval" — 10 > 5, so a human needs to look.

approvals.decide(result["approval_id"], approved=True, approver="risk.desk@firm.example")

final = resume_governed_call(
    approvals, result["approval_id"],
    payload={"tier": "50K", "symbol": "ES", "contracts": 10},  # must match exactly
    fn=size_check_tool,
)
# final["status"] == "executed"
```

## Extended: ask_human() as a distinct, model-initiated primitive

Added from a second source — "The Harness Is the Product: How Agents Are
Actually Built in 2026" (Andrii Tkachuk) — see
`/notes/harness-is-the-product-analysis.md`. The article draws a sharp
architectural line this build didn't have until this round: "Model-
initiated clarification and policy-enforced approval look similar on
screen, but they belong to different layers." `governed_call`'s
REQUIRES_APPROVAL path is the policy-enforced half — the model never
calls it, the harness intercepts unconditionally. `policy/clarification.py`
is the other half: `ask_human()`/`answer()`, a primitive the model itself
chooses to call when it's missing information it needs — "which of two
connected task systems to use," whether "the payments service" means
staging or production — with its own separate SQLite-backed store, not a
second status bolted onto `approvals`.

`test_clarification.py` (16 checks, all passing) proves the two stay
genuinely separate rather than just asserting it: answering a pending
clarification leaves an unrelated pending approval's status completely
untouched, and deciding an approval leaves an unrelated clarification's
status untouched too — then runs the article's own worked example
end to end (resolving "staging" vs. "production" via `ask_human()`
changes what `governed_call` later sees and decides), and proves the
one invariant that actually matters for security: a production restart
is gated by `REQUIRES_APPROVAL` identically whether or not the model
ever called `ask_human()` first — approval enforcement is a property of
the payload and the policy, never of whether a clarification round-trip
happened.

```bash
python3 test_clarification.py
```

## What's cut, and why

This implements the ACP article's policy-evaluation and approval-binding
model — the part that's concrete, implementable, and immediately usable
against real tools this project already has. Not built: the FastAPI/
PostgreSQL/React/Entra-ID enterprise portal, Redis runtime cache, agent
registry UI, or role-based admin console the article describes — none of
that is needed to prove the governance *model* works, and building a
web portal nobody asked for around a single local Python project would
be padding, not substance. The companion multi-tenant LLM series'
subject matter (Kubernetes namespaces, regional deployment, Kafka
usage-event streaming, real tenant traffic) describes infrastructure
this project doesn't have and isn't the right next build here either —
its contribution to this round was the independently-verified capacity-
planning arithmetic in the analysis note, not a second build.

From the Harness-article round: of the 12 harness components that
article names, most already have a real build elsewhere in this project
(credited, not re-built, in `/notes/harness-is-the-product-analysis.md`)
— `ask_human()` above was the one genuine gap. Not built: the operation-
catalog progressive-disclosure layer (`list_capabilities`/
`search_operations`/`load_operation`), a sandboxed code-execution
runtime, model routing, and channel-agnostic surface adapters — each
real and credited as a plausible future gap, but materially bigger scope
than this round's one addition, and none of them has the same direct,
narrow "this project clearly doesn't have this specific thing" signal
`ask_human()` did.

## Extended: VIAB/DBO verified-identity token-exchange chain

Added from the OKF/production-AI-systems article bundle — "The Verified
Identity Agent Bridge" (Natarajan Selvaraj), one of five articles
analyzed in `/notes/okf-rag-agentic-bundle-analysis.md`. That round's
named "within a week" next move. `policy/identity_bridge.py`:

- **`SimulatedIdP`** — a stand-in for a real enterprise IdP (no live one
  reachable from this sandbox, same standing restriction as every build
  here needing a live external service), implementing only the two
  steps VIAB actually depends on: a user directory (the IdP's own
  source of truth) and PKCE-bound authorization-code issuance/exchange.
- **`IdentityBridge` (VIAB)** — verifies a human via delegated OAuth
  Authorization Code + PKCE, resolves canonical identity from the IdP's
  directory, and `assert_downstream()` returns an explicit per-request
  context dict — never a token of any kind. For when the downstream
  surface (the article's own example: a low-code agent platform) cannot
  validate a user-audience token directly.
- **`DelegatedBoundaryToken` (DBO)** — the article's own named companion
  pattern, for the opposite case: downstream CAN validate a token
  directly, so the bridge mints one scoped to that specific audience
  (a minimal HMAC-signed claim set, not a full JWT library, since no
  live IdP signing keys exist here to fetch) and forwards that instead.

Kept as two structurally distinct mechanisms rather than one function
with a flag — `test_identity_bridge.py`'s `TestViabAndDboStayDistinct`
proves it directly: VIAB's context dict never contains a token-shaped
string, DBO never returns a bare context dict. 15/15 checks pass,
including single-use authorization codes, PKCE-verifier mismatch
rejection, expired-code rejection, token audience/expiry/signature
rejection, and a wrong-signing-key check (a downstream service that was
never given the real shared key can't validate a token forged for it).

## Extended: the Blueprint article's stage/confirm/commit write-tier pattern

Added from the same bundle's "A Blueprint for Production Agentic AI
Systems in the Enterprise" — credited in the analysis note as "the
single most load-bearing mechanism across all five articles." That
round's named "2-3 week" next move, extending this build rather than
starting a new one. `policy/write_tiers.py`:

- **Three risk tiers** (`RiskTier`): `immediate` (commits on request, no
  staging), `confirm` (staged, then committed only against the exact
  pinned payload), `step_up` (confirm, plus a FRESHLY re-verified
  identity at commit time).
- **`classify_tier()`** reuses `policy/conditions.py`'s safe nested-dict
  evaluator — the same non-`eval()` discipline as `PolicyEvaluator` —
  and fails toward MORE friction, not less: an unmatched write defaults
  to `step_up`, never `immediate`.
- **`guard_write()`** — the article's own named enforcement function.
  **`WriteStager`** is the "backend-signed context pinning exactly what
  will be written," reusing `approval_store.py`'s `canonical_hash()`
  directly so the two modules' notion of "the same payload" can never
  drift apart.
- **The `step_up` tie-in to VIAB**: committing a `step_up` write requires
  a `VerifiedIdentity` from `identity_bridge.py` verified within a
  configurable freshness window (default 60s) — a stale identity, even a
  genuinely-verified one from earlier in the session, is refused. This
  operationalizes "step_up" literally (re-authentication), not as a
  bigger rubber stamp on an identity the agent already had lying around.

How this differs from `governed_call`'s existing `REQUIRES_APPROVAL`,
deliberately: that answers "is a human allowed to approve this at all,"
gated by an org-written policy; this answers "how much friction does
*committing* it need," a classification independent of whether a
separate approval workflow exists. `demo_write_tiers.py` reuses
`demo_policies.py`'s real `size_check_tool()` unmodified, with tier
rules set at the same 1/5-contract thresholds — so a large position-size
write is both routed to Risk Desk (via the existing policy) AND requires
step-up re-authentication to commit (via the new tier).

16/16 checks pass in `test_write_tiers.py`, including the full real
stage→commit cycle executing `size_check_tool()` for real, a tampered
commit payload rejected with the real tool proven (via a call counter)
never reached, double-commit rejection, and the step_up path exercised
three ways: no identity at all (refused), a stale identity (refused),
and a genuinely fresh one from a real `IdentityBridge.verify()` call
(succeeds). **One real test-fixture bug found on the first run, not in
the module itself**: the test payloads used `"TPT50K"` as the tier
string, but `PropFirmAccount`'s real valid tiers are `"25K"/"50K"/
"75K"/"100K"/"150K"` — caught immediately by the first real run against
the real class, fixed in the test fixtures (the module needed no
change). `python3 -m unittest discover -p "test_*.py"` across the whole
build: 31/31 (the two newer unittest-based suites; the two earlier
custom-runner suites, `test_policy.py`/`test_clarification.py`, still
pass cleanly when run directly — confirmed no regression from this
round's changes, since neither existing module was touched).

## Extended: okf-navigator's check_module_impact, adapted (not forced)

`/builds/okf-navigator/`'s OKF-format module-dependency-impact mechanism
is wired in a third time (first `/builds/trading-jarvis/`, then
`/builds/interface-lift-toolkit/`), but this build has no LLM
tool-dispatch loop to register it as a tool against — it's a plain
governance library, not an agent harness. Stated plainly rather than
forced into a pattern that doesn't fit: `okf_impact.py`'s
`check_module_impact(module, max_hops=2)` is a directly-importable
Python function plus a small CLI, the same way every other function in
this build is exposed.

```bash
python3 okf_impact.py policy/evaluator.py
python3 okf_impact.py policy/write_tiers.py --max-hops 1
```

`okf_knowledge/` is a new, 13-concept bundle (not shared with
trading-jarvis's or interface-lift-toolkit's), built by grepping this
build's own real imports first. Two real, honestly-reported findings
from that grep: `policy/__init__.py` re-exports most of this package but
is itself never imported anywhere in this repo (confirmed zero hits for
a bare `import policy`/`from policy import`) — AND, separately,
`policy/__init__.py`'s own re-export list predates three later modules
(`policy/clarification.py`, `policy/identity_bridge.py`,
`policy/write_tiers.py`), none of which it imports at all; and
`policy/clarification.py` is itself a real, shipped, test-covered module
with zero real consumers among this build's own shipped modules. Neither
is a bug — nothing in this repo relies on the package-level surface
either way — both are stated because the real import graph makes them
directly checkable rather than assumed. `test_okf_impact.py` (20/20)
proves the real hop structure, including a genuine 2-hop-only chain
(`policy/approval_store.py` → `policy/write_tiers.py` →
`demo_write_tiers.py`) confirmed by hand against the real grep, and a
permanent regression test for the exact negated-reference-markdown-link
bug class found and fixed in interface-lift-toolkit's bundle last round
— this bundle's own negative statements were written as plain code text
from the start, specifically to avoid it, and the test confirms they
didn't recreate it.

Also ran `/builds/okf-navigator/drift_check.py` (a new tool, built the
same round, generalizing a real before/after staleness demonstration
into a reusable AST-based re-grep against any `okf_knowledge/` bundle)
against this build's own bundle: **zero drift found on the very first
real run** — the only one of the four bundles checked that round to
come back clean immediately, confirming this one was built completely
the first time. Trading-jarvis's and interface-lift-toolkit's bundles
each had real, previously-undocumented drift the same tool found and
fixed — see `/builds/okf-navigator/README.md` for what.

## What's cut from this round's three articles, and why

Checked against all five bundle articles' mechanisms before building:
`SecurityTrimmedIndex`'s ACL-filtered-query pattern (the bundle's third
named next move) got its own standalone build,
`/builds/security-trimmed-index/`, rather than extending this one — it's
a search-ranking boundary, not a governance-decision boundary, and
forcing it in here would blur what each module is actually for. Not
built in `write_tiers.py`: the article's own full HR/workplace/
procurement/travel multi-domain leave-request example — the
generalizable tier mechanism it depends on is what's proven here,
against this project's own real prop-firm domain, rather than
re-narrating a four-department example this sandbox has no systems-of-
record for.

## Extended: Mandate-revalidation-on-resume (`policy/mandate_store.py`)

Closes a gap this build's own README previously left open, named
directly by `/builds/dsh-thread-mandate/`'s own write-up (that build's
standalone reimplementation of `deepseek-ai/dsh-superagent-prototype`'s
domain model): this package already had `ApprovalStore`'s single-use
approvals (pending → approved → consumed, spent the moment it's used),
but no concept of a grant that outlives one execution and gets
revalidated only at resume.

`MandateStore` carries the three governing rules over directly rather
than re-deriving them: ending a unit of work (`end_unit_of_work()`)
never revokes its Mandate and never consults the evaluator at all; only
an explicit `withdraw()`, or a failed revalidation **at an actual
resume**, revokes it; and revalidation reuses this package's own real
`PolicyEvaluator` against the Mandate's original `(agent, tool,
operation, context)` selector, so "the current policy set no longer
grants this" means exactly the same ALLOW/DENY/REQUIRES_APPROVAL
resolution every other call in this build already goes through — not a
second, disconnected rule.

Proven against this build's own real `demo_policies.py`/
`size_check_tool()` (the same classes every other interface in this
project calls, not a toy example): a Mandate granted for a 5-contract
size check under the baseline policy (ALLOW up to 5 contracts) ends its
unit of work cleanly, then is correctly revoked on resume once a
stricter policy set (REQUIRES_APPROVAL above 3 contracts) is introduced
— the exact same context, re-evaluated fresh at resume time, not
re-checked the moment the stricter policy appeared. 18/18 tests pass on
the real run (`test_mandate_store.py`), including a real SQLite close/
reopen round trip proving the revoked/withdrawn status is durable, not
in-memory only, and a direct proof that withdrawal and policy-driven
revocation are structurally distinct (resuming a withdrawn Mandate
fails on the withdrawal check even when the evaluator would still say
ALLOW). No bug found in this module's own first draft, stated plainly
rather than manufactured.

The new module's own `okf_knowledge/policy-mandate-store.md` concept
file was added to this build's existing OKF bundle, and
`/builds/okf-navigator/drift_check.py` was re-run afterward — it
correctly flagged the real, undocumented new consumer edges onto
`policy/evaluator.py` and `policy/model.py` before the bundle was
updated, then came back clean once they were added, the same real
drift-detection discipline that bundle's own build round established.

## Extended again: the Blueprint article's full text, and its execution ledger

The Blueprint article's complete text (not the earlier PDF-bundle
excerpt `write_tiers.py` was built from) arrived in a later round. Its
own literal `guard_write()`/`Domain` code was checked directly against
`write_tiers.py` — faithful in substance (same three tiers, same
fail-toward-more-friction rule), with the already-built
stage/commit-and-pinned-payload flow being a real, deliberate
strengthening over the article's simpler boolean checks, not a
divergence needing a fix.

The fuller text's one genuinely new, well-specified mechanism not in
the PDF excerpt: `policy/execution_ledger.py` — `ActionStatus`
(`staged`/`confirmed`/`committed`/`failed`/`unknown`), with `unknown`
as the honest state for a call that timed out mid-flight (never
silently retried or dropped), `reconcile()` resolving an `unknown`
entry against an idempotent probe of the real system of record, and
`batch_needs_compensation()`/`compensate_batch()` undoing exactly the
committed step of a genuine partial-success batch (never run
reflexively on any other batch state). Checked `/builds/` first:
`interface-lift-toolkit`'s `ledger.py` is an unrelated performance
ledger; `agent-checkpoint-layer`'s WAL checkpoints a workflow's own
stage transitions, which never represent a genuinely ambiguous
in-flight call the way this does. Proven against the real
`set_position_size()` tool (15/15 tests), including a real
seat-reservation-commits/card-charge-fails compensation scenario. Full
write-up: Addendum 5 in `/notes/okf-rag-agentic-bundle-analysis.md`.

Deliberately not built this round: wiring `execution_ledger.py` into
`write_tiers.py`'s `commit_write()` itself, and the article's
token-budget gateway, redaction-by-destination table, and
evaluation-gate config — each a real next move, left unbuilt in favor
of one well-tested mechanism this round.

## Three further next-moves done in one round, not a subset

Addendum 6 in `/notes/okf-rag-agentic-bundle-analysis.md`. (1)
**`execution_ledger.py` wired into `commit_write()`** — a new optional
`ledger`/`batch_id` parameter routes the real `fn(**payload)` call
through `ExecutionLedger.execute()` instead of a bare call: a
committed write now produces a real ledger row, a plain exception
raises `WriteExecutionFailed` (with the ledger entry still recorded as
`FAILED`), and an `AmbiguousOutcome` raises the distinct
`WriteOutcomeUnknown`, pointing the caller at `ledger.reconcile()`
rather than silently retrying. With no `ledger` supplied, behavior is
exactly as before. 5 new tests (51/51 total). One real test-fixture
bug caught on the first run: the new tests' payloads used
`contracts=1`, which classifies `IMMEDIATE` and is never staged at
all — fixed to `contracts=2` (`CONFIRM` tier) so there's a real
`write_id` to commit.

(2) **`policy/token_budget_gateway.py`** — the Blueprint's
sensitivity-based model routing (`route_model()`, failing toward
`NoEligibleModelTier` rather than a cheaper-but-uncleared tier) plus a
three-level token budget (`TokenBudgetGateway`: per-request/
per-user-daily/per-domain-monthly, all three checked before any
counter is mutated). Checked `/builds/` first — nothing in this
project enforces a multi-level LLM token budget or routes by data
sensitivity. 14/14 tests pass, including day/month counter rollover
and a direct check that a failed budget check reserves nothing at any
level. **Three real test-fixture bugs caught on the first run**: three
tests requesting more tokens in one call than the per-request cap
allowed, when they meant to exercise the daily/monthly rollover
instead — fixed by chunking the requests into per-request-sized calls.

(3) **`policy/redaction_vault.py`** — the Blueprint's redaction-by-
destination table (`Destination.MODEL`/`TELEMETRY`/`EVAL`, each field
getting `PASS_THROUGH`/`REDACT`/`VAULT` independently per destination)
with a request-scoped `PIIVault` for reversible pseudonyms. Related to
but distinct from `/builds/html-ai-sanitizer/`: that module conceals
whole HTML elements before extraction; this one redacts named fields
of an already-structured record, with the per-destination action as
the real new idea. An unclassified field fails toward `REDACT` at
every destination. The vault's request-scoping is enforced by object
capability, not a permission check: each `PIIVault` instance only
holds the tokens it minted, so a different request's vault instance
cannot resolve another's token — proven directly, not just described.
9/9 tests pass on the first real run, no bug found.

Both new modules got their own `okf_knowledge/` concept files, honestly
reporting zero real consumers yet; `drift_check.py` caught one real,
immediate omission on the first run (`execution_ledger.py`'s own
concept file hadn't listed `write_tiers.py` as a consumer after move 1
wired them together) — fixed, then re-confirmed clean across all four
of this project's real `okf_knowledge/` bundles. All 74 of this
build's tests re-run via `python3 -m unittest discover` (run from
inside this directory — `okf_impact.py` resolves its bundle path
relative to cwd, so running discovery from the repo root instead trips
an unrelated, pre-existing path issue in that one file, not a
regression from this round's work), confirming zero regression.

## `policy/egress_gateway.py` (from "Karpathy's Agentic Engineering Lifecycle Explained")

A real, default-deny egress destination allow-list, from the Govern
stage of Google's real Agents CLI lifecycle (see
`/notes/karpathy-agentic-engineering-lifecycle-analysis.md`), built
against Google Cloud's own real Agent Gateway — checked directly
against Google Cloud's own documentation before building this, not
assumed from the source article alone: Agent Gateway really is
default-deny ("by default, all connections are blocked unless an
explicit IAM policy grants access"), matching the fail-toward-less-
access discipline `write_tiers.py`/`token_budget_gateway.py` already
use elsewhere in this build, arrived at independently from a different
real source. The article's own exact worked example is reproduced
literally: an agent permitted to reach only `api.example.com` and
`docs.example.com`, with every other destination blocked.
`check_destination()` is the decision point; `gated_fetch()` wraps a
real network-call function so a denied destination never reaches it
at all — proven with a call counter in
`test_denied_destination_never_invokes_the_real_fetch`, not just
documented as the intent. Distinct from this build's own
`token_budget_gateway.py` (caps HOW MUCH an agent may spend, never
WHERE it sends a request) and from `/builds/html-ai-sanitizer/`
(conceals content already in the conversation, never which network
destination a tool may reach). 16/16 tests pass on the real run,
including the article's own exact allow-list example, a wildcard-
subdomain match that correctly excludes both the bare apex domain and
an unrelated same-suffix hostname (`notexample.com` vs. `*.example.com`),
and a real empty-policy default-deny check. No bug found in this
module's own first draft.

**A real, pre-existing stale assertion found and fixed while checking
the baseline before this extension, not caused by it**: running
`test_okf_impact.py` before touching anything surfaced a failing
hop-2-only-consumer snapshot check — the real set had grown to include
`policy-execution-ledger.md`, which `drift_check.py` confirmed was a
genuine, correctly-documented edge (`write_tiers.py` was wired to
`execution_ledger.py` in a later round than when this specific
snapshot assertion was last updated), not a bug. Fixed by verifying
the new edge by hand against the real import graph, then updating the
hardcoded expected set — per this project's own "correct yourself in
public" rule, rather than silently loosening the check. A new
`okf_knowledge/policy-egress-gateway.md` concept file was added,
honestly reporting zero real consumers yet; `drift_check.py` re-run
clean across all four of this project's real `okf_knowledge/` bundles
afterward (18 modules checked for this build, up from 17). All of this
build's own pre-existing test files re-run individually (both the
`unittest`-collectible ones and the four custom-runner scripts this
build also uses), confirming zero regression from this round's work.

## `policy/review_gate.py` — the 2-3-week follow-up to
`/builds/test-integrity-guard/independent_verification_check.py`

Wires that build's own evidence-independence mechanism (plus its
`same_session_risk()` sibling) into this build's real governance
pipeline, rather than leaving either as a standalone classifier nobody
calls. Four files copied in unmodified from
`/builds/test-integrity-guard/` (same cross-build-reuse convention as
`prop_firm_*.py` elsewhere in this project, each with its own
attribution docstring added): `test_integrity_guard.py`,
`independent_verification_check.py`, plus the two new modules built
there this same round, `combined_review_risk.py` (composes
`same_session_risk()` + `IndependenceVerdict` into one
`CombinedRiskVerdict`) and `evidence_collector.py` (classifies real
shell-command transcripts into `EvidenceItem`s).

`review_gate.py`'s own `guard_code_change_write()` refuses a code
change *before it ever reaches* this build's existing `write_tiers.py`
staging flow when `assess_code_change_review()` comes back
`UNMITIGATED_HIGH_RISK` — raising `ReviewRiskTooHigh` with nothing ever
staged. Anything else proceeds to the normal `guard_write()` tier flow
exactly as before, with the computed verdict and reason attached to the
result for audit. Deliberately **not** a replacement for
`write_tiers.py`'s own `guard_write()`: that function still decides how
much commit friction a cleared write needs (immediate/confirm/
step_up); this gate only decides whether a code change is allowed to
reach that decision at all. 7/7 tests pass in `test_review_gate.py`,
including a direct check that the refusal happens before anything is
staged (inspecting the stager's own internal write list, not just
catching the exception) and that `INDEPENDENT_REVIEW_MITIGATES` still
proceeds to staging rather than being silently treated as fully clean.

All 97 of this build's own tests re-run after adding the five new
files (`unittest discover` plus the four custom-runner scripts), zero
regression. `okf_knowledge/` gained five new concept files
(`policy-test-integrity-guard.md`, `policy-independent-verification-
check.md`, `policy-evidence-collector.md`, `policy-combined-review-
risk.md`, `policy-review-gate.md`) and `policy-write-tiers.md`'s own
Consumers section was updated for the new real edge
(`review_gate.py` imports `TierRule`/`WriteStager`/`guard_write`);
`okf-navigator`'s `drift_check.py` confirmed zero drift across all 22
modules in the bundle afterward (up from 18).

## Extended again: Orchestrator-workers and Evaluator-optimizer, from
## "Building Effective Agents" (Anthropic)

Two of the three suggested next-moves from
`/notes/building-effective-agents-analysis.md`
(`/builds/orchestrator-evaluator-primitives/`), wired into THIS build's
own real policy set rather than left as standalone demos — matching the
exact proof-against-a-real-pipeline discipline the first next-move
(`majority_vote()` wired into `defender-loop-verifier`) already used.

`orchestrator.py` and `evaluator_optimizer.py` are copied in unmodified
(same cross-build convention as `prop_firm_*.py`, `memory_layer.py`/
`persistence.py` elsewhere in this project), along with `aggregation.py`
(the Parallelization primitives `orchestrator.py` itself reuses for
dispatch/combine rather than reimplementing).

**`policy/audit_orchestrator.py`** — Orchestrator-workers against this
build's own real policy set: `audit_policy_domain()` dynamically breaks
"audit this policy domain" into one subtask per DISTINCT
(agent, tool, operation) selector actually present in `demo_policies.
POLICIES` right now — the subtask count grows or shrinks as policies are
added or removed, never hardcoded, which is exactly the property the
source article names as what separates this pattern from
Parallelization's fixed sectioning. Each worker subtask calls the real
`PolicyEvaluator` (no stand-in needed — policy evaluation is already
deterministic, model-free code) under an empty context, and also scans
the real policy list directly for whether the operation carries any
REQUIRES_APPROVAL or DENY rule at all; the synthesis step rolls every
subtask's audit into one `ComplianceReport` naming exactly which
operations have no approval gate anywhere. 3/3 tests pass in
`test_audit_orchestrator.py`, including a real proof the breakdown is
genuinely dynamic (adding one new policy to the real set changes the
very next audit's subtask count from 1 to 2, with zero code change) and
a negative control (an operation that's only ever ALLOW, with no gate at
all, is correctly flagged rather than the detector staying silent).

**`policy/payload_optimizer.py`** — Evaluator-optimizer against the same
real policy set: `optimize_payload_for_allow()` repeatedly proposes a
tool-call payload and asks the real `PolicyEvaluator` whether it clears
to ALLOW outright, with zero human approval needed. Only the generator
half is a scripted stand-in (`propose_fn` — there's no live model in
this sandbox to actually invent new payload values); the evaluator half
needs no stand-in at all, since it's the same unmocked `PolicyEvaluator`
every other interface in this build already calls. 4/4 tests pass in
`test_payload_optimizer.py`, including the real end-to-end trace against
`demo_policies.POLICIES`'s actual `contracts > 5` rule (starting at
`contracts=8`, three rejected attempts stepping down to `contracts=5`
before the fourth attempt clears to ALLOW — recomputed by hand against
the real condition before trusting the test), a feedback string proven
to name the real policy ids that actually fired (`require-approval-
large-size` then `allow-trading-jarvis-routine-size`, not fabricated
text), and an honest exhaustion case (too few attempts to climb down
from `contracts=100` reports `accepted=False` with the real attempt
history, never a silent success on a payload that's still gated).

All 104 of this build's own `unittest`-discovered tests pass (up from
97), plus `test_policy.py`'s separate custom-runner checks, zero
regression. `okf_knowledge/` gained five new concept files
(`aggregation.md`, `orchestrator.md`, `evaluator_optimizer.md`,
`policy-audit-orchestrator.md`, `policy-payload-optimizer.md`), and
`policy-evaluator.md`/`policy-model.md`'s own Consumers sections were
updated for the two new real edges; `okf-navigator`'s `drift_check.py`
confirmed zero drift across all 27 modules in the bundle afterward (up
from 22).

**One real, honest finding caught while re-running the existing suite,
not manufactured**: `test_okf_impact.py`'s own hardcoded hand-verified
snapshot (the exact set of start nodes with a real hop-2-only consumer)
failed the moment this round's new files existed — `aggregation.md`'s
real hop-1 consumer is `orchestrator.md`, and `orchestrator.md`'s own
real hop-1 consumer is `policy-audit-orchestrator.md`, so starting from
`aggregation.md`, hop 2 now reaches a node hop 1 doesn't. A real, correct
new edge, confirmed clean by `okf-navigator`'s `drift_check.py` against
this same bundle before the snapshot was updated — the exact same
"correct yourself in public, don't silently loosen the check" pattern
the file's own comment already documents for `policy-execution-
ledger.md` from an earlier round.

## Extended: an opt-in compressing mode for `payload_optimizer.py`

From a pasted article, "The $800k AI Skill Stanford Just Open-Sourced
And Why Your Agents Still Crash" (`/notes/
stanford-cs329a-reflection-circuit-analysis.md`) — the same round that
built `/builds/orchestrator-evaluator-primitives/compressing_evaluator_
optimizer.py`, wired in here as this build's own same-day "doesn't grow
unbounded either" next-move. `compressing_evaluator_optimizer.py` and
`compaction_loss_check.py` are copied in unmodified alongside the two
modules already here.

**`optimize_payload_for_allow_with_compression()`** is the opt-in
mode, sitting alongside the existing `optimize_payload_for_allow()`
rather than replacing it — same real, unmocked `PolicyEvaluator`, same
honest accept/exhaust semantics, but for a longer negotiation whose
raw rejection history would otherwise accumulate unbounded the same
way the article's own reflection-circuit failure mode describes.
`_default_payload_compress_fn()` groups rejections by their CORE
evaluator reason (`policy {id!r} (priority=N) matched`, identical
across every payload the same policy rejects, since the reason text
never mentions the payload value) rather than the full feedback text —
real compression (several rejections against the same policy collapse
into one line), not a no-op that only passes the loss check because
nothing was ever deduplicated. `parse_last_payload_from_context()`
lets a `propose_fn` read "what was tried most recently" out of either
the raw growing transcript or a compressed summary.

5/5 new tests pass in `test_payload_optimizer.py`, including a real
`contracts=10 → 5` negotiation that fires exactly one compression
(right after the third straight rejection, before the fourth payload is
even proposed) and still reaches ALLOW afterward; the compressed
summary proven to actually replace the raw transcript as the next
attempt's context (not just recorded as a side event); a lossy custom
`compress_fn` correctly raising `CompressionDroppedAReason` rather than
being silently trusted; and a direct, isolated proof the default
summarizer really deduplicates (three distinct payloads rejected by the
identical policy collapse into one line naming all three, not three
separate lines).

**One real bug found and fixed while building this, not the source**:
the first draft of `policy-payload-optimizer.md`'s own concept-file
body described what the module imports using markdown links —
`additionally imports [compressing-evaluator-optimizer.md](...)` —
which `okf-navigator`'s `navigate()` reads as a real graph edge
regardless of where in the file it appears, not just under `##
Consumers`. Since `payload_optimizer.py` is the CONSUMER of those two
modules, not their source, that sentence manufactured a backward
phantom edge — the exact same bug class `policy-init.md`'s own
negated-reference text already guards against, just triggered by a
correctly-directed import statement written with the wrong markup
instead of a negated one. Caught by `test_okf_impact.py`'s own
hop-2-only snapshot check disagreeing with the hand-verified set on the
very next run; confirmed via `drift_check.py` that the two new modules'
own `## Consumers` sections already declared the real edges correctly,
then fixed by rewriting the sentence as plain backtick text, with no
test-snapshot change needed once the phantom edge was gone.

109 unittest-discovered tests pass (up from 104), plus `test_policy.py`
and `test_okf_impact.py`'s own custom-runner checks, zero regression.
`okf_knowledge/` gained two new concept files (`compaction-loss-
check.md`, `compressing-evaluator-optimizer.md`); `okf-navigator`'s
`drift_check.py` confirmed zero drift across all 29 modules in the
bundle afterward (up from 27).
