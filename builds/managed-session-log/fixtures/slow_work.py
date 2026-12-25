"""Standalone fixture: simulates a real codemode-style job's underlying
work. Run as a detached subprocess so it genuinely survives a crash of
whatever started it -- sleeps, then writes its outcome to a done-marker
file. Usage: slow_work.py <seconds> <done_marker_path> <output_text>
"""
import json
import sys
import time

if __name__ == "__main__":
    seconds = float(sys.argv[1])
    marker_path = sys.argv[2]
    output_text = sys.argv[3]
    time.sleep(seconds)
    with open(marker_path, "w") as f:
        json.dump({"status": "completed", "output": output_text}, f)
