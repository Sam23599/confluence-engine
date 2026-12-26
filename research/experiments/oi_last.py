"""Last questions on discovery.   python -m experiments.oi_last

1. Crowd rule (oi_crowd2: 2% each side, 24 hours, stop 3) with the rank taken over 14 or 60 days instead of 30: is 30 a lucky number? And by daily trend and side.
2. Do the ratios of the top traders say anything next to the crowd and past price moves? (one regression; they are missing for most of 2022)
3. Full daily downtrend, fall of 0.75 or 1.0: buy only when open interest of the whole market dropped (middle value of the coins with a reading, last hour, 1% or more)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from experiments import oi_core as O
from experiments.oi_crowd import state, cut, fit, BACK
from experiments.oi_crowd2 import signals, split
from experiments.oi_crash import against


def _window(j):
    sym, days = j; k = dict(O.coin(sym)); t0, z = O.rows(sym); x = pd.Series(z["acc"]).ffill(limit=2); n = days * 288; r = x.rolling(n, min_periods=n // 3).rank(pct=True).to_numpy(); a = O.at_close(k["b"], t0, dict(a=r))["a"]
    i = np.flatnonzero(k["live"] & np.isfinite(a) & ((a <= .02) | (a >= .98))); return O.take(k, i, np.where(a[i] <= .02, 1, -1), stop=3.0, hold_h=24, keep=["T"])


def _tops(j):
    k = state(j); c = k["b"]["c"]; m = k["live"] & np.isfinite(k["acc"]) & np.isfinite(k["topv"]) & np.isfinite(k["topn"]) & np.isfinite(k["m30d"]) & np.isfinite(k["place"]) & ((k["b"]["t"] + 300_000) % 3_600_000 == 0); i = np.flatnonzero(m); i = i[i + 288 < len(c)]
    return pd.DataFrame(dict(sym=j, t=k["b"]["t"][i], place=k["place"][i], f4=(c[i + 48] - c[i]) / k["D"][i], f24=(c[i + 288] - c[i]) / k["D"][i]) | {x: k[x][i] for x in ("acc", "topv", "topn")} | {"m" + n: k["m" + n][i] for n in BACK})


def _d1h(sym): k = O.coin(sym); return pd.Series(k["d1h"], index=k["b"]["t"], name=sym)


if __name__ == "__main__":
    P = signals("price", .7, 24, 3.0)
    for days in (14, 60): t = O.single(pd.concat(lab.pmap(_window, [(s, days) for s in lab.MAJORS], 5), ignore_index=True).sort_values(["sym", "i"], kind="stable")); y, L = cut(P, len(t)); O.show("oi 6 crowd", f"crowd 2% of {days} days, 24h, stop 3", t, y, dict(kind="crowd", level=.96, days=days)); print(split(t))
    print("\ncrowd 2% / 5% of 30 days by daily trend and side (trades of variants already logged)")
    for lv in (.96, .9):
        t = O.single(signals("crowd", lv, 24, 3.0)); r = pd.concat([O.random_entries("discovery", s, hold_h=24, stop=3.0, draws=3) for s in (1, -1)])
        for q, nm in ((1, "up"), (0, "mixed"), (-1, "down")): print(f"  {50 * (1 - lv):.0f}% daily {nm:6s}" + "   ".join(f"{'buys ' if s == 1 else 'shorts'} n={len(g):5d} net {g.net.mean():+.3f} t {lab.summary(g, boot=0)['t']:+.1f} (random {r.net[(r['T'] == q) & (r.dir == s)].mean():+.3f})" for s in (1, -1) for g in [t[(t["T"] == q) & (t.dir == s)]]))
    h = pd.concat(lab.pmap(_tops, lab.MAJORS, 5), ignore_index=True); price = ["m" + n for n in BACK] + ["place"]; print(f"\ncrowd and top traders side by side ({len(h)} coin-hours, no 2022 bear market): effect of rank 0 to 1 in daily ATRs")
    for y in ("f4", "f24"): r = fit(h, y, ["acc", "topv", "topn"] + price); print(f"  next {y[1:]}h: " + ", ".join(f"{c} {r[c][0]:+.3f} (t {r[c][1]:+.1f})" for c in ("acc", "topv", "topn")))
    lab.trial("oi regression", "crowd and top traders on the next 24h", O.single(P[P.x > .98]), {c: r[c] for c in ("acc", "topv", "topn")}, quiet=True)
    m = pd.concat(lab.pmap(_d1h, lab.MAJORS, 5), axis=1); mk = m.median(axis=1); f = O.falls(side=1, least=.5); f = f[f["T"] == -1]; f["mk"] = mk.reindex(f.t).to_numpy(); f = f[np.isfinite(f.mk) & np.isfinite(f.d1h)].reset_index(drop=True); print("\nfull daily downtrend, open interest of the whole market")
    for L in (.75, 1): against(f, O.level(f, L) & (f.mk <= -1), f"fall {L}, market OI 1h down 1%+", "oi 2 downtrend", level=L, reading="market d1h", k=1, trend="down")
