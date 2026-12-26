"""Session breakouts on gold, silver and oil, step 5: one rule taken apart.

The rule in the middle of the maps of step 4: after a day with less than 0.8 of the usual range, at the first look of the day (minute 330), a buy stop at the
high and a sell stop at the low of the last 10 days, stop loss half a normal day away, everything closed at minute 1200.

Came out: +0.119 R, t 3.4, above zero in all ten years, on all four markets, and with every setting one step up or down.

    parts        quiet or not in steps, level already broken at 330, hour of the entry, side, market, year, weekday
    neighbours   every setting one step up and down, one at a time
    python -m experiments.metals_sessions_detail [parts] [neighbours]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M
from experiments.metals_sessions import TAG, look, orders
from experiments.metals_sessions_filters import part
from experiments.metals_sessions_maps import cell, table, trades

RULE = dict(prev=10, start=330, last=1140, out=1200, stop=("atr", .5), quiet=(1, .8))
if __name__ == "__main__":
    ask = sys.argv[1:] or ["parts", "neighbours"]
    if "parts" in ask:
        t = look("10 days, quiet .8, from 330", **RULE); a = trades(**{**RULE, "quiet": None}); m = M.load("XAUUSD")["minute"]
        t["at"] = np.concatenate([M.load(s)["minute"][t.fill_i[t.sym == s].astype(int)] for s in M.MARKETS]); y = pd.to_datetime(t.t, unit="ms").dt.year
        print("\nall breaks of the 10-day range, by the size of the day before")
        for lo, hi in ((0, .5), (.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.), (1., 1.2), (1.2, 1.5), (1.5, 9), (0, 9)): part(f"10 days, day before {lo} to {hi}", a, (a.yday >= lo) & (a.yday < hi))
        print("\nthe rule in parts")
        for n, q in [("level already broken at 330", t.late), ("level not broken yet", ~t.late), ("in before 600", t["at"] < 600), ("in 600 to 780", (t["at"] >= 600) & (t["at"] < 780)), ("in 780 to 920", (t["at"] >= 780) & (t["at"] < 920)), ("in from 920", t["at"] >= 920), ("long", t.dir > 0), ("short", t.dir < 0),
                     *[(s, t.sym == s) for s in M.MARKETS], *[(f"weekday {d}", (t.t // M.DAY + 3) % 7 == d) for d in range(5)], *[(str(v), y == v) for v in sorted(y.unique())]]: part("10 days rule, " + n, t, q)
        print("\nyears by side:", {k: {int(v): round(float(x), 2) for v, x in g.groupby(y[g.index]).net.mean().items()} for k, g in t.groupby("dir")})
    if "neighbours" in ask:
        N = {"days of the range": ("prev", (5, 7, 8, 12, 15, 20)), "quiet below": ("quiet", ((1, .6), (1, .7), (1, .75), (1, .85), (1, .9), (1, 1.), (2, .8), (3, .8))), "stop": ("stop", tuple(("atr", x) for x in (.3, .4, .6, .7, 1.))), "orders from": ("start", (240, 270, 300, 390, 450, 510, 600)),
             "cancelled at": ("last", (840, 960, 1050, 1190)), "out at": ("out", (1150, 1170, 1230, 1260, 1290, 1320)), "days behind a normal day": ("norm", (10, 15, 30, 40)), "away from the level (days)": ("buf", (.02, .05, .1)), "candles late": ("delay", (1, 3, 6)), "already broken": ("broken", ("skip",)), "target": ("tp", (1., 1.5, 2., 3., 4.))}
        print(f"\n{'the rule':28s}{cell('10 days rule', **RULE)}")
        for n, (k, vs) in N.items():
            for v in vs: print(f"{n:26s}{str(v if not isinstance(v, tuple) else v[-1] if k == 'stop' else v):12s}{cell(f'10 days rule, {n} {v}', **{**RULE, k: v})}", flush=True)
