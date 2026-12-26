"""Session breakouts on gold, silver and oil, step 8: what was still missing for the ranges of today, so that each idea has had its chance.

Steps 1 to 4: breaks of the Asian range and of the first minutes of London, the pits and US stocks go on by 0.01 to 0.05% of the price, no more than the costs.
Still open: the first 15 minutes of London, a stop at half the range, targets of 1 to 3 times the risk, only with the 4-hour trend, and all of it together,
also on gold and silver alone, because the oil candles jump when the contract changes.
Last question, for the long and short side of the rule of step 7: how did the markets drift between the morning and the evening look?

Came out: half the range as a stop is worse everywhere, targets do not help. With the 4-hour trend the break of the Asian range goes from -0.05 to +0.03 R, after a quiet day to
+0.10 R; that is step 9. The first hour of London shows the same, weaker (+0.07 R, t 1.8), the pits and US stocks nothing. The markets drifted by 0.00 to 0.07% between the two
looks, too little to explain why shorts earned more than longs.

    python -m experiments.metals_sessions_rest"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import metals_lab as M
from experiments.metals_sessions import HALF, at, days
from experiments.metals_sessions_filters import part
from experiments.metals_sessions_maps import table, cell, trades
from experiments.metals_sessions_robust import SIMPLE

if __name__ == "__main__":
    R = {"Asia": dict(a=60, z=600, last=840), "London 15": dict(a=600, z=615, last=840), "London 60": dict(a=600, z=660, last=840), "pit 30": dict(a="pit", z="pit30", last=1140), "pit 60": dict(a="pit", z="pit60", last=1140), "stocks 60": dict(a=990, z=1050, last=1140)}
    C = {"half range": dict(stop=("range", .5)), "target 1": dict(tp=1.), "target 2": dict(tp=2.), "target 3": dict(tp=3.), "with 4h trend": dict(side="with", trend="4h"), "4h trend, quiet, .3 days": dict(side="with", trend="4h", quiet=(1, .8), stop=("atr", .3))}
    table("ranges of today, stop at the other side", R, C, lambda r, c, n: cell(n, **{**r, "out": 1200, **c}))
    G = ["XAUUSD", "XAGUSD"]; F = {"as they are": {}, "with 4h trend": dict(side="with", trend="4h"), "quiet": dict(quiet=(1, .8)), "both": dict(side="with", trend="4h", quiet=(1, .8))}
    table("gold and silver: ranges of today, stop at .3 normal days", R, F, lambda r, c, n: cell(n, markets=G, **{**r, "out": 1200, "stop": ("atr", .3), **c})); print()
    for n in (5, 10, 20):
        t = trades(**{**SIMPLE, "prev": n})
        for m, q in (("long", t.dir > 0), ("short", t.dir < 0)): part(f"two looks, {n} days, {m}", t, q)
    print("\nmean move from minute 330 to 1200 in % (to 2013 / from 2014)")
    for s in M.MARKETS:
        b = M.load(s); d = days(b)[0]; i, j = at(b, d, 330), at(b, d, 1200); k = j < len(b["t"]); x = (b["o"][j[k]] / b["o"][i[k]] - 1) * 100; a = b["t"][i[k]] < HALF; print(f"  {s}  {x[a].mean():+.3f} / {x[~a].mean():+.3f}   (standard error {x.std() / len(x) ** .5:.3f})")
