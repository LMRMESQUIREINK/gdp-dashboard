"""Standalone fixture: a real, separate process that starts a handoff job
backed by a genuinely detached subprocess, then dies before the underlying
work finishes -- either as a raw crash after the job has already timed out
into "backgrounded" (mode=raw), or as an explicit park while the job is
still within its original "running" blocking wait, before it would ever
time out (mode=parked). The test process launches this as a subprocess
and inspects the store afterward.

Usage: crash_harness.py <store_path> <job_id> <work_seconds> <done_marker>
                        <block_timeout> <mode: raw|parked>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from handoff import BlockingHandoff, JobStore, start_detached  # noqa: E402

if __name__ == "__main__":
    store_path = sys.argv[1]
    job_id = sys.argv[2]
    work_seconds = sys.argv[3]
    done_marker = sys.argv[4]
    block_timeout = float(sys.argv[5])
    mode = sys.argv[6]

    store = JobStore(store_path)
    handoff = BlockingHandoff(store=store)

    fixture_dir = os.path.dirname(os.path.abspath(__file__))
    recovery = start_detached(
        [sys.executable, os.path.join(fixture_dir, "slow_work.py"), work_seconds, done_marker, "real-outcome"],
        done_marker=__import__("pathlib").Path(done_marker),
    )
    handoff.start(job_id, recovery)

    if mode == "parked":
        # Die while still in the original blocking wait -- never reaches
        # "backgrounded" at all. Models an interrupt that arrives before
        # the call would have timed out on its own.
        handoff.park_for_restart(job_id)
    elif mode == "raw":
        kind, _ = handoff.block(job_id, timeout_seconds=block_timeout)
        assert kind == "backgrounded", f"expected backgrounded, got {kind}"
        # No park call at all -- a bare crash of an already-backgrounded job.
    else:
        raise ValueError(f"unknown mode {mode!r}")

    store.close()
    os._exit(1)  # a real crash: no cleanup, no graceful shutdown hooks
