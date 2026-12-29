#!/usr/bin/env python3
"""The judge. It decides what counts as a result. No AI in here, and the AI is not allowed to edit it.

    python3 brain/check.py                       check every change in log.csv as of today
    python3 brain/check.py --today 2026-11-30    check as of another day

For each change it asks one question: how often does an ordinary stretch of days get this good by itself?
It also says how far along each goal in goals.csv is.
Needs Python 3 and nothing else. Reads numbers/daily.csv, log.csv and goals.csv, writes brain/results.md.
If either file has a mistake in it, it stops and says which line. It never guesses and never keeps the old results.
"""
import csv, statistics, sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

VERSION = "1.3"
ROOT = Path(__file__).resolve().parent.parent
BEFORE = 28          # days we compare against
MIN_ORDINARY = 60    # ordinary stretches needed before we call anything (101 days of numbers before a 14 day change)
MIN_COUNT = 30       # calls, orders or signups needed across both stretches
LUCK = 0.05          # ordinary stretches this good must be rarer than 1 in 20
WOBBLE = 2.0         # and this many times the usual wobble away from normal
MIN_SIZE = 0.15      # and the change has to be worth caring about

class Mistake(Exception):
    """Something in the files is wrong, so nothing can be checked until it is fixed."""

def day(s):
    return date.fromisoformat(s.strip())

def read_numbers(path):
    """{metric: {day: value}}. A blank value or a missing day is unknown. It is never turned into zero."""
    out, wrong = defaultdict(dict), []
    with open(path, newline="") as f:
        for n, r in enumerate(csv.DictReader(f), 2):
            raw, metric = (r.get("value") or "").strip(), (r.get("metric") or "").strip()
            if not raw:
                continue
            try:
                d, v = day(r["date"]), float(raw.replace(",", ""))
            except (ValueError, KeyError, AttributeError):
                wrong.append(f"numbers/daily.csv line {n}: can't read the date or the value ({r.get('date')}, {raw}).")
                continue
            if out[metric].get(d, v) != v:
                wrong.append(f"numbers/daily.csv line {n}: {metric} on {d} is {v:g} here and {out[metric][d]:g} earlier. Keep the right one.")
            out[metric].setdefault(d, v)
    if wrong:
        raise Mistake("\n".join(wrong))
    return out

def read_log(path):
    with open(path, newline="") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("id") or "").strip()]
    wrong, seen = [], set()
    for r in rows:
        name = f"log.csv change {r['id'].strip()}"
        if r["id"].strip() in seen:
            wrong.append(f"{name}: this number is used twice.")
        seen.add(r["id"].strip())
        try:
            day(r["date"])
        except (ValueError, AttributeError):
            wrong.append(f"{name}: can't read the date ({r.get('date')}). Write it like 2026-11-30.")
        days = (r.get("days") or "14").strip()
        if not days.isdigit() or int(days) < 1:
            wrong.append(f"{name}: days to watch has to be 1 or more, not {days}.")
        if (r.get("expect") or "up").strip().lower() not in ("up", "down"):
            wrong.append(f"{name}: expect has to be up or down, not {r['expect']}.")
        if not (r.get("metric") or "").strip():
            wrong.append(f"{name}: it doesn't say which number it should move.")
    if wrong:
        raise Mistake("\n".join(wrong))
    return rows

def read_goals(path, numbers, today):
    """One plain line per goal. `count` is a number of days to add up, or "latest" for the newest number. A gap is said, never filled in."""
    if not path.exists():
        return []
    out, wrong = [], []
    with open(path, newline="") as f:
        for n, r in enumerate(csv.DictReader(f), 2):
            name = (r.get("goal") or "").strip()
            if not name:
                continue
            try:
                start, target, by = float(r["start"].replace(",", "")), float(r["target"].replace(",", "")), day(r["by"])
                count = (r.get("count") or "28").strip().lower()
                back = None if count == "latest" else int(count)
                if start == target or (back is not None and back < 1):
                    raise ValueError
            except (ValueError, KeyError, AttributeError):
                wrong.append(f"goals.csv line {n}: '{name}' needs a start number, a different target number, a date like 2027-02-28, and count as a number of days or the word latest.")
                continue
            series = {d: v for d, v in numbers.get((r.get("metric") or "").strip(), {}).items() if d < today or back is None and d <= today}
            now = None
            if series and back is None:
                last = max(series)
                now, when = series[last], f"on {last}"
            elif series:
                got, gap = stretch(series, today - timedelta(back), back)
                now, when = (sum(got), f"in the last {back} days") if not gap else (None, "")
            said = f"started at {start:g}, target {target:g} by {by}"
            if now is None:
                out.append(f"- **{name}**: not known today, because days are missing for '{r.get('metric')}'. It {said}.")
            else:
                way = round((now - start) / (target - start) * 100)
                past = " **The date has passed.**" if today > by and way < 100 else ""
                out.append(f"- **{name}**: {now:g} {when}. It {said}. That is {way}% of the way there.{past}")
    if wrong:
        raise Mistake("\n".join(wrong))
    return out

def stretch(series, start, n):
    days = [start + timedelta(i) for i in range(n)]
    return [series[d] for d in days if d in series], [d for d in days if d not in series]

def lift(series, start, n):
    """Average per day after `start`, divided by the average per day in the 28 days before it."""
    after, gap_a = stretch(series, start, n)
    before, gap_b = stretch(series, start - timedelta(BEFORE), BEFORE)
    if gap_a or gap_b or not sum(before):
        return None
    return (sum(after) / n) / (sum(before) / BEFORE)

