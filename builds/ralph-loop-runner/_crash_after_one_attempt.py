"""Helper script for test_ralph_loop.py's TestCrossProcessResume. Adds one
task, records a single failed attempt, then calls os._exit(1) immediately
after the commit -- a real `kill -9`-style crash, not a mocked one. Never
imported directly; run as a subprocess against a db path given as argv[1].
"""
import os
import sys

from ralph_loop import RalphTaskStore

if __name__ == "__main__":
    db_path = sys.argv[1]
    store = RalphTaskStore(db_path)
    store.add_task("durable_task")
    store.record_attempt("durable_task", passed=False)
    os._exit(1)
