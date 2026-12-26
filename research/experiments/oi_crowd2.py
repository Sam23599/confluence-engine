"""The crowd ratio as a rule for both sides, next to price momentum with the same number of trades.   python -m experiments.oi_crowd2 [main | more | hourly]

crowd   s = 1 - 2 x rank of the long/short account ratio in 30 days: +1 = fewer accounts long than at any time this month, -1 = more than at any time
price   s = 2 x rank of the close in 30 days - 1
both    the average of the two
Buy when s >= level, short when s <= -level, at every 5-minute close, one trade at a time per coin (both sides together). Out after `hold` hours or at the stop (in 1h ATRs).
`late` reads the ratio that many 5-minute rows late. Yardstick: "price" with the level that gives as many trades, and random entries.
main: trades of main edition 2.3 split by where the crowd stands at the signal. more: out after 12 or 48 hours, and no trades against the daily trend.
hourly: the version a TradingView script could hold in memory: ratio read once an hour, rank among its last 720 hourly values, signals at hour closes only."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from evaluate import PARTS
from experiments import oi_core as O
from experiments.oi_crowd import state, cut
from experiments.oi_breakout import _main, sides


def _signal(j):
    sym, part, kind, least, hold, stop, late = j; k = state(sym, part); a = lab.shift(k["acc"], late) if late else k["acc"]
    s = {"crowd": 1 - 2 * a, "price": 2 * k["prank"] - 1, "both": (1 - 2 * a + 2 * k["prank"] - 1) / 2}[kind]; k["s"], k["x"] = s, np.abs(s)
    i = np.flatnonzero(k["live"] & np.isfinite(k["acc"]) & np.isfinite(s) & (k["x"] >= least)); return O.take(k, i, np.where(s[i] > 0, 1, -1), stop=stop, hold_h=hold, keep=["T", "x", "acc", "prank", "m3d"])


def signals(kind, least, hold=24, stop=1.5, late=0, part="discovery"):
    return pd.concat(lab.pmap(_signal, [(s, part, kind, least, hold, stop, late) for s in PARTS[part][1]], 5), ignore_index=True).sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def _acc_main(sym):
    """Trades of main edition 2.3 with the crowd's rank at the signal candle's close, turned so that +1 = crowd fully against the trade."""
    t = _main((sym, "discovery")); k = O.coin(sym, "discovery", "1h"); t["against"] = (1 - 2 * k["acc"][t.i.to_numpy()]) * t.dir; return t


def _hourly(sym):
    k = O.coin(sym); t0, z = O.rows(sym); x = pd.Series(z["acc"]).ffill(limit=2).to_numpy(); n = len(x); full = (t0 + np.arange(n) * O.GRID) % 3_600_000 == 0; r = np.full(n, np.nan)
    r[full] = pd.Series(x[full]).rolling(720, min_periods=240).rank(pct=True).to_numpy(); a = O.at_close(k["b"], t0, dict(a=r))["a"]; i = np.flatnonzero(k["live"] & np.isfinite(a) & ((a <= .02) | (a >= .98)))
    return O.take(k, i, np.where(a[i] <= .02, 1, -1), stop=3.0, hold_h=24, keep=["T"])


def split(t):
    y = pd.to_datetime(t.t, unit="ms").dt.year; g = lambda m: f"{t.net[m].mean():+.2f} ({m.sum()})"
    return (f"        long {g(t.dir == 1)}, short {g(t.dir == -1)} | with the daily trend {g(t.dir == t['T'])}, mixed {g(t['T'] == 0)}, against {g(t.dir == -t['T'])} | " + " ".join(f"{k}: {v:+.2f}" for k, v in t.net.groupby(y).mean().items())
            + f" | coins + {int((t.groupby('sym').net.mean() > 0).sum())}/{t.sym.nunique()} | best 5 weeks {O.five_weeks(t)[0]:.0%}, without them {O.five_weeks(t)[1]:+.3f}")


if __name__ == "__main__":
    if sys.argv[1:] == ["main"]:
        d = pd.concat(lab.pmap(_acc_main, lab.MAJORS, 5), ignore_index=True); d = d[np.isfinite(d.against)].reset_index(drop=True); O.show("oi yardstick", "main 2.3, rows with a crowd reading", d, note=sides(d))
        for lv in (0, .6): t, y = d[d.against > lv], d[d.against <= lv]; O.show("oi 6 crowd", f"main 2.3, crowd against the trade > {lv}", t, y, dict(level=lv), note=sides(t)); print("        by setup " + ", ".join(f"{q}: {g.net.mean():+.2f} ({len(g)})" for q, g in t.groupby("setup")) + " | the rest " + ", ".join(f"{q}: {g.net.mean():+.2f} ({len(g)})" for q, g in y.groupby("setup")) + " | by year " + " ".join(f"{k}: {a:+.2f}/{b:+.2f}" for k, a, b in ((k, t.net[pd.to_datetime(t.t, unit='ms').dt.year == k].mean(), y.net[pd.to_datetime(y.t, unit='ms').dt.year == k].mean()) for k in range(2020, 2025))))
        raise SystemExit
    if sys.argv[1:] == ["hourly"]:
        t = O.single(pd.concat(lab.pmap(_hourly, lab.MAJORS, 5), ignore_index=True).sort_values(["sym", "i"], kind="stable")); y, L = cut(signals("price", .7, 24, 3.0), len(t)); O.show("oi 6 crowd", "crowd 2%, 24h, stop 3, 720 hourly values", t, y, dict(kind="crowd", level=.96, hourly=True)); print(split(t)); raise SystemExit
    if sys.argv[1:] == ["more"]:
        P = {h: signals("price", .7, h, 3.0) for h in (12, 48)}
        for h in (12, 48): t = O.single(signals("crowd", .96, h, 3.0)); y, L = cut(P[h], len(t)); O.show("oi 6 crowd", f"crowd 2% each side, {h}h, stop 3", t, y, dict(kind="crowd", level=.96, hold=h, stop=3.0)); print(split(t))
        d = signals("crowd", .96, 24, 3.0); t = O.single(d[d.dir != -d["T"]]); P = signals("price", .7, 24, 3.0); y, L = cut(P[P.dir != -P["T"]].reset_index(drop=True), len(t)); O.show("oi 6 crowd", "crowd 2%, 24h, stop 3, not against the daily trend", t, y, dict(kind="crowd", level=.96, trend="not against")); print(split(t))
        raise SystemExit
    for hold, stop in ((24, 1.5), (24, 3.0)):
        r = pd.concat([O.random_entries("discovery", s, hold_h=hold, stop=stop, draws=3) for s in (1, -1)]); print(f"--- out after {hold} hours, stop {stop} ATR; random entries both sides {r.net.mean():+.3f}")
        P = signals("price", .7, hold, stop)
        for lv in (.98, .96, .9): t = O.single(signals("crowd", lv, hold, stop)); y, L = cut(P, len(t)); O.show("oi 6 crowd", f"crowd {50 * (1 - lv):.0f}% each side, {hold}h, stop {stop}", t, y, dict(kind="crowd", level=lv, hold=hold, stop=stop), note=f"price {L:.3f}, random diff t {O.versus(t, r)['t']:+.1f}"); print(split(t))
        n = len(O.single(signals("crowd", .96, hold, stop))); b, L = cut(signals("both", .6, hold, stop), n); y, l = cut(P, n); O.show("oi 6 crowd", f"crowd and price together, {hold}h, stop {stop}", b, y, dict(kind="both", level=round(L, 3), hold=hold, stop=stop), note=f"level {L:.3f}, random diff t {O.versus(b, r)['t']:+.1f}"); print(split(b))
    for late in (12,): t = O.single(signals("crowd", .96, 24, 3.0, late)); y, L = cut(P, len(t)); O.show("oi 6 crowd", f"crowd 2% each side, 24h, stop 3, read {5 * late} min late", t, y, dict(kind="crowd", level=.96, late=late), note=""); print(split(t))
