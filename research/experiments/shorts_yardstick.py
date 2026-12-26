"""Shorts study, part 1: what a short earns without any signal, and what price does after a fast fall. Discovery data, 1h.

    python shorts_yardstick.py

1. Random shorts (ten draws pooled, each traded one position at a time) with the exits of the trend rules: at any time, in a
   4h downtrend, in Bitcoin's daily downtrend, in the coin's own daily downtrend. Then each rule against its yardstick.
2. Average move of the coin after the first hour in which the 4-hour fall reached k daily ATRs, by daily trend. If price
   goes on falling, covering early costs money; if it rebounds by more than the cost, covering pays. Not a trade test.
"""
import numpy as np
import pandas as pd
from shorts_core import *

REG = {"any time": None, "4h down": lambda R: R["h4"] == -1, "BTC daily down": lambda R: R["bd"] == -1, "own daily down": lambda R: R["d"] == -1}


def pooled(B, filt, base, side="short", seeds=10, **x):
    d = 1 if side == "long" else -1
    return pd.concat([B.run(B.random(d, filt, seed=k), base, side, **x) for k in range(1, seeds + 1)], ignore_index=True)


def cl(x, wk):
    """mean and week-clustered t"""
    k = np.isfinite(x); x, wk = x[k], wk[k]
    if len(x) < 20: return np.nan, np.nan, len(x)
    _, v = np.unique(wk, return_inverse=True); e = np.bincount(v, x - x.mean())
    return x.mean(), x.mean() / (np.sqrt((e ** 2).sum()) / len(x)), len(x)


if __name__ == "__main__":
    B = Bench(); Y = {}
    for base in ("breakout", "score", "break120"):
        for nm, f in REG.items():
            Y[base, nm] = pooled(B, f, base)
            show(f"random short, {nm}, exits of {base}", Y[base, nm], dict(yardstick=nm, exits=base, seeds=10))
    print("\nrule minus random shorts with the same exits: difference in net R [90% range] chance it is better")
    for n in RULES:
        t = B.run(B.signals(n, "short"), n, "short")
        print(f"  {n:9s}", " | ".join(f"{nm}: {z['diff']:+.3f} [{z['lo']:+.2f},{z['hi']:+.2f}] {z['p_better']:.2f}"
                                       for nm in ("any time", "4h down") for z in [lab.diff(t, Y["breakout" if n == "pullback" else n, nm])]))

    H = (4, 12, 24, 48, 72, 120)
    print("\nmove of the coin in % after a fast move (mean, week-clustered t); event = first hour in 24 hours")
    for sign, word in ((1, "FALL"), (-1, "RISE")):
        for k in (0.8, 1.0, 1.25, 1.5):
            for reg in (-1, 0, 1):
                acc, wk = {h: [] for h in H}, []
                for s, b in B.B.items():
                    R, c = B.R[s], b["c"]
                    on = np.nan_to_num(sign * R["fall4"]) >= k
                    first = on & (pd.Series(on.astype(float)).rolling(24, min_periods=1).max().shift(1).fillna(0).to_numpy() == 0)
                    i = np.flatnonzero(first & R["ok"] & (R["d"] == reg)); i = i[i < len(c) - 130]
                    wk.append(b["t"][i] // lab.WEEK)
                    for h in H: acc[h].append(100 * (c[i + h] / b["o"][i + 1] - 1))
                w = np.concatenate(wk)
                print(f"  {word} {k:4.2f} daily ATR in 4h, daily trend {reg:+d}: n={len(w):4d}  " +
                      "  ".join(f"{h}h {m:+.2f} ({t:+.1f})" for h in H for m, t, _ in [cl(np.concatenate(acc[h]), w)]))
