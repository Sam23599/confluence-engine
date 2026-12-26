"""Pullback family, step 2 on the 1h chart: exits, stop size, slower risk unit and stronger trend filters.

    python pullback_exits.py

Compared for the two ends of the best trigger group (touch of EMA21 and of EMA200) and for the yardstick "every_hour".
"""
import os
import pandas as pd
import pullback_core as P
from pullback_screen import show, OUT

tr = lambda k: dict(trailR=0., trail_atr=float(k))
tgt = lambda r: dict(tp1R=0., tp2R=float(r))

if __name__ == "__main__":
    V, base = {}, {}

    def add(g, trend, tag, **kw):
        n = f"{g} | trend {trend} | {tag}"
        V[n] = dict(trig=g, trend=trend, **kw); base[n] = f"every_hour | trend {trend} | {tag}"

    for g in ("every_hour", "ema21", "ema200"):
        for s, tag, ex in ((3, "target2R", tgt(2)), (3, "target3R", tgt(3)), (3, "trail3", tr(3)), (3, "trail8", tr(8)), (2, "trail5", tr(5)),
                           (4, "trail5", tr(5)), (4, "trail8", tr(8))):
            add(g, "4h", f"stop{s} {tag}", stop=s, ex=ex)
        for s, k in ((1.5, 3), (3, 5)):
            add(g, "4h", f"stop{s} trail{k} ATR4h", stop=s, ex=tr(k), unit="atr_4h")
        for t in ("4h+btc4h", "4h+btc1d"):
            add(g, t, "stop3 trail5", stop=3, ex=tr(5))
    for g in ("every_hour", "ema21", "ema50", "ema200", "rsi2_10", "sweep20"):
        add(g, "4h+fresh", "stop3 trail5", stop=3, ex=tr(5))
    add("breakout120", "4h", "stop3 trail5", stop=3, ex=tr(5))
    T = P.grid("1h", V)
    show("1h", V, T, base, "exits")
    pd.concat([t.assign(variant=n) for n, t in T.items()]).to_parquet(os.path.join(OUT, "pullback_exits_1h.parquet"))
