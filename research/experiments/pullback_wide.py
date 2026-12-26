"""Pullback family, step 3 on the 1h chart: everything again with the wide trailing stop that step 2 pointed to.

    python pullback_wide.py

Stop 3 x ATR(1h), trail 8 x ATR(1h). Checks: is the profit only market drift (no trend filter, one side at a time; entries
AGAINST the 4h trend)? Does the depth of the dip matter? Do other triggers or limit orders help?
"""
import os
import pandas as pd
import pullback_core as P
from pullback_screen import show, OUT

W = dict(stop=3, ex=dict(trailR=0., trail_atr=8.))

if __name__ == "__main__":
    V, base = {}, {}

    def add(g, trend, tag="", ref=None, **kw):
        n = f"{g} | trend {trend} | stop3 trail8{tag}"
        V[n] = dict(W, trig=g, trend=trend, **kw); base[n] = ref or f"every_hour | trend {trend} | stop3 trail8"

    ref = "every_hour | trend 4h | stop3 trail8"
    add("every_hour", "none", " longs", side=1); add("every_hour", "none", " shorts", side=-1); add("every_hour", "against4h")
    for g in ("ema50", "rsi2_10", "rsi14_40", "macd", "sweep20", "dipbreak", "breakout120"):
        add(g, "4h")
    for t in ("4h+1d", "4h+btc4h", "4h+btc1d", "4h+fresh"):
        add("every_hour", t); add("ema200", t)
    for lo, hi in ((0, 1), (1, 2), (2, 4), (4, 99)):
        add("every_hour", "4h", f" depth{lo}-{hi}", ref=ref, depth=(lo, hi))
    for g in ("ema21", "ema200"):
        for m in (.5, 1.):
            add(g, "4h", f" limit{m}", ref=f"{g} | trend 4h | stop3 trail8", lim=m, lim_h=24)
    T = P.grid("1h", V)
    old = pd.read_parquet(os.path.join(OUT, "pullback_exits_1h.parquet"))
    names = list(T)
    for n in (ref, "ema21 | trend 4h | stop3 trail8", "ema200 | trend 4h | stop3 trail8"):          # registered in step 2
        T[n] = old[old.variant == n].drop(columns="variant")
    keep = {n: T[n] for n in names}

    class Both(dict):                                                                               # yardsticks available, not registered again
        def items(self): return keep.items()
    show("1h", V, Both(T), base, "wide")
    pd.concat([t.assign(variant=n) for n, t in keep.items()]).to_parquet(os.path.join(OUT, "pullback_wide_1h.parquet"))
