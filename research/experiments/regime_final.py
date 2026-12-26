"""Regime study, part 4: what the 30-day range condition can and cannot do. Discovery data only.

    python experiments/regime_final.py        needs the tables from regime_base.py

The range condition below is the daily-candle version (last 30 finished UTC days plus today so far), because that is what
a TradingView script would use on every chart. Questions:
  1 does "Bitcoin's 4-hour trend agrees" add anything once the range condition is on? (nine other coins)
  2 does the range condition rescue v1 with v1's own exits (tight stop, half at 2R, rest at the liquidity target)?
  3 can the rule be simplified: no 4-hour trend condition, no entry trigger, the same 1-hour ATR stop on every chart?
  4 for the finalists: years, long and short, coins, month-by-month error bars, worst losing stretch, dependence on few trades
"""
import os, sys
from dataclasses import replace
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, feats
import regime_base as RB
import regime_screen as RS
from regime_plateau import place_daily

MONTH = lambda t: pd.to_datetime(t, unit="ms").dt.strftime("%Y-%m")


def rule(j):
    """trigger: any | break (first close beyond the 120-candle extreme). atr: chart | 1h. trend: need the full 4-hour trend.
    thr: place in the range. Optional: stop and trailing distance in ATRs."""
    sym, tf, trigger, atr, trend, thr, stop, trail = (*j, 3, 5)[:8] if len(j) == 6 else j
    b = lab.bars(sym, tf); d = feats.load(sym, tf, columns=["tr_4h", "atr"] + (["atr_1h"] if atr == "1h" and tf != "1h" else []))
    a = d["atr_1h" if atr == "1h" and tf != "1h" else "atr"].to_numpy(float); tr = d.tr_4h.to_numpy(float); p = place_daily(b, 30); c = b["c"]
    up, dn = p > thr, p < 1 - thr
    if trend:
        up, dn = up & (tr > .9), dn & (tr < -.9)
    if trigger == "break":
        hh, ll, c1 = lab.shift(lab.highest(b["h"], 120), 1), lab.shift(lab.lowest(b["l"], 120), 1), lab.shift(c, 1)
        up, dn = up & (c > hh) & (c1 <= lab.shift(hh, 1)), dn & (c < ll) & (c1 >= lab.shift(ll, 1))
    lo = max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START)))
    i = np.flatnonzero(up | dn); i = i[i >= lo]; s = np.where(up[i], 1, -1)
    return lab.one_at_a_time(lab.simulate(b, pd.DataFrame(dict(i=i, dir=s, sl=c[i] - s * stop * a[i])), replace(RB.X, trail_atr=trail), a))


def v1_own_exits(j):
    sym, tf = j
    b = lab.bars(sym, tf); tr = feats.load(sym, tf, columns=["tr_4h"]).tr_4h.to_numpy(float); p = place_daily(b, 30)
    e = pd.read_parquet(os.path.join(lab.CACHE, f"v1_discovery_{tf}.parquet"), filters=[("sym", "==", sym)],
                        columns=["i", "t", "dir", "px", "ref", "sl", "exp", "tp2R", "riskATR"])
    e = e[(e.t >= lab.START) & e.riskATR.between(.4, 3) & (tr[e.i] * e.dir > .9)].drop(columns="t")
    t = lab.simulate(b, e, lab.Exits()); t = t[lab.COST / t.riskpct <= .35]
    q = np.where(t.dir == 1, p[t.i], 1 - p[t.i])
    return lab.one_at_a_time(t), lab.one_at_a_time(t[q > .9])


def halves(o):
    o = o[o.filled & (o.why != "END")]
    return f"{o.net[o.t < RS.MID].mean():+.3f} / {o.net[o.t >= RS.MID].mean():+.3f}"