def check(change, log, numbers, today):
    """Returns (verdict, plain sentence, facts)."""
    series = numbers.get(change["metric"].strip())
    if not series:
        return "UNKNOWN", f"There are no numbers called '{change['metric']}' in daily.csv.", {}
    start, n = day(change["date"]), int(change.get("days") or 14)
    end = start + timedelta(n)
    if today < end:
        return "TOO EARLY", f"Check again on {end}. {(end - today).days} days to go.", {}
    after, gap = stretch(series, start, n)
    before, gap_b = stretch(series, start - timedelta(BEFORE), BEFORE)
    if gap or gap_b:
        g = sorted(gap + gap_b)
        return "UNKNOWN", f"{len(g)} days have no number, starting {g[0]}. That is missing data, not zero. Fill it in and check again.", {}
    if sum(after) + sum(before) < MIN_COUNT:
        return "TOO SMALL", f"Only {sum(after) + sum(before):.0f} in total. Watch something that happens more often.", {}
    seen = lift(series, start, n)
    if seen is None:
        return "UNKNOWN", "There was nothing in the 28 days before to compare with.", {}
    # Ordinary stretches: every other start day whose days don't touch any logged change to this number.
    busy = set()
    for c in log:
        if c["metric"].strip() == change["metric"].strip():
            s = day(c["date"]); busy |= {s + timedelta(i) for i in range(int(c.get("days") or 14))}
    ordinary, d = [], min(series) + timedelta(BEFORE)
    while d + timedelta(n) <= min(today, max(series) + timedelta(1)):
        span = {d + timedelta(i) for i in range(-BEFORE, n)}
        if not span & busy:
            r = lift(series, d, n)
            if r is not None:
                ordinary.append(r)
        d += timedelta(1)
    up = (change.get("expect") or "up").strip().lower() != "down"
    pct = round((seen - 1) * 100)
    facts = {"after": sum(after), "expected": sum(before) / BEFORE * n, "pct": pct, "ordinary": len(ordinary)}
    said = f"{sum(after):.0f} in {n} days. The 28 days before point to about {facts['expected']:.0f}. That is {pct:+d}%."
    if len(ordinary) < MIN_ORDINARY:
        return "TOO EARLY", f"{said} There are only {len(ordinary)} ordinary stretches to compare with, and the judge wants {MIN_ORDINARY}. Load older numbers.", facts
    as_good = sum(r >= seen if up else r <= seen for r in ordinary)
    p = (as_good + 1) / (len(ordinary) + 1)
    facts["p"] = p
    said += f" {as_good} of {len(ordinary)} ordinary stretches did this well with nothing changed."
    big = seen - 1 >= MIN_SIZE if up else 1 - seen >= MIN_SIZE
    wobble = abs(seen - statistics.mean(ordinary)) >= WOBBLE * statistics.stdev(ordinary)
    verdict = "LOOKS REAL" if p < LUCK and big and wobble else "COULD BE LUCK"
    if verdict == "COULD BE LUCK" and p < LUCK:      # rare, but still not enough: say why
        said += " But the change is too small to count on." if not big else " But these numbers jump around too much to be sure. Look for days that are wrong."
    others = [c["id"] for c in log if c is not change and c["metric"].strip() == change["metric"].strip()
              and day(c["date"]) < end and day(c["date"]) + timedelta(int(c.get("days") or 14)) > start]
    if verdict == "LOOKS REAL" and others:
        return "SHARED", f"{said} But change {' and '.join(others)} ran on some of the same days, so nobody can say which one did it.", facts
    return verdict, said, facts

def run(root=ROOT, today=None):
    today, results = today or date.today(), root / "brain/results.md"
    top = [f"# Results, checked {today}", "", f"Written by check.py {VERSION}. Do not edit by hand.", ""]
    try:
        numbers, log = read_numbers(root / "numbers/daily.csv"), read_log(root / "log.csv")
        goals = read_goals(root / "goals.csv", numbers, today)
    except Mistake as e:
        lines = top + ["**NOT CHECKED.** Fix this first, then run it again:", ""] + [f"- {x}" for x in str(e).split("\n")] + [""]
        results.write_text("\n".join(lines))
        return None, lines
    rows = [(c, *check(c, log, numbers, today)) for c in log]
    lines = top + (["## Goals", ""] + goals + [""] if goals else [])
    for c, v, s, _ in rows:
        lines += [f"## {c['id']}. {c['what']}", f"**{v}**. {s}", f"The bet: {c.get('why') or 'no reason was written down'}", ""]
    for m, s in sorted(numbers.items()):
        gap = [d for d in (min(s) + timedelta(i) for i in range((today - min(s)).days)) if d not in s]
        if gap:
            lines += [f"MISSING: '{m}' has no number for {len(gap)} days, the first one on {gap[0]}. Treat them as unknown, never as zero."]
        stopped = (today - max(s)).days - 1
        if stopped > 0:
            lines += [f"STOPPED: the last number for '{m}' is from {max(s)}. Nothing for the {stopped} days since. Check the connection."]
        if gap:
            lines += [""]
    results.write_text("\n".join(lines))
    return rows, lines

if __name__ == "__main__":
    t = day(sys.argv[sys.argv.index("--today") + 1]) if "--today" in sys.argv else None
    rows, lines = run(today=t)
    print("\n".join(lines))
    sys.exit(1 if rows is None else 0)
