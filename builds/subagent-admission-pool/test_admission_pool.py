import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from admission_pool import (
    ActivationLimitReachedError,
    ActivationPool,
    DuplicateAgentNameError,
    InvalidAgentNameError,
    ROOT_AGENT_NAME,
    RootPools,
    SiblingNameReservations,
    is_agent_name,
)


class TestIsAgentName(unittest.TestCase):
    """The real pattern: ^[a-z][a-z0-9-]{0,31}$, and never 'lead'."""

    def test_valid_names(self):
        for name in ("a", "reviewer", "agent-1", "x" * 32, "a-b-c-9"):
            self.assertTrue(is_agent_name(name), name)

    def test_rejects_root_name(self):
        self.assertFalse(is_agent_name(ROOT_AGENT_NAME))

    def test_rejects_uppercase(self):
        self.assertFalse(is_agent_name("Reviewer"))

    def test_rejects_leading_digit_or_hyphen(self):
        self.assertFalse(is_agent_name("1agent"))
        self.assertFalse(is_agent_name("-agent"))

    def test_rejects_too_long(self):
        self.assertFalse(is_agent_name("x" * 33))

    def test_rejects_a_36_char_uuid(self):
        # The real source's own stated reason for the 32-char cap: a
        # UUID (36 chars) must never collide with a generated/requested
        # name.
        uuid_like = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        self.assertEqual(len(uuid_like), 36)
        self.assertFalse(is_agent_name(uuid_like))

    def test_rejects_empty_string(self):
        self.assertFalse(is_agent_name(""))


class TestNameReservationFirstFree(unittest.TestCase):
    def test_omitting_a_name_picks_agent_1(self):
        reservations = SiblingNameReservations()
        parent = object()
        r = reservations.reserve(parent, committed=set())
        self.assertEqual(r.name, "agent-1")

    def test_omitting_a_name_skips_committed_ordinals(self):
        reservations = SiblingNameReservations()
        parent = object()
        r = reservations.reserve(parent, committed={"agent-1", "agent-2"})
        self.assertEqual(r.name, "agent-3")

    def test_omitting_a_name_skips_pending_ordinals_too(self):
        reservations = SiblingNameReservations()
        parent = object()
        first = reservations.reserve(parent, committed=set())  # agent-1
        second = reservations.reserve(parent, committed=set())  # agent-2
        self.assertEqual(first.name, "agent-1")
        self.assertEqual(second.name, "agent-2")


class TestNameReservationRequested(unittest.TestCase):
    def test_a_valid_unused_name_is_granted(self):
        reservations = SiblingNameReservations()
        parent = object()
        r = reservations.reserve(parent, committed=set(), requested="reviewer")
        self.assertEqual(r.name, "reviewer")

    def test_invalid_requested_name_raises_before_touching_state(self):
        reservations = SiblingNameReservations()
        parent = object()
        with self.assertRaises(InvalidAgentNameError) as ctx:
            reservations.reserve(parent, committed=set(), requested="Reviewer")
        self.assertEqual(ctx.exception.code, "INVALID_AGENT_NAME")
        # No pending reservation was created by the failed attempt --
        # the next request for the natural first-free name still gets
        # agent-1, not agent-2.
        r = reservations.reserve(parent, committed=set())
        self.assertEqual(r.name, "agent-1")

    def test_requesting_the_root_name_is_invalid(self):
        reservations = SiblingNameReservations()
        parent = object()
        with self.assertRaises(InvalidAgentNameError):
            reservations.reserve(parent, committed=set(), requested=ROOT_AGENT_NAME)

    def test_duplicate_against_committed_catalog_raises(self):
        reservations = SiblingNameReservations()
        parent = object()
        with self.assertRaises(DuplicateAgentNameError) as ctx:
            reservations.reserve(parent, committed={"reviewer"}, requested="reviewer")
        self.assertEqual(ctx.exception.code, "DUPLICATE_AGENT_NAME")

    def test_duplicate_against_a_pending_sibling_raises(self):
        reservations = SiblingNameReservations()
        parent = object()
        reservations.reserve(parent, committed=set(), requested="reviewer")
        with self.assertRaises(DuplicateAgentNameError):
            reservations.reserve(parent, committed=set(), requested="reviewer")

    def test_same_name_is_fine_under_a_different_parent(self):
        reservations = SiblingNameReservations()
        parent_a, parent_b = object(), object()
        a = reservations.reserve(parent_a, committed=set(), requested="reviewer")
        b = reservations.reserve(parent_b, committed=set(), requested="reviewer")
        self.assertEqual(a.name, "reviewer")
        self.assertEqual(b.name, "reviewer")


