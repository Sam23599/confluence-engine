"""Main edition, the recommended rules in the layout evaluate.run expects (signals, exits, atr series, leave), for 1h candles.

    python experiments/combine_final.py            results on discovery data through lab.simulate, next to the simulator of this family
    python experiments/combine_final.py slices     halves, sides, years, coins and the yardstick, all from the bench's one-at-a-time list
    python experiments/combine_final.py check      signals, stops and exits must not change when later candles are cut off
    evaluate.run("name", main_rule, "1h", mode="switch")          the same function on any other part of the data

mode "switch"   trend score (candidates.score8) at +30 or above: buy; at -30 or below: sell short
mode "select"   buy only when the 20-day breakout or the deep pullback fires (mirror for shorts)
Both            fill at the next open; stop 5 x ATR14 of the 1h candles from the signal candle's close, never moved; a long is closed
                at the next open once the score is below -30, a short once it is above +30; signals during a trade are ignored
steady          tp1R=0.75, f1=0.5: half the position is closed at 0.75 R (3.75 ATR), nothing else changes
lab.one_at_a_time cannot close and reverse on the same open, so it takes a few trades less than a chart script would.
"""
from __future__ import annotations
import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab
import candidates as C


def main_rule(b, btc, mode="switch", stop=5.0, level=30.0, tp1R=0.0, f1=0.0, side="both"):
    c = b["c"]; A = lab.atr(b["h"], b["l"], c); S = C.score8(b, btc)
    if mode == "switch":
        up, dn = S >= level, S <= -level
    else:
        hh, ll = lab.shift(lab.highest(b["h"], 480), 1), lab.shift(lab.lowest(b["l"], 480), 1)
        three = lambda x: (np.sign(x["c"] - lab.ema(x["c"], 50)) + np.sign(lab.ema(x["c"], 20) - lab.ema(x["c"], 50)) + np.sign(x["c"] - lab.ema(x["c"], 200))) / 3
        D, Q, E = C.ind(b, "1d", three), C.ind(b, "4h", three), lab.ema(c, 200)
        c1, E1 = lab.shift(c, 1), lab.shift(E, 1)
        with np.errstate(invalid="ignore"):
            up = (c > hh) | ((D > .9) & (Q < -.3) & (c > E) & (c1 <= E1))
            dn = (c < ll) | ((D < -.9) & (Q > .3) & (c < E) & (c1 >= E1))
        up, dn = up & ~dn, dn & ~up
    if side != "both": up, dn = up & (side == "long"), dn & (side == "short")
    leave = np.where(S < -level, 1, np.where(S > level, -1, 0)).astype(np.int8)
    i = np.flatnonzero(up | dn); d = np.where(up[i], 1, -1)
    return C.frame(i, d, c, stop * A), lab.Exits(tp1R=tp1R, f1=f1, tp2R=0, max_bars=0), A, leave


def slices():
    """Every number quoted for the finalists, from evaluate.trades (lab.simulate and lab.one_at_a_time), nothing registered."""
    import evaluate
    from combine_core import MID, matched, ok
    g = lambda x: f"{x.net.mean():+.3f}" if len(x) else "none"; w = lambda x: f"{100 * (x.net > 0).mean():.1f}"
    for nm, kw in (("SWITCH", dict(mode="switch")), ("SWITCH steady", dict(mode="switch", tp1R=.75, f1=.5)), ("SELECT", dict(mode="select")), ("SELECT steady", dict(mode="select", tp1R=.75, f1=.5))):
        T = evaluate.trades(main_rule, "1h", "discovery", workers=2, **kw); o = ok(T[T.filled]); y = pd.to_datetime(o.t, unit="ms").dt.year; wk = o.t // lab.WEEK
        top = o.groupby(wk).net.sum().sort_values(ascending=False).index[:5]; a, z, L, S = o[o.t < MID], o[o.t >= MID], o[o.dir == 1], o[o.dir == -1]
        print(f"\n{nm}\n  {lab.line(lab.summary(T))}\n  halves {g(a)} / {g(z)}  long {g(L)} ({len(L)}; {g(L[L.t < MID])} / {g(L[L.t >= MID])})  short {g(S)} ({len(S)}; {g(S[S.t < MID])} / {g(S[S.t >= MID])}), short alone t {lab.summary(S, boot=0)['t']:+.1f}")
        print(f"  years {lab.summary(T, boot=0)['by_year']}  without the best 5 weeks {g(o[~wk.isin(top)])}  coins { {k[:-4]: round(v, 2) for k, v in o.groupby('sym').net.mean().items()} }")
        print(f"  win rate: all {w(o)}, halves {w(a)} / {w(z)}, years { {int(k): w(v) for k, v in o.groupby(y)} }, coins { {k[:-4]: w(v) for k, v in o.groupby('sym')} }")
        p = dict(stop=5, trail=0, leave=30, tp1=kw.get("tp1R", 0), f1=kw.get("f1", 0), flip_now=0); Y, r, _ = matched(len(o), 20, **p)
        print(f"  random entries with the 4h trend, same exits: n={Y.n.mean():.0f} win {Y.win.mean():.1f} net {Y.net.mean():+.3f} PF {Y.pf.mean():.2f} long {Y.long.mean():+.2f} short {Y.short.mean():+.2f} | gap all {lab.diff(o, r)} | 2020-22 {lab.diff(a, r[r.t < MID])} | 2023-24 {lab.diff(z, r[r.t >= MID])}")


