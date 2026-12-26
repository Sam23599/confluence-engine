"""Shorts, honestly. A points score built from what the model's best sells look like, designed on 2020-2022, then read on 2023-2024.

State: close at most 0.5 daily ATR above the 20-day low. One point each: (a) at the bottom: within 0.1 daily ATR of the 4-hour low,
(b) daily trend 0 of 3, (c) 4h trend of Bitcoin down, (d) calm coin: daily ATR below its 90-day average, (e) no volume climax: 4-hour volume below 1.5 x
the weekly average. Sell at 3, 4 or 5 points, stop 1.5 U, out after 4 or 8 hours.
"""
from mlscalp_core import *


def points(C):
    n = lambda k: np.nan_to_num(C[k], nan=99.0); z = lambda k: np.nan_to_num(C[k])
    return (n("up_20d") <= .5) * ((n("up_4h") <= .1).astype(int) + (z("tr_1d") < -.9) + (z("btc_tr_4h") < -.9) + (n("d_rel") < 1) + (n("vol_4h") < 1.5))


def sig(C, k): return points(C) >= k


def low20(C): return np.nan_to_num(C["up_20d"], nan=99.0) <= 0


if __name__ == "__main__":
    V = [dict(name=f"5m short points>={k} hold{h}h", tf="5m", side=-1, hold=h, k=k, sig=partial(sig, k=k)) for h in (4, 8) for k in (3, 4, 5)]
    V += [dict(name=f"5m short new 20-day low hold{h}h", tf="5m", side=-1, hold=h, sig=low20) for h in (4, 8)]
    go(V)
