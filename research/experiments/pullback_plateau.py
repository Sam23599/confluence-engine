"""Pullback family, step 5: last ideas and the neighbours of the two rules worth describing.

    python pullback_plateau.py

1h   textbook swing dip (daily trend up, 4h trend turned down, then a turn on the chart); quick bounce (out after 12 hours);
     neighbours of "touch of EMA200 in the 4h trend"
all  neighbours of "sweep of the 20-candle low inside a strong 4h trend" (centre: depth >= 2, stop 3, trail 8, 20 candles)
"""
import os
import pandas as pd
import pullback_core as P
from pullback_screen import show, OUT


def ex(k): return dict(trailR=0., trail_atr=float(k))


def var(g, trend="4h", stop=3, trail=8, **kw): return dict(trig=g, trend=trend, stop=stop, ex=ex(trail) if trail else {}, **kw)


def sweep(n=20, depth=2, stop=3, trail=8): return var(f"sweep{n}", stop=stop, trail=trail, depth=(depth, 99))


NEAR = {"1h": [dict(depth=1), dict(depth=3), dict(trail=6), dict(trail=12), dict(stop=4)],
        "15m": [dict(depth=1), dict(depth=3), dict(trail=6), dict(trail=10), dict(trail=12), dict(stop=2), dict(stop=4), dict(n=10), dict(n=40)],
        "5m": [dict(trail=6), dict(trail=12), dict(n=60)]}

if __name__ == "__main__":
    for tf in ("1h", "15m", "5m"):
        V, base = {}, {}
        if tf == "1h":
            for g in ("every_hour", "reclaim200", "dipbreak"):
                n = f"{g} | trend 1d, 4h against | stop3 trail8"
                V[n] = var(g, "1d, 4h against"); base[n] = "every_hour | trend 1d, 4h against | stop3 trail8"
            for g in ("every_hour", "rsi2_10", "sweep20"):
                n = f"{g} | trend 4h | stop3 out after 12h"
                V[n] = var(g, trail=0, hours=12); base[n] = "every_hour | trend 4h | stop3 out after 12h"
            for g, k in (("ema150", 8), ("ema250", 8), ("ema200", 6), ("ema200", 10)):
                V[f"{g} | trend 4h | stop3 trail{k}"] = var(g, trail=k)
        for c in NEAR[tf]:
            q = dict(n=20, depth=2, stop=3, trail=8); q.update(c)
            V[f"sweep{q['n']} | trend 4h depth>={q['depth']} | stop{q['stop']} trail{q['trail']}"] = sweep(**q)
        T = P.grid(tf, V)
        print("===", tf); show(tf, V, T, base, "plateau")
        pd.concat([t.assign(variant=n) for n, t in T.items()]).to_parquet(os.path.join(OUT, f"pullback_plateau_{tf}.parquet"))
