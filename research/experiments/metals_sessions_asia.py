"""Session breakouts on gold, silver and oil, step 9: the Asian range broken in London in the direction of the 4-hour trend.

Step 8 left one of the ranges of today alive: the break of the Asian range (minutes 60 to 600), traded only in the direction in which the price stands against its average
of 30 four-hour candles, after a day with less than 0.8 of the usual range. The same maps as for the rule of step 5, before believing it.

Came out: above zero around nearly every setting, but t only 2.6 on four markets and 2.9 on gold and silver, US oil and the years 2017 and 2018 at about zero. That misses the marks.
Step 12 adds that the close stop makes it depend on perfect fills: 0.05% worse, and +0.16 R become +0.02 R.

    map       length of the trend x quiet, trend x stop, end of the range x end of the order, end of the trade
    parts     quiet in steps, sides, markets, years, against the trend, and how many trades it shares with the rule of step 7
    python -m experiments.metals_sessions_asia [map] [parts]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M
from experiments.metals_sessions import look
from experiments.metals_sessions_filters import part
from experiments.metals_sessions_maps import cell, table, trades
from experiments.metals_sessions_robust import SIMPLE

ASIA = dict(a=60, z=600, last=840, out=1200, side="with", trend="4h", quiet=(1, .8), stop=("atr", .3))
if __name__ == "__main__":
    ask = sys.argv[1:] or ["map", "parts"]
    if "map" in ask:
        T = {f"{h} h average": dict(trend=f"{h}h") for h in (24, 48, 72, 120, 240, 480)}
        table("Asia: trend x quiet below", T, {"any": dict(quiet=None), "1.0": dict(quiet=(1, 1.)), "0.9": dict(quiet=(1, .9)), "0.8": {}, "0.7": dict(quiet=(1, .7)), "0.6": dict(quiet=(1, .6))}, lambda r, c, n: cell(n, **{**ASIA, **r, **c}))
        table("Asia: trend x stop", T, {**{str(x): dict(stop=("atr", x)) for x in (.2, .3, .4, .5, .75)}, "other side": dict(stop=("range", 1.))}, lambda r, c, n: cell(n, **{**ASIA, **r, **c}))
        table("Asia: range until x cancelled at", {str(z): dict(z=z) for z in (420, 510, 540, 600, 660)}, {str(x): dict(last=x) for x in (720, 840, 960, 1140)}, lambda r, c, n: cell(n, **{**ASIA, **r, **c}))
        table("Asia: range from x out at", {str(z): dict(a=z) for z in (60, 180, 300)}, {str(x): dict(out=x) for x in (960, 1080, 1200, 1290, 1380)}, lambda r, c, n: cell(n, **{**ASIA, **r, **c}))
    if "parts" in ask:
        t = look("Asia with the 4h trend after a quiet day", **ASIA); a = trades(**{**ASIA, "quiet": None}); y = pd.to_datetime(t.t, unit="ms").dt.year
        for lo, hi in ((0, .5), (.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.), (1., 1.3), (1.3, 9)): part(f"Asia with trend, day before {lo} to {hi}", a, (a.yday >= lo) & (a.yday < hi))
        for n, q in [("long", t.dir > 0), ("short", t.dir < 0), *[(s, t.sym == s) for s in M.MARKETS], *[(str(v), y == v) for v in sorted(y.unique())]]: part("Asia rule, " + n, t, q)
        look("Asia after a quiet day, against the 4h trend", **{**ASIA, "side": "against"}); look("Asia after a quiet day, both directions", **{**ASIA, "side": "both"})
        r = trades(**SIMPLE); key = lambda x: x.sym + (x.t // M.DAY).astype(str) + x.dir.astype(str); print(f"\n{100 * key(t).isin(set(key(r))).mean():.0f}% of these trades share market, day and side with a trade of the rule of step 7, which has {len(r)} trades")