def report(name, o):
    o = o[o.filled & (o.why != "END")].copy(); s = lab.summary(o); o["m"] = MONTH(o.t)
    g = o.groupby("m").net.agg(["sum", "size"]); e = g["sum"] - o.net.mean() * g["size"]; tm = o.net.mean() / (np.sqrt((e ** 2).sum()) / len(o))
    dd = lambda x: float((x.cumsum().cummax().clip(lower=0) - x.cumsum()).max())
    by = o.groupby("sym").net.agg(["mean", "sum", "size"]); eq = o.sort_values("t")
    top = o.net.sort_values(ascending=False)
    print(f"\n##### {name}\n{lab.line(s)}\n  halves {halves(o)}   t with whole months resampled {tm:+.1f}   median stop {100 * o.riskpct.median():.2f}% of price   cost {s['cost']:.3f} R")
    print("  years", s["by_year"], "  long", f"{o.net[o.dir == 1].mean():+.3f} (n={int((o.dir == 1).sum())})", " short", f"{o.net[o.dir == -1].mean():+.3f} (n={int((o.dir == -1).sum())})")
    for nm, d_ in (("long", 1), ("short", -1)):
        z = o[o.dir == d_]; print(f"  {nm}: halves {halves(z)}   years", {int(k): round(float(v), 2) for k, v in z.groupby(pd.to_datetime(z.t, unit='ms').dt.year).net.mean().items()})
    print("  coins", {k[:-4]: f"{r['mean']:+.2f}" for k, r in by.iterrows()})
    print(f"  worst losing stretch: one coin median {np.median([dd(x.net) for _, x in o.groupby('sym')]):.0f} R, all coins together {dd(eq.net):.0f} R against a total of {o.net.sum():.0f} R;"
          f" without the best 1% of trades net {top.iloc[max(len(top) // 100, 1):].mean():+.3f}, without the best 5 weeks {drop_weeks(o, 5):+.3f}")


def drop_weeks(o, k):
    w = o.t // lab.WEEK; best = o.groupby(w).net.sum().sort_values(ascending=False).index[:k]
    return o.net[~w.isin(best)].mean()


def run(name, args):
    o = pd.concat(lab.pmap(rule, [(s, *args) for s in lab.MAJORS], 2))
    lab.trial("regime", name, o, dict(zip(("tf", "trigger", "atr", "trend", "place", "stop", "trail"), args)), quiet=True)
    return o


if __name__ == "__main__":
    print("1. Bitcoin's 4-hour trend on top of the range condition (nine other coins)")
    for nm in ("BO1h", "BO15m", "V1_1h", "V1_15m", "V1_5m"):
        d = RS.load(nm, True); d = d[d.rngpos_30d > .9]; a, f = lab.one_at_a_time(d), lab.one_at_a_time(d[d.btc_tr_4h > 0])
        s = lab.trial("regime", f"{nm} | range place + BTC 4h trend agrees", f, dict(set=nm, place=.9, btc=1), quiet=True)
        print(f"  {nm:7s} without {lab.summary(a)['net']:+.3f} ({halves(a)})  with {s['net']:+.3f} ({halves(f)})  kept {len(f) / len(a):.0%}  {lab.diff(f, a)}")
    print("\n2. v1 with its own exits, 4-hour trend agrees")
    for tf in ("1h", "15m", "5m"):
        r = lab.pmap(v1_own_exits, [(s, tf) for s in lab.MAJORS], 2)
        for nm, k in ((f"v1 own exits {tf} trend4h", 0), (f"v1 own exits {tf} trend4h | range place", 1)):
            o = pd.concat([x[k] for x in r]); lab.trial("regime", nm, o, dict(tf=tf, exits="v1", place=.9 * k)); print("     halves", halves(o))
    print("\n3 and 4. The rule itself, daily-candle range")
    for name, args in {
        "1h any candle, trend + range":                       ("1h", "any", "1h", True, .9),
        "1h any candle, range only (no 4h trend)":            ("1h", "any", "1h", False, .9),
        "15m any candle, trend + range, 1h ATR":              ("15m", "any", "1h", True, .9),
        "5m any candle, trend + range, 1h ATR":               ("5m", "any", "1h", True, .9),
        "15m break120, trend + range, 15m ATR":               ("15m", "break", "chart", True, .9),
        "5m break120, trend + range, 1h ATR":                 ("5m", "break", "1h", True, .9),
        "1h break120, trend + range":                         ("1h", "break", "1h", True, .9),
    }.items():
        report(name, run(name, args))
