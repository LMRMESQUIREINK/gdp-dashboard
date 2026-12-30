#!/usr/bin/env python3
"""Compares your ads, or your posts, with each other. No AI in here, and the AI is not allowed to edit it.

    python3 brain/compare.py ads      calls for the money, from numbers/ads.csv
    python3 brain/compare.py posts    website clicks for the views, from numbers/posts.csv
    add --since 2026-12-01 to leave out anything older

For each one it asks: if this was no different from the rest, how often would it look this far off just by luck?
Needs Python 3 and nothing else. Your own column names work too: --name ad --per spend --count orders
"""
import csv, sys
from collections import OrderedDict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KINDS = {"ads": ("numbers/ads.csv", "ad", "spend", "calls", "week_starting"), "posts": ("numbers/posts.csv", "post", "views", "website_clicks", "date")}
LUCK = 0.05     # shared between everything on the list, so a long list doesn't make lucky ones look good

def tails(k, n, share):
    """How often luck alone gives k or fewer, and k or more, out of n."""
    p = [comb(n, i) * share ** i * (1 - share) ** (n - i) for i in range(n + 1)]
    return sum(p[:k + 1]), sum(p[k:])

def add_up(path, name, per, count, when, since=""):
    out, blank = OrderedDict(), []
    with open(path, newline="") as f:
        for n, r in enumerate(csv.DictReader(f), 2):
            if since and (r.get(when) or "") < since:
                continue
            a, b = (r.get(per) or "").strip(), (r.get(count) or "").strip()
            if not a or not b:
                blank.append(n); continue
            t = out.setdefault(r[name].strip(), [0.0, 0])
            t[0] += float(a.replace(",", "").replace("$", "")); t[1] += int(float(b.replace(",", "")))
    return out, blank

def compare(items):
    all_per, all_count, rows = sum(v[0] for v in items.values()), sum(v[1] for v in items.values()), []
    for name, (per, count) in items.items():
        if len(items) < 2 or not all_count or not per:
            rows.append((name, per, count, "CAN'T TELL YET")); continue
        low, high = tails(count, all_count, per / all_per)
        line = LUCK / 2 / len(items)
        rows.append((name, per, count, "MORE THAN THE REST" if high < line else "FEWER THAN THE REST" if low < line else "CAN'T TELL YET"))
    return rows

if __name__ == "__main__":
    a = sys.argv[1:]
    kind = a[0] if a and a[0] in KINDS else "ads"
    path, name, per, count, when = KINDS[kind]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    name, per, count = opt("--name", name), opt("--per", per), opt("--count", count)
    items, blank = add_up(ROOT / path, name, per, count, when, opt("--since", ""))
    each = (lambda p, c: f"${p / c:,.0f} for each" if c else "none yet") if kind == "ads" else (lambda p, c: f"{c / p * 1000:.0f} per 1,000 views" if p else "no views")
    print(f"| {name} | {per} | {count} | | |\n|---|---|---|---|---|")
    for n, p, c, v in sorted(compare(items), key=lambda r: -(r[2] / r[1] if r[1] else 0)):
        print(f"| {n} | {p:,.0f} | {c:,} | {each(p, c)} | {v} |")
    if blank:
        print(f"\nLeft out {len(blank)} rows with a blank in them: line {', '.join(map(str, blank))}.")
    print("\nThis compares them with each other. It can't see who each one was shown to, so try the good ones again before you count on them.")
