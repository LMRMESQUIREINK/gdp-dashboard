# Sequential Numbering Guard

Independent Python reimplementation and test of a real, well-engineered
mechanism found by reading `akaunting/akaunting` (BUSL-1.1, a Laravel
accounting app for small businesses/freelancers) directly — not copied
or executed from it; this sandbox has no PHP/Laravel runtime to run the
original against. Full write-up: `/notes/akaunting-analysis.md`.

## What this is

Akaunting lets two or more users create invoices/transactions/bills
concurrently per company. Assigning each one a sequential, gap-minimal
document/transaction number under concurrency is a real distributed-
systems problem, and the real source has two load-bearing pieces:

1. **`App\Utilities\Numbers::transaction()`** — a per-company,
   reentrant, fail-open cache lock serializing the critical section.
2. **A retry algorithm** (`CreateDocument::checkNumber()`,
   `Document::getNextAvailableDocumentNumber()`,
   `CreateTransaction::checkNumber()`, `TransactionNumber::getNextNumber()`)
   that walks forward past already-taken numbers when a submitted
   number conflicts, guarding against a misbehaving number generator.

Both are ported here (`company_lock.py`, `number_resolver.py`) and
proven with real multi-threaded tests, not just read and trusted.

## 1. The lock is OFF by default

`config('app.numbers.lock')` reads `env('APP_NUMBERS_LOCK', false)` —
the shipped config comment says it's meant "for installs whose servers
share a cache store that locks, like Redis." Most self-hosted installs
(file/database cache) run the number-assignment critical section
completely **unlocked** out of the box.

`test_company_lock.py::TestRaceWithoutTheLock` reproduces the actual
race this allows: 6 real OS threads concurrently "allocate the next
number" for the same company, each with a deliberate delay inserted
between reading the current number and claiming it (to force genuine
interleaving rather than hope timing alone produces it). Without the
lock, duplicates occur, every run. `TestLockPreventsTheRace` runs the
identical scenario with the lock engaged — zero duplicates, across 10
threads, every run.

## 2. The lock fails open, three ways — and is reentrant

Reproduced and proven in `company_lock.py`/`test_company_lock.py`:

- disabled by config → runs directly, no lock attempted;
- the cache store doesn't implement an atomic `LockProvider` (e.g. the
  file/array driver) → runs directly;
- acquiring the lock raises, or isn't free within the configured wait
  → caught, runs anyway (never blocks the request indefinitely).

It's also **reentrant within one logical unit of work**: a call nested
inside another call already holding the same `(name, company_id)` key
does not wait for itself. The real PHP tracks this via a lock set bound
to the current service-container instance — effectively one HTTP
request. This port uses `threading.local()` as the closest Python
equivalent (one thread stands in for one request), and
`test_held_set_is_per_thread_not_shared_across_threads` confirms the
reentrancy exemption genuinely doesn't leak to a *different* thread
holding the identical key.

Company-scoping is proven with a barrier, not raw timing:
`test_locked_allocations_from_different_companies_do_not_block_each_other`
holds company A's lock open indefinitely on one thread and confirms
company B's call returns immediately regardless.

## 3. The real, deliberate trade-off: duplicate over hang or refuse

All four retry sites carry the same comment, almost word for word: "A
numbering that gives no number or one it gave before keeps the number
as it was." Confirmed directly against Akaunting's own real test,
`tests/Feature/Common/NextNumberTest.php::
testItShouldKeepTheNumberWhenTheNumberingGivesNoNewOne`, which stubs
the entire number generator with a fixed value that never advances
*regardless* of how many times `increaseNextNumber()` is called —
modeling a buggy third-party module rebinding the `DocumentNumber`/
`TransactionNumber` interface — and asserts the resulting document
ends up with the **same number as an already-existing one**.

`walk_forward()` reproduces this exactly: a stuck generator makes the
resolver give up and keep the original, already-taken submitted
number — a duplicate, deliberately preferred over looping forever or
refusing to create the record at all. `StuckGenerator` in
`number_resolver.py` reproduces the stub; `TestTheRealDeliberateTradeOff`
proves both the empty-string and repeated-value cases, including the
exact `increase_next()` call counts the real test itself asserts (1
for a repeat, 0 for empty — traced by hand against
`IncreaseNextDocumentNumber`/`IncreaseNextTransactionNumber`, the
"after creation" listeners that *always* bump the setting once more,
independent of whatever the retry loop already did).

## 4. The real asymmetry between the two number types

Document and transaction numbering split responsibility for
existence-checking differently:

- **`DocumentNumber`** (`DocumentStyleGenerator` here) is a pure
  settings read with **no** existence-checking and **no** internal
  loop of any kind. Every retry/guard lives in the *caller*
  (`walk_forward`).
