"""
Independent Python reimplementation of the number-conflict-resolution
algorithm Akaunting runs for both documents and transactions, read
directly from the real source (akaunting/akaunting, BUSL-1.1):

  - App\\Jobs\\Document\\CreateDocument::checkNumber()
  - App\\Models\\Document\\Document::getNextAvailableDocumentNumber()
    (used when a recurring/duplicated document is cloned)
  - App\\Jobs\\Banking\\CreateTransaction::checkNumber()
  - App\\Utilities\\TransactionNumber::getNextNumber()

All four carry the identical real comment, almost word for word:
"A numbering that gives no number or one it gave before keeps the
number as it was" -- the resolver is meant to defend against a
misbehaving NUMBER GENERATOR (not a bad database query), since both
`DocumentNumber` and `TransactionNumber` are resolved from Laravel's
container through an interface a third-party module can rebind with
its own implementation.

THE REAL, DELIBERATE TRADE-OFF (confirmed against Akaunting's own
`tests/Feature/Common/NextNumberTest.php::testItShouldKeepTheNumberWhen
TheNumberingGivesNoNewOne`, not guessed): when the generator is stuck
-- returns the same number twice, or returns '' -- the resolver does
NOT retry forever, and does NOT refuse to create the record. It gives
up and returns the ORIGINAL submitted number UNCHANGED, even though
that number is already known to be taken. Akaunting's own test
literally asserts the resulting document ends up with the SAME number
as an already-existing one in this exact scenario
(`assertSame($taken_document->document_number, $document->document_number)`).
Creating a duplicate-numbered record is treated as the lesser failure
compared to hanging forever or blocking the user's work entirely --
`walk_forward()` below reproduces that choice exactly, not a
"safer-sounding" alternative the real code doesn't actually make.

THE REAL ASYMMETRY THIS MODULE DEMONSTRATES. The two number types
split responsibility for existence-checking differently, and that
difference changes where a misbehaving third-party generator becomes
UNGUARDABLE:

  - `DocumentNumber.get_next()` is a pure settings read with NO
    existence-checking and NO internal loop of any kind. Every line of
    defense against a stuck generator lives in the OUTER caller
    (`walk_forward` below) -- which only ever needs the generator to
    not repeat/empty forever, a property a pure read trivially has.
    This generator CANNOT hang, by construction, no matter how broken
    a replacement `exists()` check might be, because it never calls
    `exists()` at all.

  - `TransactionNumber.get_next()` (the DEFAULT implementation) bakes
    its OWN existence-checking loop in: `do { next++; ... }
    while (exists(candidate))`, with NO cycle guard of its own. A
    correctly-behaved `exists()` still terminates it fine (the real
    integer keeps advancing). But because a third-party module can
    also rebind `TransactionNumber`'s interface, a replacement with
    this same "loop inside the generator" shape, paired with a buggy
    `exists()` that never returns False, has NO guard anywhere -- the
    outer `CreateTransaction::checkNumber()` carries the identical
    `$tried`/empty-string guard as the document path, but it can never
    fire, because control never returns from the inner call for it to
    examine. `TransactionStyleGenerator` below reproduces this shape
    and `test_number_resolver.py` proves the asymmetry directly: the
    same pathological, always-conflicting `exists()` is handled safely
    by the Document shape and spins unboundedly (caught only by this
    port's own test-only safety cap, which the real code has no
    equivalent of) by the Transaction shape.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class WalkForwardResult:
    resolved_number: str
    attempts: int
    gave_up: bool
    """True iff the generator was stuck (repeated or empty) and the
    original, already-taken number was kept rather than resolved --
    the real, deliberate "accept the duplicate" trade-off."""


def walk_forward(
    get_next: Callable[[], str],
    increase_next: Callable[[], None],
    exists: Callable[[str], bool],
    submitted_number: str,
    max_attempts: Optional[int] = None,
) -> WalkForwardResult:
    """Reproduces `CreateDocument::checkNumber()` /
    `Document::getNextAvailableDocumentNumber()` exactly: a pure-read
    generator, all existence-checking and cycle-guarding owned here.

    `get_next`/`increase_next`/`exists` are injected, matching the
    real code's own dependency-injected `DocumentNumber`/
    `TransactionNumber` interfaces -- the caller supplies the
    generator; this function only applies the retry/guard logic to it.

    `max_attempts` is this port's own addition, with no equivalent in
    the real PHP (left `None`, its default, nothing changes): the real
    loop's only exit besides success is the repeat/empty-value guard,
    which is correct and sufficient as long as `exists()` itself is a
    sane, finite check -- true for any real database. It exists purely
    so this build's own tests can safely exercise a genuinely
    pathological `exists()` (one that keeps lying for an unbounded
    run of distinct candidates) without hanging or exhausting memory,
    not because the real code needs bounding under ordinary use.
    """
    if not submitted_number or not exists(submitted_number):
        # No conflict -- nothing to resolve. Matches the real
        # `if (empty($number) || ... || ! $this->numberExists(...)) { return; }`.
        return WalkForwardResult(resolved_number=submitted_number, attempts=0, gave_up=False)

    tried: set[str] = set()
    attempts = 0

    while True:
        candidate = get_next()
        attempts += 1

        if candidate == "" or candidate in tried:
            # "A numbering that gives no number or one it gave before
            # keeps the number as it was" -- give up, keep the
            # original, already-taken number.
            return WalkForwardResult(resolved_number=submitted_number, attempts=attempts, gave_up=True)

        if not exists(candidate):
            return WalkForwardResult(resolved_number=candidate, attempts=attempts, gave_up=False)

        tried.add(candidate)

        if max_attempts is not None and attempts >= max_attempts:
            raise RuntimeError(
                f"walk_forward exceeded {max_attempts} attempts without the "
                "generator repeating, emptying, or finding a free number -- "
                "this port's own test-only safety valve; the real PHP has no "
                "equivalent and would simply keep looping."
            )

        increase_next()


class DocumentStyleGenerator:
    """Reproduces `App\\Utilities\\DocumentNumber`: a pure settings
    accessor with NO existence-checking and NO internal loop. Cannot
    hang -- it does one thing (read-and-format) and returns."""

    def __init__(self, prefix: str, next_value: int, digits: int) -> None:
        self.prefix = prefix
        self.next_value = next_value
        self.digits = digits

    def get_next(self) -> str:
        return self.prefix + str(self.next_value).zfill(self.digits)

    def increase_next(self) -> None:
        self.next_value += 1


class StuckGenerator:
    """A misbehaving custom number generator -- the exact shape
    Akaunting's own `NextNumberTest::bindDocumentNumbering()`/
    `bindTransactionNumbering()` stub out: `get_next()` always returns
    the same fixed value (or '') NO MATTER how many times
    `increase_next()` is called. Models a buggy third-party module's
    rebind of the `DocumentNumber`/`TransactionNumber` interface, not
    a bug in this port."""

    def __init__(self, fixed_value: str) -> None:
        self.fixed_value = fixed_value
        self.increase_calls = 0

    def get_next(self) -> str:
        return self.fixed_value

    def increase_next(self) -> None:
        self.increase_calls += 1


class TransactionStyleGenerator:
    """Reproduces `App\\Utilities\\TransactionNumber::getNextNumber()`:
    the generator does its OWN existence-checking internally via an
    unguarded `do { next++; ... } while (exists(candidate))` loop, and
    saves its own advanced state directly -- it never delegates to a
    separate `increase_next()` the way `DocumentStyleGenerator` does
    (the real PHP calls `setting(...)->save()` inline, bypassing its
    own public `increaseNextNumber()` method entirely; this port keeps
    that same bypass to stay faithful).

    `max_internal_attempts` is a safety cap this port adds that the
    real PHP has no equivalent of -- without it, feeding this class a
    pathological `exists()` that never returns False would hang this
    test suite the same way it would hang a real, misconfigured
    install. Exceeding the cap raises `RuntimeError`, standing in for
    "the request never returns" rather than silently returning a wrong
    answer.
    """

    def __init__(
        self,
        prefix: str,
        next_value: int,
        digits: int,
        exists: Callable[[str], bool],
        max_internal_attempts: int = 10_000,
    ) -> None:
        self.prefix = prefix
        self.next_value = next_value
        self.digits = digits
        self._exists = exists
        self.max_internal_attempts = max_internal_attempts
        self.internal_exists_calls = 0

    def _format(self, value: int) -> str:
        return self.prefix + str(value).zfill(self.digits)

    def get_next(self) -> str:
        candidate = self._format(self.next_value)

        if not self._bounded_exists(candidate):
            return candidate

        # Matches the real `do { $next++; ...; } while (exists(...))`
        # exactly: increment-then-check, never re-testing the same
        # starting candidate twice.
        while True:
            self.next_value += 1
            candidate = self._format(self.next_value)
            if not self._bounded_exists(candidate):
                break

        # The real code saves the new `number_next` directly here,
        # bypassing its own `increaseNextNumber()` method.
        return candidate

    def _bounded_exists(self, candidate: str) -> bool:
        self.internal_exists_calls += 1
        if self.internal_exists_calls > self.max_internal_attempts:
            raise RuntimeError(
                f"TransactionStyleGenerator exceeded {self.max_internal_attempts} "
                "internal exists() checks without finding a free number -- "
                "this is the real, unguarded shape of "
                "TransactionNumber::getNextNumber()'s own do-while loop; a "
                "real, broken exists() implementation with this shape would "
                "hang the request instead of raising."
            )
        return self._exists(candidate)

    def increase_next(self) -> None:
        # Present only so TransactionStyleGenerator satisfies the same
        # (get_next, increase_next) shape walk_forward() expects --
        # the real outer CreateTransaction::checkNumber() calls this
        # too, even though, as the module docstring explains, it can
        # only ever run after get_next() has already resolved (or
        # hung on) any conflict internally.
        self.next_value += 1
