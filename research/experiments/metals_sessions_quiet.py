"""Session breakouts on gold, silver and oil, step 3: breaks after a quiet day.

Step 2 (metals_sessions_filters.py): after a day with less than 0.7 of the usual range, breaks of every kind of range went further, in both halves and on nearly
every market; after a wide day they went nowhere. Effect 5 of the list written before the first run, and an old idea (quiet days are followed by busy ones).
Asked here:
    smooth     does the result fall step by step with the size of yesterday's range, or is 0.7 a lucky number?
    measure    is it the same when quiet means 2 or 3 quiet days, or yesterday was the narrowest day of 4 or 7?
    exits      stop, end of the trade, target, with the break of yesterday's and of the 5-day high or low
    start      when the orders are placed: first look of the day, London, pit open

Came out: it falls step by step, from +0.12 R (yesterday's range) and +0.18 R (5 days) after days below half the usual size to -0.13 and -0.10 R after the widest.
Two or three quiet days or the narrowest day of 4 or 7 show the same, no better. The evening of the same day is the best end, targets below 3 times the risk only cost
something, and the earlier the orders are in, the better.

    python -m experiments.metals_sessions_quiet [smooth] [measure] [exits] [start]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M
from experiments.metals_sessions import TAG, look, orders
from experiments.metals_sessions_filters import part

DAY1 = dict(prev=1, start=600, last=1140, out=1200, stop=("atr", .5)); DAY5 = {**DAY1, "prev": 5}
if __name__ == "__main__":
    ask = sys.argv[1:] or ["smooth", "measure", "exits", "start"]
    if "smooth" in ask:
        for n, k in {"yesterday": DAY1, "5 days": DAY5, "Asia, stop 0.5 days": dict(a=60, z=600, last=840, stop=("atr", .5)), "pit 60, stop 0.5 days": dict(a="pit", z="pit60", last=1140, stop=("atr", .5))}.items():
            t = pd.concat([M.simulate(M.load(s), orders(M.load(s), **{"out": 1200, **k})) for s in M.MARKETS], ignore_index=True); print(n)
            for lo, hi in ((0, .5), (.5, .6), (.6, .7), (.7, .8), (.8, 1.), (1., 1.3), (1.3, 9)): part(f"{n}, day before {lo} to {hi}", t, (t.yday >= lo) & (t.yday < hi))
    if "measure" in ask:
        for n, k in {"yesterday": DAY1, "5 days": DAY5}.items():
            for q in ((1, .6), (1, .7), (1, .8), (2, .6), (2, .7), (2, .8), (3, .6), (3, .7), (3, .8)): look(f"{n}, {q[0]} quiet days below {q[1]}", quiet=q, **k)
            for m in (4, 7): look(f"{n}, day before the narrowest of {m}", narrowest=m, **k)
    if "exits" in ask:
        for n, k in {"yesterday": DAY1, "5 days": DAY5}.items():
            for out in (1200, 1440 + 330, 1440 + 1200):
                for st in (("atr", .25), ("atr", .35), ("atr", .5), ("atr", .75), ("range", 1.)):
                    if n == "5 days" and st[0] == "range": continue
                    look(f"{n}, quiet .7, stop {st[1]} {st[0]}, out {out}", quiet=(1, .7), **{**k, "stop": st, "out": out})
            for tp in (1., 2., 3.): look(f"{n}, quiet .7, target {tp} R", quiet=(1, .7), tp=tp, **k)
    if "start" in ask:
        for n, k in {"yesterday": DAY1, "5 days": DAY5}.items():
            for start in (60, 330, 480, 900, 990): look(f"{n}, quiet .7, orders from {start}", quiet=(1, .7), **{**k, "start": start})