- **`TransactionNumber`**'s default implementation
  (`TransactionStyleGenerator` here) bakes its **own** existence-
  checking loop in (`do { next++; ... } while (exists(candidate))`),
  with no cycle guard of its own, and the outer caller
  (`CreateTransaction::checkNumber()`) carries the *identical*
  `$tried`-guard as the document path — but that guard can only ever
  examine a value the inner call has *already* returned.

This is not "Transaction hangs in ordinary use" — a correctly-behaved
`exists()` against a real, finite database terminates either shape
fine (`test_transaction_shape_terminates_fine_with_a_correctly_behaved_exists`).
The real, honestly-stated finding is narrower and about **observability
of cost when `exists()` itself is buggy**:
`test_document_style_cost_of_a_buggy_exists_is_visible_to_the_caller`
and `test_transaction_style_cost_of_the_identical_bug_is_hidden_from_the_caller`
feed both shapes the exact same bounded, realistic bug (the first 2,000
candidates incorrectly reported taken, the 2,001st correctly free) and
show: Document-style's `walk_forward.attempts` directly reports the
true cost (2,001); Transaction-style's `get_next()` absorbs the
identical 2,001 real checks *internally* and returns to the caller in
a single, opaque call — `walk_forward.attempts == 1` regardless.

A separate, more severe worst case is also demonstrated and clearly
labeled as such:
`test_transaction_shape_spins_unboundedly_on_the_same_always_conflicting_exists`
feeds `TransactionStyleGenerator` an `exists()` that never admits a
candidate is free at all. It spins through hundreds of internal checks
with no escape of its own, caught only by `max_internal_attempts` — a
safety valve **this port adds and the real PHP has no equivalent of**,
stated plainly in the module's own docstring. `walk_forward()` also
gained an optional `max_attempts` parameter purely so this suite could
safely exercise that case without risking the test runner hanging or
exhausting memory; it defaults to `None` (unbounded, matching the real
code exactly) everywhere else.

## Verification

```
python3 -m unittest discover -s tests
```

23/23 pass: 13 in `test_company_lock.py` (the real race demonstrated
and prevented, fail-open in three distinct ways, reentrancy proven
both within and across threads, lock release confirmed even when the
protected callback raises), 10 in `test_number_resolver.py` (the real
NextNumberTest scenarios reproduced exactly, the deliberate duplicate-
over-hang trade-off, and the observability asymmetry above). Re-run 5
times to confirm the threaded race tests aren't flaky — stable every
time.

A real off-by-one was caught and fixed while building this: the first
draft of `TransactionStyleGenerator.get_next()` used a plain `while`
loop that re-tested the *same* starting candidate before advancing
(not matching the real PHP's `do { next++; ...} while (...)`, which
always increments before its first re-check), producing one extra
`exists()` call per resolution versus the real shape — caught by the
test's own hand-computed expected counts disagreeing with the first
run, fixed by rewriting it to increment-then-check, matching the
source exactly.

## Deliberately not built

- The real `Illuminate\Cache` driver implementations (Redis/Memcached/
  database `LockProvider`s) — `InMemoryLockProvider` here is a real
  mutual-exclusion lock sufficient to exercise genuine races, not a
  claim to reproduce any specific cache backend.
- The lock's own 30-second TTL safety expiry (in case a process dies
  holding it) — nothing in this port's tests depends on it.
- Any of Akaunting's actual HTTP/Eloquent/queue layers — the two
  mechanisms above were extracted and reimplemented standalone, the
  same "read the real source, rebuild independently" discipline this
  project applies throughout, not a port of the surrounding framework.

## A second, related finding (not built — extended an existing tool)

Akaunting's README and `manifest.json` describe the product simply as
"free invoicing and accounting software... released under the BSL
license," with no mention anywhere in either of the license's own
real production-use cap (two users, one company, or one thousand
invoices) or how it's enforced. Reading `app/Traits/Plans.php` and
`app/Traits/SiteApi.php` directly shows that cap is enforced not by
counting local rows but by a **mandatory**, hourly-cached call to
`https://api.akaunting.com/plans/limits` — sent with a real API key
plus the install's own row counts (companies/users/invoices/
customers), server IP, and loaded PHP extensions — made
unconditionally (no `is_cloud()` gate) before creating any invoice,
user, or company, and **failing closed** (blocking the action) if that
call can't complete. No config flag to disable this was found anywhere
in the repo. Checked `/builds/self-pitch-fact-check/` first — its
existing `check_architecture_claim()` (built from an unrelated
SARA/S.C.A.L.A. pitch round) generalizes to this finding with **zero
code changes**: `TestArchitectureClaimAkaunting` in that build's own
test suite reproduces it as a fourth real-world case, proving the
function generalizes across AI-system pitches and a PHP accounting
app's licensing claim alike.
