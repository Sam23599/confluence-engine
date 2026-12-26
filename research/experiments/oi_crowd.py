"""Follow-up to question 6: the crowd ratio at its 30-day extreme beat random entries on both sides. Is that more than price momentum?   python -m experiments.oi_crowd

When few accounts are long, price usually stands near its 30-day high (the crowd sells into rises), so "against the crowd" is close to "with the move".
1. What does the ratio say about the next 4 and 24 hours once past price moves are known? Forward move in daily ATRs at every full hour, explained by the rank of the ratio
   and by the moves of the last 4 hours, day, 3, 7 and 30 days (in daily ATRs, capped) and the place of price in its 30-day range. Errors by week. (family "oi regression")
2. Same exits, same number of trades: enter on price alone. "high" = close in the top x% of its last 30 days, "3 days" = the 3-day move in daily ATRs above a level.
   These are yardsticks, x and the level are set by counts only."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from evaluate import PARTS
from experiments import oi_core as O

BACK = {"4h": 48, "1d": 288, "3d": 864, "7d": 2016, "30d": 8640}


def state(sym, part="discovery"):
    k = dict(O.coin(sym, part)); c = k["b"]["c"]; D = k["D"]
    for n, h in BACK.items(): k["m" + n] = np.clip((c - lab.shift(c, h)) / D, -12, 12)
    hh, ll = lab.highest(k["b"]["h"], 8640), lab.lowest(k["b"]["l"], 8640); k["place"] = (c - ll) / (hh - ll); k["prank"] = O.rank(pd.Series(c)).to_numpy(); return k


def _hours(j):
    sym, part = j; k = state(sym, part); c = k["b"]["c"]; m = k["live"] & np.isfinite(k["acc"]) & np.isfinite(k["m30d"]) & np.isfinite(k["place"]) & ((k["b"]["t"] + 300_000) % 3_600_000 == 0); i = np.flatnonzero(m); i = i[i + 288 < len(c)]
    return pd.DataFrame(dict(sym=sym, t=k["b"]["t"][i], T=k["T"][i], acc=k["acc"][i], place=k["place"][i], f4=(c[i + 48] - c[i]) / k["D"][i], f24=(c[i + 288] - c[i]) / k["D"][i]) | {"m" + n: k["m" + n][i] for n in BACK})


def fit(d, y, cols):
    X = np.column_stack([np.ones(len(d))] + [d[c] for c in cols]); Y = np.clip(d[y].to_numpy(), -6, 6); P = np.linalg.pinv(X.T @ X, hermitian=True); b = P @ (X.T @ Y); e = Y - X @ b
    _, inv = np.unique(d.t.to_numpy() // lab.WEEK, return_inverse=True); G = np.zeros((inv.max() + 1, X.shape[1])); np.add.at(G, inv, X * e[:, None]); V = P @ (G.T @ G) @ P; return dict(zip(cols, zip(b[1:], (b / np.sqrt(np.diag(V)))[1:])))


def _pick(j):
    sym, part, col, side, hold, least = j; k = state(sym, part); x = k[col] if col != "prank" else (k[col] if side == 1 else 1 - k[col]); x = x if col == "prank" else (side * x if col != "acc" else (1 - x if side == 1 else x))
    k["x"] = x; ok = k["live"] & np.isfinite(k["acc"]) & np.isfinite(x) & (x >= least); return O.take(k, np.flatnonzero(ok), side, hold_h=hold, keep=["T", "x", "acc", "prank", "m3d"])


def picks(col, side, hold, least, part="discovery"):
    return pd.concat(lab.pmap(_pick, [(s, part, col, side, hold, least) for s in PARTS[part][1]], 5), ignore_index=True).sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def cut(d, n):
    """The rows with the largest x that make n trades."""
    lo, hi = d.x.min(), d.x.max()
    for _ in range(24):
        mid = (lo + hi) / 2
        if len(O.single(d[d.x >= mid])) > n: lo = mid
        else: hi = mid
    return O.single(d[d.x >= lo]), lo


if __name__ == "__main__":
    h = pd.concat(lab.pmap(_hours, [(s, "discovery") for s in lab.MAJORS], 5), ignore_index=True); price = ["m" + n for n in BACK] + ["place"]; print(f"{len(h)} coin-hours; effect of the ratio's rank going from 0 to 1 on the next move, in daily ATRs")
    for y in ("f4", "f24"):
        for nm, m in (("all", h["T"] < 9), ("daily up", h["T"] == 1), ("mixed", h["T"] == 0), ("daily down", h["T"] == -1)):
            a, b = fit(h[m], y, ["acc"])["acc"], fit(h[m], y, ["acc"] + price)["acc"]; print(f"  next {y[1:]:>2s}h  {nm:11s} alone {a[0]:+.3f} (t {a[1]:+.1f})   with past price moves {b[0]:+.3f} (t {b[1]:+.1f})")
            if nm == "all": lab.trial("oi regression", f"crowd ratio on the next {y[1:]}h", O.random_entries("discovery", 1, draws=1), dict(alone=a, with_price=b), quiet=True)
    print()
    for hold in (24, 4):
        for side in (1, -1):
            t = O.single(picks("acc", side, hold, .99)); nm = "buy" if side == 1 else "short"; print(f"crowd ratio {'lowest' if side == 1 else 'highest'} 1% -> {nm} {hold}h: n={len(t)} net {t.net.mean():+.3f} t {lab.summary(t, boot=0)['t']:+.1f} | median price rank {t.prank.median():.2f}, 3-day move {t.m3d.median():+.1f} ATR")
            for col, least, what in (("prank", .9, "price alone, top of 30 days"), ("m3d", 1.0, "price alone, 3-day move"), ("m1d", .5, "price alone, 1-day move")):
                y, L = cut(picks(col, side, hold, least), len(t)); lab.trial("oi yardstick", f"{what}, {nm} {hold}h", y, dict(level=L, hold=hold, side=side), quiet=True); v = O.versus(t, y); print(f"    {what:30s} level {L:5.3f} n={len(y):5d} net {y.net.mean():+.3f} t {lab.summary(y, boot=0)['t']:+.1f} | crowd rule minus this {v['diff']:+.3f} (t {v['t']:+.1f})", flush=True)