class TestNameReservationRelease(unittest.TestCase):
    def test_release_frees_the_name_for_reuse(self):
        reservations = SiblingNameReservations()
        parent = object()
        r = reservations.reserve(parent, committed=set(), requested="reviewer")
        r.release()
        r2 = reservations.reserve(parent, committed=set(), requested="reviewer")
        self.assertEqual(r2.name, "reviewer")

    def test_release_is_idempotent(self):
        reservations = SiblingNameReservations()
        parent = object()
        r = reservations.reserve(parent, committed=set(), requested="reviewer")
        r.release()
        r.release()  # must not raise
        r2 = reservations.reserve(parent, committed=set(), requested="reviewer")
        self.assertEqual(r2.name, "reviewer")

    def test_a_stale_release_does_not_drop_a_later_reservation(self):
        """The real source's own documented subtlety: a later
        reservation for the same creator replaces the pending set once
        it has emptied out and been deleted. A stale release firing
        after that replacement must not delete the newer set."""
        reservations = SiblingNameReservations()
        parent = object()

        first = reservations.reserve(parent, committed=set(), requested="a")
        first.release()  # pending set empties -> deleted from the map

        second = reservations.reserve(parent, committed=set(), requested="b")
        # Fire the ALREADY-RELEASED first reservation's release again,
        # simulating a late/duplicate release arriving after a fresh
        # pending set was created for the same parent.
        first.release()

        # "b" must still be reserved -- the stale release of "a" must
        # not have deleted the live pending set that "b" lives in.
        with self.assertRaises(DuplicateAgentNameError):
            reservations.reserve(parent, committed=set(), requested="b")
        second.release()


class TestActivationPool(unittest.TestCase):
    def test_reserve_up_to_capacity_succeeds(self):
        pool = ActivationPool()
        releases = [pool.reserve(3) for _ in range(3)]
        self.assertEqual(pool.size, 3)
        for release in releases:
            release()
        self.assertEqual(pool.size, 0)

    def test_reserve_past_capacity_raises_immediately_no_queue(self):
        pool = ActivationPool()
        pool.reserve(2)
        pool.reserve(2)
        with self.assertRaises(ActivationLimitReachedError) as ctx:
            pool.reserve(2)
        self.assertEqual(ctx.exception.code, "ACTIVATION_LIMIT_REACHED")
        # Admission does not queue: the rejected attempt left no trace
        # waiting to be retried, and the pool's size is unchanged.
        self.assertEqual(pool.size, 2)

    def test_release_then_reserve_again_succeeds(self):
        pool = ActivationPool()
        release_a = pool.reserve(1)
        with self.assertRaises(ActivationLimitReachedError):
            pool.reserve(1)
        release_a()
        pool.reserve(1)  # now succeeds
        self.assertEqual(pool.size, 1)

    def test_release_is_idempotent(self):
        pool = ActivationPool()
        release = pool.reserve(5)
        release()
        release()  # must not raise, must not go negative
        self.assertEqual(pool.size, 0)

    def test_zero_capacity_rejects_every_reservation(self):
        pool = ActivationPool()
        with self.assertRaises(ActivationLimitReachedError):
            pool.reserve(0)
        self.assertEqual(pool.size, 0)


class TestRootPools(unittest.TestCase):
    def test_different_roots_get_independent_pools(self):
        pools = RootPools()
        root_a, root_b = object(), object()
        pools.pool_for(root_a).reserve(1)
        # root_b's pool is untouched by root_a filling up.
        pools.pool_for(root_b).reserve(1)
        self.assertEqual(pools.pool_for(root_a).size, 1)
        self.assertEqual(pools.pool_for(root_b).size, 1)

    def test_the_root_itself_never_consumes_a_slot(self):
        """Only descendants ever call reserve() -- the pool starts
        empty regardless of how many ancestors exist above it, and a
        capacity of N admits exactly N descendants, not N-1."""
        pools = RootPools()
        root = object()
        pool = pools.pool_for(root)
        self.assertEqual(pool.size, 0)  # the root itself never reserved anything
        releases = [pool.reserve(8) for _ in range(8)]  # the real default is 8
        self.assertEqual(len(releases), 8)
        with self.assertRaises(ActivationLimitReachedError):
            pool.reserve(8)

    def test_capacity_of_reports_running_and_limit(self):
        pools = RootPools()
        root = object()
        pools.pool_for(root).reserve(5)
        pools.pool_for(root).reserve(5)
        capacity = pools.capacity_of(root, limit=5)
        self.assertEqual(capacity.running, 2)
        self.assertEqual(capacity.limit, 5)

    def test_capacity_of_on_an_untouched_root_reports_zero_running(self):
        pools = RootPools()
        root = object()
        capacity = pools.capacity_of(root, limit=8)
        self.assertEqual(capacity.running, 0)
        self.assertEqual(capacity.limit, 8)

    def test_running_can_exceed_limit_after_a_decrease(self):
        """The real source's own documented behavior: lowering the
        limit never evicts a resident child -- capacity_of must report
        the true, over-limit running count rather than clamping it."""
        pools = RootPools()
        root = object()
        pool = pools.pool_for(root)
        pool.reserve(5)
        pool.reserve(5)
        pool.reserve(5)
        # Limit is now lowered to 2 by configuration, but nobody was
        # evicted -- 3 residents remain.
        capacity = pools.capacity_of(root, limit=2)
        self.assertEqual(capacity.running, 3)
        self.assertEqual(capacity.limit, 2)
        # And a NEW reservation against the lowered limit is correctly
        # refused until usage drops back under it.
        with self.assertRaises(ActivationLimitReachedError):
            pool.reserve(2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
