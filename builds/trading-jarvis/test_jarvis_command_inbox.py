# ═══════════════════════════════════════════════════════════════
#  ♛  RUTHLESS TRADING GOLD  ♛
#  ───────────────────────────────────────────────────────────
#  Tests for jarvis_command_inbox.py and its wiring into
#  ask_jarvis()'s own tool-dispatch loop — the 2-3 weeks follow-up
#  from /notes/zcode-command-inbox-analysis.md. Proves the real,
#  previously-found field-collision risk (remember_preference's own
#  "status" key vs. CommandInbox's duplicate-ack "status" marker) is
#  genuinely avoided, and that a retried write-side-effect tool call
#  reuses the FIRST call's real memory_id rather than minting a
#  second one.
#
#  Run with: python3 test_jarvis_command_inbox.py
#  Needs: anthropic, requests, pandas, numpy installed (pinned in
#  requirements.txt) — jarvis_orchestrator.py imports data_pipeline.py,
#  signal_generator.py etc. at module load.
# ═══════════════════════════════════════════════════════════════
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import jarvis_memory  # noqa: E402
jarvis_memory.MEMORY_DB_PATH = Path(tempfile.mkdtemp(prefix="jarvis-cmdinbox-test-")) / "test.sqlite3"

os.environ.setdefault("ANTHROPIC_API_KEY", "test-key-not-a-real-credential")
import jarvis_orchestrator  # noqa: E402
from jarvis_command_inbox import admitted_run_tool, new_conversation_inbox  # noqa: E402

passed = 0
failed = 0


def check(cond, name, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print("ok   - " + name)
    else:
        failed += 1
        print("FAIL - " + name + (f" ({detail})" if detail else ""))


# --- a retried write-side-effect call reuses the first call's result ----
inbox1 = new_conversation_inbox()
payload = {"content": "always size conservatively for NQ", "importance": 8.0}
first = admitted_run_tool(inbox1, jarvis_orchestrator._run_tool, "remember_preference", payload)
check("memory_id" in first and first["status"] == "RAW",
      "the first remember_preference call, run through admission, stores for real and returns a live memory_id",
      first)

retry = admitted_run_tool(inbox1, jarvis_orchestrator._run_tool, "remember_preference", payload)
check(retry["memory_id"] == first["memory_id"],
      "a retried call with IDENTICAL input, same conversation inbox, returns the SAME memory_id -- no second record",
      retry)
check(retry["content"] == first["content"], "the cached retry result's content matches the original exactly")

# --- the real bug this build's own docstring found and avoided: a ------
# --- field collision between the tool's own "status" and             --
# --- CommandInbox's duplicate-ack marker, both named "status"         --
check(retry["status"] == "RAW",
      "the cached retry's real 'status' field (the memory record's own RAW status) is untouched -- "
      "NOT silently overwritten to 'duplicate' by CommandInbox's own ack-marking convention",
      retry)

live_records = jarvis_memory._get_store().live_for_subject(jarvis_memory.SUBJECT_ID)
check(len(live_records) == 1,
      "exactly ONE real memory record exists after the retry -- the retried call never ran remember_preference a second time",
      [r.memory_id for r in live_records])

# --- a DIFFERENT conversation (a fresh inbox) is NOT deduped against ---
# --- the first -- this is deliberate per-conversation scoping, not    --
# --- a global cache that would wrongly block a second, legitimate     --
# --- caller from ever recording the identical statement again        --
inbox2 = new_conversation_inbox()
second_conversation = admitted_run_tool(inbox2, jarvis_orchestrator._run_tool, "remember_preference", payload)
check(second_conversation["memory_id"] != first["memory_id"],
      "the SAME content, from a DIFFERENT conversation-scoped inbox, creates a genuinely new memory_id -- "
      "admission is scoped per-conversation, not a global cross-conversation cache",
      second_conversation)

live_records_after = jarvis_memory._get_store().live_for_subject(jarvis_memory.SUBJECT_ID)
check(len(live_records_after) == 2,
      "two real memory records now exist -- one per conversation, not deduped across them")

# --- a read-only tool retried returns the identical result, harmlessly -
inbox3 = new_conversation_inbox()
impact_payload = {"module": "positions_store.py", "max_hops": 1}
r1 = admitted_run_tool(inbox3, jarvis_orchestrator._run_tool, "check_module_impact", impact_payload)
r2 = admitted_run_tool(inbox3, jarvis_orchestrator._run_tool, "check_module_impact", impact_payload)
check(r1 == r2, "a retried read-only tool call returns an identical result through the cached path, no crash")

# --- a real tool-dispatch-loop round trip, mocked Anthropic client, ----
# --- same established convention as every other dispatch-loop test   --
# --- in this project: the model calls remember_preference TWICE,     --
# --- with IDENTICAL input, across two separate tool_use turns in ONE --
# --- ask_jarvis() conversation -- only one real memory record must   --
# --- ever get created.                                               --
from unittest.mock import MagicMock  # noqa: E402

fresh_db = Path(tempfile.mkdtemp(prefix="jarvis-cmdinbox-loop-test-")) / "loop.sqlite3"
jarvis_memory.MEMORY_DB_PATH = fresh_db
jarvis_memory._store = None

repeated_input = {"content": "never trade the first 15 minutes after the open", "importance": 9.0}

tool_use_block_1 = MagicMock()
tool_use_block_1.type = "tool_use"
tool_use_block_1.name = "remember_preference"
tool_use_block_1.input = repeated_input
tool_use_block_1.id = "toolu_fake_1"

tool_use_block_2 = MagicMock()
tool_use_block_2.type = "tool_use"
tool_use_block_2.name = "remember_preference"
tool_use_block_2.input = repeated_input  # the EXACT same call again, as if the model re-asked
tool_use_block_2.id = "toolu_fake_2"

first_response = MagicMock()
first_response.stop_reason = "tool_use"
first_response.content = [tool_use_block_1]

second_response = MagicMock()
second_response.stop_reason = "tool_use"
second_response.content = [tool_use_block_2]

final_text_block = MagicMock()
final_text_block.type = "text"
final_text_block.text = "Got it -- recorded (and confirmed) as a standing preference."
third_response = MagicMock()
third_response.stop_reason = "end_turn"
third_response.content = [final_text_block]

jarvis_orchestrator.client = MagicMock()
jarvis_orchestrator.client.messages.create.side_effect = [first_response, second_response, third_response]

answer = jarvis_orchestrator.ask_jarvis("Remember this, and please confirm you've got it.")
check(answer == "Got it -- recorded (and confirmed) as a standing preference.",
      "ask_jarvis's full tool-dispatch loop, driven by a mocked Anthropic client, returns the final text turn")

calls = jarvis_orchestrator.client.messages.create.call_args_list
first_turn_result = calls[1].kwargs["messages"][-1]["content"][0]["content"]
second_turn_result = calls[2].kwargs["messages"][-1]["content"][0]["content"]
check(first_turn_result == second_turn_result,
      "the model's second, identical tool call -- in a LATER turn of the same conversation -- gets back "
      "the exact same tool_result text as the first, not a fresh second memory_id",
      (first_turn_result, second_turn_result))

live_after_loop = jarvis_memory._get_store().live_for_subject(jarvis_memory.SUBJECT_ID)
check(len(live_after_loop) == 1,
      "exactly ONE real memory record exists after the full mocked dispatch loop, despite the model "
      "asking to remember the identical statement twice across two turns",
      [r.memory_id for r in live_after_loop])

print(f"\n{passed} passed, {failed} failed.")
if failed:
    sys.exit(1)
