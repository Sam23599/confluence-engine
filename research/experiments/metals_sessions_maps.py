"""Session breakouts on gold, silver and oil, step 4: maps around the break after a quiet day, to judge whole neighbourhoods instead of single cells.

    size       days of the range (1 to 20) against how quiet the day before was
    stop       days of the range against the distance of the stop
    clock      when the orders are placed, when unfilled ones are cancelled, when the trade ends
    hours      the same idea without calendar days: the range of the last 12 to 120 trading hours, only when it is narrow
    session    narrow ranges of today (Asia, first hours) with a stop measured in normal days, so that costs do not eat the result
Cells: average after costs in R, t over weeks, before costs to 2013 / from 2014.

Came out: after a quiet day, with the orders in at the first look, every length from 1 to 20 days and every stop ends above zero after costs. 10 days are in the middle of it
(+0.12 to +0.19 R, t 2.2 to 3.7). The last 24 to 120 trading hours show the same, weaker. Narrow ranges of today bring nothing.

    python -m experiments.metals_sessions_maps [size] [stop] [clock] [hours] [session]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M
from experiments.metals_sessions import HALF, TAG, orders

RULE = dict(prev=5, start=330, last=1140, out=1200, stop=("atr", .5), quiet=(1, .7))


def trades(fn=orders, markets=M.MARKETS, **k): return pd.concat([M.simulate(M.load(s), fn(M.load(s), **k)) for s in markets], ignore_index=True)


def cell(name, fn=orders, markets=M.MARKETS, **k):
    """Runs and counts one variant, returns a short text for a table."""
    t = trades(fn, markets, **k); s = M.summary(TAG + name, t, show=False)
    if not s: return "too few"
    a = t.t < HALF; return f"{s['avg']:+.3f} t{s['t']:+.1f} n{s['n']:<5d}{t.gross[a].mean():+.2f}/{t.gross[~a].mean():+.2f}"


def table(title, rows, cols, f):
    print(f"\n{title}\n{'':16s}" + "".join(f"{c:>32s}" for c in cols)); [print(f"{r:16s}" + "".join(f"{f(rows[r], cols[c], f'{title}, {r}, {c}'):>32s}" for c in cols), flush=True) for r in rows]


if __name__ == "__main__":
    ask = sys.argv[1:] or ["size", "stop", "clock", "hours", "session"]
    if "size" in ask: table("days of the range x quiet below", {f"{n} days": dict(prev=n) for n in (1, 2, 3, 5, 10, 20)}, {str(q): dict(quiet=(1, q)) for q in (.5, .6, .7, .8, .9)}, lambda r, c, n: cell(n, **{**RULE, **r, **c}))
    if "stop" in ask: table("days of the range x stop", {f"{n} days": dict(prev=n) for n in (1, 2, 3, 5, 10, 20)}, {str(q): dict(stop=("atr", q)) for q in (.2, .3, .4, .5, .75)}, lambda r, c, n: cell(n, **{**RULE, **r, **c}))
    if "clock" in ask:
        for d in (1, 5): table(f"{d} days: orders from x out at", {str(q): dict(start=q) for q in (60, 180, 270, 330, 420, 540, 660, 780)}, {str(q): dict(out=q, last=min(q - 60, 1140)) for q in (960, 1080, 1200, 1290, 1380)}, lambda r, c, n: cell(n, **{**RULE, "prev": d, **r, **c}))
        for d in (1, 5): table(f"{d} days: orders from x cancelled at", {str(q): dict(start=q) for q in (330, 600)}, {str(q): dict(last=q) for q in (720, 840, 960, 1080, 1190)}, lambda r, c, n: cell(n, **{**RULE, "prev": d, **r, **c}))
    if "hours" in ask:
        for st in (330, 600): table(f"last hours from {st} x range below", {f"{n} hours": dict(prev=0, quiet=None, hours=n, start=st) for n in (12, 24, 48, 72, 120)}, {f"{q}": q for q in (.5, .6, .7, .8, 99)}, lambda r, c, n: cell(n, **{**RULE, **r, "width": (0, c * (r["hours"] / 24) ** .5)}))
    if "session" in ask:
        R = {"Asia 60-600": dict(a=60, z=600, start=600, last=840), "Asia, all day": dict(a=60, z=600, start=600), "day to pit": dict(a=60, z="pit", start="pit"), "London 60": dict(a=600, z=660, start=660), "pit 60": dict(a="pit", z="pit60", start="pit60")}
        W = {"Asia 60-600": (.2, .3), "Asia, all day": (.2, .3), "day to pit": (.35, .5), "London 60": (.1, .15), "pit 60": (.15, .25)}
        for st in (.3, .5): table(f"range of today, stop {st}", {k: (k, v) for k, v in R.items()}, {"narrow": (0, None), "narrow or medium": (1, None), "any, quiet .7": (None, (1, .7)), "medium, quiet .7": (1, (1, .7))},
                                  lambda r, c, n: cell(n, **{**RULE, "prev": 0, **r[1], "stop": ("atr", st), "quiet": c[1], "width": None if c[0] is None else (0, W[r[0]][c[0]])}))
