"""Pullback family, step 4: small dips inside a STRONG 4h trend, the same rules on every chart.

    python pullback_charts.py 1h|15m|5m

Strong = 4h trend aligned and stretched: the last 4h close at least 2 ATR(4h) beyond the 4h EMA50. Stop 3 x ATR(1h), trail 8 x ATR(1h)
on every chart. Yardstick: any full hour with the same filter. One control per chart uses the chart's own ATR instead.
"""
import os, sys
import pandas as pd
import pullback_core as P
from pullback_screen import show, OUT

W = dict(stop=3, ex=dict(trailR=0., trail_atr=8.))
PLAIN = {"1h": [], "15m": ["every_hour", "ema200", "ema200_1h", "rsi2_10", "rsi14_40", "sweep20"],
         "5m": ["every_hour", "ema200", "ema200_1h", "rsi14_40", "sweep20"]}
STRONG = {"1h": ["every_hour", "ema21", "rsi2_10", "sweep20"], "15m": ["every_hour", "ema50", "ema200", "rsi2_10", "rsi14_40", "sweep20"],
          "5m": ["every_hour", "ema200", "rsi14_40", "sweep20"]}

if __name__ == "__main__":
    tf = sys.argv[1]
    V, base = {}, {}
    for g in PLAIN[tf]:
        n = f"{g} | trend 4h | stop3 trail8"
        V[n] = dict(W, trig=g, trend="4h"); base[n] = "every_hour | trend 4h | stop3 trail8"
    for g in STRONG[tf]:
        n = f"{g} | trend 4h strong | stop3 trail8"
        V[n] = dict(W, trig=g, trend="4h", depth=(2, 99)); base[n] = "every_hour | trend 4h strong | stop3 trail8"
    if tf != "1h":
        n = "ema200 | trend 4h | stop3 trail8 chart ATR"
        V[n] = dict(W, trig="ema200", trend="4h", unit="atr"); base[n] = "every_hour | trend 4h | stop3 trail8"
    T = P.grid(tf, V)
    show(tf, V, T, base, "charts")
    pd.concat([t.assign(variant=n) for n, t in T.items()]).to_parquet(os.path.join(OUT, f"pullback_charts_{tf}.parquet"))
