"""The transparent score, design stage (2020-2022 only, 5m chart).

Points = 3 x (fall over 4 hours in daily ATRs) + 1 for each of the daily trend checks that is up (close > EMA50, close > EMA200, EMA20 > EMA50)
         + optional points: fresh = the last 15 minutes fell at least 0.1 daily ATR, volume = 15-minute volume at least 4 x the 7-day average.
Compared with the plain rule (fall >= K in a 3-of-3 uptrend) at the same number of trades.
"""
from mlscalp_design import *

TP = lambda d: np.where(np.isfinite(d["tr_1d"]), np.round(1.5 * np.nan_to_num(d["tr_1d"]) + 1.5), -9)             # trend points 0-3; no reading = no trade
fresh = lambda d, x=.1: (F(d, "15m") >= x) * 1.0
vol = lambda d, x=4: (np.nan_to_num(d["vol_15m"]) >= x) * 1.0
SCORES = {"3 fall + trend": lambda d: 3 * F(d, "4h") + TP(d), "+ fresh": lambda d: 3 * F(d, "4h") + TP(d) + fresh(d), "+ volume": lambda d: 3 * F(d, "4h") + TP(d) + vol(d),
          "+ fresh + volume": lambda d: 3 * F(d, "4h") + TP(d) + fresh(d) + vol(d), "+ fresh + volume (2x and 8x)": lambda d: 3 * F(d, "4h") + TP(d) + fresh(d) + vol(d, 2) + vol(d, 8),
          "+ fresh + btc fell .5": lambda d: 3 * F(d, "4h") + TP(d) + fresh(d) + (np.nan_to_num(d["btc_4h"]) <= -.5)}

if __name__ == "__main__":
    T = Table("5m")
    for k in (1.0, .8, 1.25):
        n = T.count(lambda d: UP(d) & (S0(d) >= k), *Y); ref = T.trades(lambda d: UP(d) & (S0(d) >= k), *Y); print(f"\nas many trades as the plain rule at {k} ({n} in 2020-22, net {ref.net.mean():+.3f}, edge {ref.edge.mean():+.3f})")
        for nm, f in SCORES.items():
            if k == 1.25 and nm not in ("3 fall + trend", "+ fresh + volume"): continue
            show(T, "points " + nm, f, ANY, k, ref, n)
