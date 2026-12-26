"""Rank correlation between the walk-forward predictions and what happened next, by year and by coin.

    python experiments/ceiling_ic.py 1h|15m

Also prints the same number for single readings, so it is clear how much the models add, and in which direction each
reading points. The t-value treats every calendar week as one observation because the coins move together.
"""
import sys
import numpy as np
import pandas as pd
from ceiling_data import *


def load(tf, first=2020):
    out = {}
    for s in lab.MAJORS:
        z = np.load(f"{TMP}/pred_{tf}_{s}.npz"); out[s] = {k: z[k] for k in z.files}
    return out


if __name__ == "__main__":
    tf = sys.argv[1]; Z = load(tf)
    sel = {s: np.flatnonzero((z["t"] >= lab.START) & np.isfinite(z["ridge_1d"])) for s, z in Z.items()}
    cat = lambda k: np.concatenate([Z[s][k][sel[s]] for s in Z])
    t = cat("t"); yr = pd.to_datetime(t, unit="ms").year.to_numpy(); coin = np.concatenate([[s[:-4]] * len(sel[s]) for s in Z])
    Y = np.concatenate([Z[s]["Y"][sel[s]] for s in Z])
    for m in ("trees", "ridge"):
        for j, h in enumerate(HORIZONS):
            p, y = cat(f"{m}_{h}"), Y[:, j]
            ic, tv = rank_corr(p, y, t)
            by = [rank_corr(p[yr == q], y[yr == q], t[yr == q])[0] for q in range(2020, 2025)]
            bc = {s: rank_corr(p[coin == s], y[coin == s], t[coin == s])[0] for s in dict.fromkeys(coin)}
            cells = [rank_corr(p[(yr == q) & (coin == s)], y[(yr == q) & (coin == s)], t[(yr == q) & (coin == s)])[0]
                     for q in range(2020, 2025) for s in bc]
            print(f"{tf} {m} {h}: corr {ic:+.3f} (t {tv:+.1f})  years", " ".join(f"{v:+.3f}" for v in by),
                  " coins", " ".join(f"{k}{v:+.3f}" for k, v in bc.items()),
                  f" coin-years positive {np.sum(np.array(cells) > 0)}/{np.sum(np.isfinite(cells))}", flush=True)
            # what the strongest predictions are followed by, in units of the normalised move
            r = pd.Series(p).rank(pct=True).to_numpy()
            print("      mean next move in the direction of the prediction, by strength:",
                  " ".join(f"{lo}-{hi}%:{np.nanmean((np.sign(p) * y)[(np.abs(2 * r - 1) * 100 >= lo) & (np.abs(2 * r - 1) * 100 < hi + .001)]):+.3f}"
                           for lo, hi in ((0, 25), (25, 50), (50, 75), (75, 90), (90, 95), (95, 98), (98, 100))))
