"""Falls when the daily trend is NOT a clean uptrend: how big must they be to pay as much as the plain rule?

Trend points = close > EMA50, close > EMA200, EMA20 > EMA50 of the last closed day: 3 = the plain rule's uptrend. Mixed = 1 or 2, down = 0.
Coins with fewer than 200 daily candles have no trend reading and are left out.
"""
from mlscalp_fast import *

if __name__ == "__main__":
    T = Table("5m"); tr1 = lambda d: np.nan_to_num(d["tr_1d"], nan=9.0)                                   # -1, -1/3, 1/3, 1
    S = {"up 3 of 3": lambda d: UP(d), "mixed": lambda d: (np.abs(tr1(d)) < .9), "down 0 of 3": lambda d: tr1(d) < -.9}
    for n, g in S.items():
        for lo, hi in ((.8, 1), (1, 1.25), (1.25, 1.5), (1.5, 2), (2, 99)):                                 # signal candle inside the size band
            tr = T.trades(lambda d: g(d) & (F(d, "4h") >= lo) & (F(d, "4h") < hi)); lab.trial("mlscalp", f"5m {n} fall {lo}-{hi}", tr, dict(lo=lo, hi=hi, trend=n), quiet=True); print(text(f"{n:12s} fall {lo}-{hi}", tr), flush=True)