def check(coins=("ETHUSDT", "SOLUSDT", "BTCUSDT"), cuts=120):
    """Cut both coins' candles off at candle k, rebuild every reading, and compare what the rule says at k with the full history."""
    bad = seen = signals = 0; rng = np.random.default_rng(5); btc = lab.bars("BTCUSDT", "1h"); part = lambda b, k: {q: (x[:k] if isinstance(x, np.ndarray) else x) for q, x in b.items()}
    for sym in coins:
        b = lab.bars(sym, "1h"); n = len(b["c"])
        for mode in ("switch", "select"):
            ev, _, A, lv = main_rule(b, btc, mode); full = dict(zip(ev.i, zip(ev.dir, ev.sl))); hits = ev.i.to_numpy(); hits = hits[hits > n // 4]
            for k in np.concatenate([rng.choice(hits, cuts // 2, replace=False), rng.integers(n // 4, n - 1, cuts // 2)]):
                c = part(b, k + 1); e, _, a, l = main_rule(c, part(btc, np.searchsorted(btc["t"], b["t"][k], side="right")), mode)
                now = dict(zip(e.i, zip(e.dir, e.sl))).get(k); was = full.get(k); seen += 1; signals += was is not None
                same = (now is None) == (was is None) and (now is None or (now[0] == was[0] and abs(now[1] / was[1] - 1) < 1e-9)) and l[k] == lv[k] and abs(a[k] / A[k] - 1) < 1e-9
                bad += not same
    print(f"{seen} candles compared ({signals} with a signal), answers that changed: {bad}")


if __name__ == "__main__":
    if sys.argv[1:] == ["slices"]:
        slices(); sys.exit()
    if sys.argv[1:] == ["check"]:
        check(); sys.exit()
    import evaluate
    from combine_core import run, show, ok, coin_years, matched
    X = dict(stop=5, trail=0, leave=30)
    for nm, kw, m in (("SWITCH", dict(mode="switch"), ["SCORE"]), ("SWITCH steady", dict(mode="switch", tp1R=.75, f1=.5), ["SCORE"]),
                      ("SELECT", dict(mode="select"), ["BO20", "DEEP"]), ("SELECT steady", dict(mode="select", tp1R=.75, f1=.5), ["BO20", "DEEP"])):
        p = dict(X, tp1=kw.get("tp1R", 0), f1=kw.get("f1", 0)); T = evaluate.trades(main_rule, "1h", "discovery", workers=2, **kw)
        q = run(m, **p, flip_now=0); r = run(m, **p); a, z = ok(T[T.filled]).sort_values(["sym", "i"]), ok(q[0]).sort_values(["sym", "i"])      # a signal on the very last candle is never filled
        same = len(a) == len(z) and (a.i.to_numpy() == z.i.to_numpy()).all() and np.abs(a.net.to_numpy() - z.net.to_numpy()).max() < 1e-9
        print(f"\n{nm}\n  bench          {lab.line(lab.summary(T))}\n  same trades as this family's simulator without same-open reversal: {same}")
        s = show(nm + " with reversal", *r, log=False); s_ = lab.summary(r[0]); o = ok(r[0])
        print(f"  range [{s_['lo']:+.3f},{s_['hi']:+.3f}] gross {s_['gross']:+.3f} by year {s_['by_year']}; fall per coin median {s['fall_coin']:.0f} worst {s['fall_worst']:.0f} R; per year in the market {s['R_year'] / s['time_in']:.0f} R; exits {o.why.value_counts(normalize=True).round(2).to_dict()}")
        Y, _, _ = matched(len(o), 10, **p); print(f"  random entries with the 4h trend, same exits: in the market {100 * Y.time_in.mean():.0f}%, per year in the market {(Y.R_year / Y.time_in).mean():.0f} R, win {Y.win.mean():.1f}%, fall per coin {Y.fall_coin.mean():.0f} R")
