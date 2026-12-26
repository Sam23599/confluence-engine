"""Stages 2 and 3: change one thing at a time from the base rule and compare with it. Levels fixed in advance.

Base = close beyond the 20-day extreme, 4h trend agrees, stop 3 and trail 5 ATRs of the 1h chart.
A change only counts as better if it beats the base in both halves (2020-22 and 2023-24).
python breakout_filters.py 1h|15m|5m [exits|trend|candle|market|entry ...]
"""
import sys
import pandas as pd
import breakout_core as B
import lab

BASE = dict(lb=20, unit="1h", stop=3.0, trail=5.0, tr4=0.9)
v = lambda drop=(), **k: {**{a: b for a, b in BASE.items() if a not in drop}, **k}
SETS = dict(
    exits={"stop 2 trail 5": v(stop=2.0), "stop 4 trail 5": v(stop=4.0), "stop 3 trail 3.5": v(trail=3.5), "stop 3 trail 8": v(trail=8.0),
           "stop 2 trail 8": v(stop=2.0, trail=8.0), "stop 5 trail 8": v(stop=5.0, trail=8.0), "time stop 3 days": v(max_days=3), "time stop 7 days": v(max_days=7)},
    trend={"no trend filter": v(drop=("tr4",)), "4h trend 2 of 3": v(tr4=0.3), "daily 2 of 3, no 4h": v(drop=("tr4",), tr1d=0.3),
           "4h + daily 2 of 3": v(tr1d=0.3), "4h + daily full": v(tr1d=0.9), "4h + BTC 4h 2 of 3": v(btc4=0.3), "4h + BTC daily 2 of 3": v(btc1d=0.3)},
    candle={"body >= 0.5": v(body=0.5), "body >= 0.7": v(body=0.7), "wick <= 0.25": v(wick_max=0.25), "wick <= 0.10": v(wick_max=0.10),
            "range >= 1 ATR": v(size_min=1.0), "range >= 1.5 ATR": v(size_min=1.5), "range <= 2.5 ATR": v(size_max=2.5),
            "volume >= 1x day avg": v(vol_min=1.0), "volume >= 2x day avg": v(vol_min=2.0)},
    market={"atr_rank <= 0.5": v(atr_rank_max=0.5), "atr_rank >= 0.5": v(atr_rank_min=0.5), "squeeze bbw_rank <= 0.5": v(bbw_max=0.5),
            "ext <= 3 ATR4h": v(ext4_max=3.0), "ext <= 2 ATR4h": v(ext4_max=2.0), "adx 4h >= 25": v(adx4_min=25.0)},
    entry={"fresh 24h": v(fresh_h=24), "fresh 72h": v(fresh_h=72), "fresh 240h": v(fresh_h=240)},
)


def compare(T, base, names):
    f = {"all": lambda x: x, "20-22": lambda x: x[x.t < B.CUT], "23-24": lambda x: x[x.t >= B.CUT], "L": lambda x: x[x.dir == 1], "S": lambda x: x[x.dir == -1]}
    print("\ndifference from the base, net R per trade (share of resamples where it is better)")
    for n in names:
        o = []
        for k, g in f.items():
            a, b = g(T[T.vid == n]), g(T[T.vid == base])
            if len(a) > 20:
                q = lab.diff(a, b); o.append(f"{k} {q['diff']:+.3f} (p {q['p_better']:.2f})")
        print(f"{n:26s}", " | ".join(o), flush=True)


if __name__ == "__main__":
    tf, pick = sys.argv[1], sys.argv[2:] or list(SETS)
    R = {k: r for s in pick for k, r in SETS[s].items()}
    T = B.run(tf, {"base": BASE, **R}, "filters_" + "_".join(pick))
    new = T[T.vid != "base"]
    print("base:", lab.line(lab.summary(T[T.vid == "base"])), "\n")       # already counted in the grid
    B.report(new, R, tf, "one change")
    compare(T, "base", R)
