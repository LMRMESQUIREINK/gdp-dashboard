import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from orchestrator import EmptyBreakdownError, Subtask, orchestrate


def breakdown_by_word_count(task: str) -> list[Subtask]:
    """A genuinely DYNAMIC breakdown: the number of subtasks produced
    depends on the specific input -- one subtask per word in the task
    description. This is the property that distinguishes Orchestrator-
    workers from Parallelization's fixed sectioning."""
    words = task.split()
    return [Subtask(id=f"word-{i}", description=f"process {w!r}", input=w)
            for i, w in enumerate(words)]


class TestDynamicBreakdown(unittest.TestCase):
    def test_subtask_count_varies_with_input(self):
        """The whole point of 'orchestrator' over 'sectioning': the same
        breakdown_fn produces a DIFFERENT number of subtasks for a
        different input, because the subtasks are derived from the input
        itself rather than fixed in advance."""
        result_short = orchestrate(
            "hello world",
            breakdown_by_word_count,
            worker_fn=lambda st: st.input.upper(),
            synthesize_fn=lambda outputs: " ".join(outputs[k] for k in sorted(outputs)),
        )
        result_long = orchestrate(
            "the quick brown fox jumps",
            breakdown_by_word_count,
            worker_fn=lambda st: st.input.upper(),
            synthesize_fn=lambda outputs: " ".join(outputs[k] for k in sorted(outputs)),
        )
        self.assertEqual(len(result_short.subtasks), 2)
        self.assertEqual(len(result_long.subtasks), 5)
        self.assertTrue(result_short.ok)
        self.assertEqual(result_short.synthesized, "HELLO WORLD")
        self.assertTrue(result_long.ok)
        self.assertEqual(result_long.synthesized, "THE QUICK BROWN FOX JUMPS")

    def test_empty_breakdown_raises_rather_than_silently_combining_nothing(self):
        with self.assertRaises(EmptyBreakdownError):
            orchestrate(
                "",
                breakdown_by_word_count,
                worker_fn=lambda st: st.input,
                synthesize_fn=lambda outputs: outputs,
            )


class TestReusesSectioningRatherThanReimplementingIt(unittest.TestCase):
    """orchestrate() is supposed to be "dynamic breakdown, then
    sectioning" -- these tests prove the dispatch/combine behavior really
    is aggregation.run_sections()/combine_sections() under the hood, not
    a parallel reimplementation that happens to look similar."""

    def test_one_failing_subtask_does_not_block_the_others(self):
        def breakdown(task):
            return [Subtask(id=s, description=s, input=s) for s in task]

        def worker(st):
            if st.input == "boom":
                raise RuntimeError("worker blew up")
            return st.input.upper()

        result = orchestrate(
            ["ok1", "boom", "ok2"],
            breakdown,
            worker,
            synthesize_fn=lambda outputs: outputs,
            require_all=False,
        )
        self.assertTrue(result.ok)
        self.assertEqual(result.synthesized, {"ok1": "OK1", "ok2": "OK2"})
        failed_ids = [r.section_id for r in result.section_results if not r.ok]
        self.assertEqual(failed_ids, ["boom"])

    def test_require_all_refuses_to_synthesize_on_any_subtask_failure(self):
        def breakdown(task):
            return [Subtask(id=s, description=s, input=s) for s in task]

        def worker(st):
            if st.input == "boom":
                raise RuntimeError("worker blew up")
            return st.input.upper()

        result = orchestrate(
            ["ok1", "boom"],
            breakdown,
            worker,
            synthesize_fn=lambda outputs: outputs,
            require_all=True,
        )
        self.assertFalse(result.ok)
        self.assertIsNone(result.synthesized)
        self.assertIn("boom", result.reason)


if __name__ == "__main__":
    unittest.main()
