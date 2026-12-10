# Subagent Admission Pool

A standalone, dependency-free Python reimplementation of the real
subagent admission-control mechanism in `deepseek-ai/deepseek-harness`
(DeepSeek's open-source agent harness, `dsh`) -- full analysis in
`/notes/deepseek-harness-analysis.md`.

The real source
(`packages/subagent/subagent/src/names.ts` and `activation.ts`) builds
every multi-agent delegation feature in that harness on two small,
precisely-specified primitives. Both were read directly from the real
code, not guessed from a README, and reimplemented independently here
(not ported or copied).

## `SiblingNameReservations` -- claim a name before you can race on it

A creator claims a child's name **synchronously**, before any
await/yield point, so two concurrent creations under the same parent
can never both win the same name. Omitting a name selects the first
free `agent-N`; a requested name must match
`^[a-z][a-z0-9-]{0,31}$` (1-32 lower-case letters/digits/hyphens
starting with a letter -- short enough that a 36-character UUID can
never collide with it) and must not already be taken, either by a name
already committed to the creator's catalog or by another reservation
still pending under that same creator.

```python
from admission_pool import SiblingNameReservations

reservations = SiblingNameReservations()
r = reservations.reserve(parent, committed={"reviewer"}, requested="checker")
# ... start the child ...
r.release()  # on commit to the catalog, or on startup failure
```

A real, documented subtlety reproduced and tested here: a release
firing late, after a *later* reservation for the same creator has
already emptied out and replaced the pending set, must not delete that
newer set. The fix is checking that the map still holds the *exact
same set object* the release closes over, not just that the key still
exists -- `test_a_stale_release_does_not_drop_a_later_reservation`
proves this directly rather than trusting the comment.

## `ActivationPool` -- a shared capacity pool that refuses to queue

One pool per subagent-tree root. `reserve(capacity)` either allocates a
slot and returns an idempotent release, or raises
`ActivationLimitReachedError` **immediately** -- deliberately with no
queue. The real source's own stated reason, enforced here rather than
just repeated: "a parent waiting for descendants must not wait for its
own occupied slot." Only descendants ever reserve a slot, so the pool
starts empty regardless of how many ancestors sit above it --
`test_the_root_itself_never_consumes_a_slot` proves a capacity of 8
admits exactly 8 descendants, not 7.

```python
from admission_pool import RootPools

pools = RootPools()
release = pools.pool_for(root).reserve(capacity=8)
# ... run the child ...
release()
```

`RootPools.capacity_of(root, limit)` reports `{running, limit}`
directly from the pool, including the real source's own documented
edge case: lowering the limit never evicts a resident child, so
`running` can legitimately exceed `limit` right after a decrease --
`test_running_can_exceed_limit_after_a_decrease` locks that in rather
than letting a future "helpful" clamp silently change the behavior.

## Checked `/builds/` first

Nothing in this project implements synchronous per-creator name
reservation with duplicate/invalid rejection, or a shared,
non-queueing capacity pool with symbol-token slots. The closest
existing builds are a different shape: `agent-checkpoint-layer`
checkpoints one linear workflow's stage transitions,
`dsh-thread-mandate` (from an unrelated, earlier DeepSeek source,
`deepseek-ai/dsh-superagent-prototype` -- confirmed by direct grep
that the two repos share no terminology, despite the coincidental `dsh`
abbreviation) governs Mandate/Subscription authorization fan-out, and
`interface-lift-toolkit` is a tool registry. None of them do admission
control for a pool of concurrently-running children.

## Proven

```bash
python3 -m unittest test_admission_pool -v
```

**29/29 tests pass**, including:

- Every real validation edge case for names: the exact regex, the
  rejection of the root name `lead`, and the explicit 36-char-UUID
  non-collision case the source itself names as the reason for the
  32-character cap.
- First-free-ordinal selection correctly skipping both committed AND
  pending names.
- A failed (invalid/duplicate) reservation attempt leaving no trace --
  the very next natural request still gets `agent-1`, not `agent-2`.
- The same requested name succeeding under two different parents.
- Release idempotency for both the name reservation and the capacity
  pool.
- The stale-release-after-replacement subtlety above, reproduced as a
  real failing-then-passing sequence, not just asserted in prose.
- Capacity-pool admission raising immediately with no queue, and the
  pool's size staying unchanged by the rejected attempt.
- Two different roots getting fully independent pools.
- The root itself never consuming a slot.
- `running` correctly exceeding `limit` after a configured decrease,
  with a fresh reservation against the new limit still correctly
  refused.

No bug found in this round's build, stated plainly rather than
manufactured.

## Deliberately not built

- The surrounding `SubagentManager`/`Activation` state machine itself
  (materializing a child process, cold resume, delivery to
  `parent`/`caller`, catalog persistence) -- the real source's
  `manager.ts` is 1,589 lines wiring these two primitives into a full
  local/external-process lifecycle; reproducing that needs a real
  process/session layer this sandbox has no reason to fake.
- The `ACP`/Codex/Claude Code external-provider backends -- each is a
  real wire protocol to a separate running agent process, not a
  generalizable mechanism.
