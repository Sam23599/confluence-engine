"""Stage 5: the chosen rule in the form a chart script can reproduce exactly, on 1h, 15m and 5m, and stress tests.

Rule: close beyond the highest high / lowest low of the 480 closed 1h candles (20 days) before the current hour; enter at
the next open; stop 3 x ATR14(1h) from the signal close; trail 8 x ATR14(1h) from the best price; no target; no trend filter.
python breakout_final.py 1h|15m|5m
"""
import sys
import pandas as pd
import breakout_core as B
import lab

P = dict(lb=20, unit="1hp", stop=3.0, trail=8.0)
r = lambda **k: {**P, **k}
CHARTS = {"FINAL 20d 3/8": P, "FINAL 30d 3/8": r(lb=30), "FINAL 20d 5/8": r(stop=5.0)}
ONLY_1H = {"+ BTC 4h trend 2 of 3": r(btc4=0.3), "+ a third off at 3R": r(tp1R=3.0, f1=1 / 3), "+ break-even after 2R": r(be=2.0),
           "shorts only if BTC daily is down": r(dirs=(-1,), btc1d=0.3), "shorts only if own daily is down": r(dirs=(-1,), tr1d=0.3),
           "costs 0.30% instead of 0.14%": r(cost=0.003), "entry one candle late": r(late=1)}
RND = {"random with-trend 3/8": dict(P, tr4=0.9)}

if __name__ == "__main__":
    tf = sys.argv[1]
    R = {**CHARTS, **(ONLY_1H if tf == "1h" else {})}
    T = B.run(tf, R, "final", RND)
    if tf == "1h":                                                       # the 1h yardstick is already counted
        T = T[T.vid != "random with-trend 3/8"]
    B.report(T, {**R, **RND}, tf, "final")
