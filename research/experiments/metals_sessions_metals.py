"""Session breakouts, step 12: both surviving rules on gold and silver alone, because the oil candles jump when the contract changes.

    break10   the break of the 10-day level after a quiet day (step 7): days x quiet, days x stop, morning look x evening look, sides, hour of the entry
    asia      the break of the Asian range with the 4-hour trend after a quiet day (step 9): trend x quiet, trend x stop, cancelled x out, worse fills

Came out: the 10-day break reaches the marks on these two alone (+0.149 R, t 3.1, ten of ten years) and with all neighbouring settings it stays above zero. More than half of its profit comes
from gold shorts, and orders placed after minute 900 earn little. The Asian range stays just below the marks (t 2.9), and silver adds little to it.

    python -m experiments.metals_sessions_metals [break10] [asia]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import metals_lab as M
from experiments.metals_sessions import TAG, look, orders
from experiments.metals_sessions_asia import ASIA
from experiments.metals_sessions_fills import METALS, line
from experiments.metals_sessions_filters import part
from experiments.metals_sessions_maps import cell, table, trades
from experiments.metals_sessions_robust import SIMPLE

if __name__ == "__main__":
    ask = sys.argv[1:] or ["break10", "asia"]; on = lambda base: lambda r, c, n: cell(n, markets=METALS, **{**base, **r, **c})
    if "break10" in ask:
        D = {f"{n} days": dict(prev=n) for n in (1, 2, 3, 5, 7, 10, 15, 20)}
        t = look("two looks a day, gold and silver", markets=METALS, **SIMPLE); M.coin_flip(orders, markets=METALS, **SIMPLE)
        table("gold and silver: days x quiet below", D, {"any": dict(quiet=None), **{str(q): dict(quiet=(1, q)) for q in (1., .9, .8, .7, .6)}}, on(SIMPLE))
        table("gold and silver: days x stop", D, {str(q): dict(stop=("atr", q)) for q in (.3, .4, .5, .6, .75)}, on(SIMPLE))
        table("gold and silver, 10 days: orders from x out at (cancelled then too)", {str(q): dict(start=q) for q in (240, 330, 420, 510, 600, 780, 900)}, {str(q): dict(out=q, last=q) for q in (960, 1080, 1140, 1200, 1260, 1320)}, on(SIMPLE)); print()
        at = np.concatenate([M.load(s)["minute"][t.fill_i[t.sym == s].astype(int)] for s in METALS]); L = t.dir > 0
        for n, q in [("long", L), ("short", ~L), *((f"{w} {v}", (t.sym == s) & (L if v == "long" else ~L)) for w, s in (("gold", METALS[0]), ("silver", METALS[1])) for v in ("long", "short")), ("in before 600", at < 600), ("in 600 to 920", (at >= 600) & (at < 920)), ("in 920 to 1100", (at >= 920) & (at < 1100)), ("in from 1100", at >= 1100)]: part("two looks, gold and silver, " + n, t, q)
    if "asia" in ask:
        T = {f"{h} h average": dict(trend=f"{h}h") for h in (48, 72, 96, 120, 168, 240, 480)}
        look("Asia with the 4h trend after a quiet day, gold and silver", markets=METALS, **ASIA); M.coin_flip(orders, markets=METALS, **ASIA)
        table("gold and silver, Asia: trend x quiet", T, {"any": dict(quiet=None), **{str(q): dict(quiet=(1, q)) for q in (1., .9, .8, .7, .6)}}, on(ASIA))
        table("gold and silver, Asia: trend x stop", T, {**{str(x): dict(stop=("atr", x)) for x in (.2, .3, .4, .5)}, "other side": dict(stop=("range", 1.)), "half range": dict(stop=("range", .5))}, on(ASIA))
        table("gold and silver, Asia: cancelled x out", {str(x): dict(last=x) for x in (720, 840, 960)}, {str(x): dict(out=x) for x in (990, 1080, 1140, 1200, 1290)}, on(ASIA))
        print(f"\n{'worse fills':44s}" + "".join(f"{c:21s}" for c in ("at the level", "0.02% worse", "0.05% worse", "one candle late")))
        for b in (0., -.02, -.05, -.1): line(f"Asia, order {-b} days inside", trades(markets=METALS, **{**ASIA, "buf": b}))
        for s in METALS: line(f"Asia, {s} alone", trades(markets=[s], **ASIA))
