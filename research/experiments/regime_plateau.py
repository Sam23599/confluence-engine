"""Regime study, part 3: is "price at the edge of its 30-day range" a broad effect or one lucky cell? Discovery data only.

    python experiments/regime_plateau.py        needs the tables from regime_base.py

Place in the range = (close - lowest low) / (highest high - lowest low), turned so that 1 means the edge in the direction
of the trade. Part one varies the window (14, 30, 60 days) and the threshold (.8, .9, .95), one at a time, and adds a
version built from daily candles the way TradingView can do it on any chart: the last 30 finished UTC days plus today so
far. Part two asks whether the entry signal matters at all: enter with the 4-hour trend on ANY candle when flat, with and
without the range condition, same exits.
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, feats
import regime_base as RB
import regime_screen as RS

DAY = 86_400_000


def place(b, days):
    """0..1 place of the close in the range of the last `days` days of chart candles, this candle included."""
    k = days * DAY // b["step"]
    hh, ll = lab.highest(b["h"], k), lab.lowest(b["l"], k)
    return (b["c"] - ll) / (hh - ll)


def place_daily(b, days):
    """The same from finished UTC days plus today so far (what a script on a chart of any timeframe can compute)."""
    x = lab.resample({k: b[k] for k in ("t", "o", "h", "l", "c", "v", "qv", "n", "tb")}, DAY)
    H, L = lab.shift(lab.highest(x["h"], days), 1), lab.shift(lab.lowest(x["l"], days), 1)
    j = np.searchsorted(x["t"], b["t"] // DAY * DAY)
    hh = np.fmax(H[j], pd.Series(b["h"]).groupby(j).cummax().to_numpy())
    ll = np.fmin(L[j], pd.Series(b["l"]).groupby(j).cummin().to_numpy())
    with np.errstate(invalid="ignore"):
        return np.where(np.isnan(H[j]), np.nan, (b["c"] - ll) / (hh - ll))


CELLS = {"30d >.8": (place, 30, .8), "30d >.95": (place, 30, .95), "14d >.9": (place, 14, .9), "60d >.9": (place, 60, .9),
         "30d daily candles >.9": (place_daily, 30, .9)}


def attach(j):
    sym, tf, sets = j
    b = lab.bars(sym, tf); P = {n: f(b, days) for n, (f, days, _) in CELLS.items()}
    out = []
    for nm in sets:
        d = pd.read_parquet(os.path.join(RB.OUT, nm + ".parquet"), filters=[("sym", "==", sym)], columns=["sym", "i", "dir"])
        for n, p in P.items():
            v = p[d.i.to_numpy()]; d[n] = np.where(d.dir == 1, v, 1 - v)
        d["set"] = nm; out.append(d)
    return pd.concat(out)


def anytime(j):
    """Every candle with a full 4-hour trend is a signal; returns the one-at-a-time trades without and with the range rule."""
    sym, tf = j
    b = lab.bars(sym, tf); own = tf != "5m"
    d = feats.load(sym, tf, columns=["tr_4h", "atr"] + ([] if own else ["atr_1h"]))
    a, tr, p = d["atr" if own else "atr_1h"].to_numpy(float), d.tr_4h.to_numpy(float), place(b, 30)
    lo = max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START)))
    i = np.flatnonzero(np.abs(tr) > .9); i = i[i >= lo]; s = np.sign(tr[i]).astype(int)
    ev = pd.DataFrame(dict(i=i, dir=s, sl=b["c"][i] - s * 3 * a[i])); q = np.where(s == 1, p[i], 1 - p[i])
    t = lab.simulate(b, ev, RB.X, None if own else a)
    return lab.one_at_a_time(t), lab.one_at_a_time(t[q > .9])


if __name__ == "__main__":
    by_tf = {}
    for nm, tf in RB.SETS.items():
        by_tf.setdefault(tf, []).append(nm)
    A = pd.concat(lab.pmap(attach, [(s, tf, v) for tf, v in by_tf.items() for s in lab.MAJORS], 2))
    for nm in ("BO1h", "BO15m", "V1_1h", "V1_15m", "V1_5m"):
        d, a = RS.load(nm), A[A.set == nm].sort_values(["sym", "i"], kind="stable").reset_index(drop=True)
        assert (d.sym == a.sym).all() and (d.i == a.i).all() and (d.dir == a.dir).all()
        print(f"\n{nm}   daily-candle version agrees with the chart version on {100 * ((d.rngpos_30d > .9) == (a['30d daily candles >.9'] > .9)).mean():.1f}% of signals")
        base = lab.one_at_a_time(d); print(f"{'no filter':46s}", lab.line(lab.summary(base)))
        for n, (_, _, thr) in {**CELLS, "30d >.9 (already counted)": (0, 0, .9)}.items():
            k = d.rngpos_30d > thr if n.startswith("30d >.9 ") else a[n] > thr
            o = lab.one_at_a_time(d[k.to_numpy()]); s = lab.summary(o)
            if "counted" not in n:
                lab.trial("regime", f"{nm} | range place {n}", o, dict(cell=n, set=nm), quiet=True)
            H = [o[o.t < RS.MID], o[o.t >= RS.MID]]
            print(f"{n:46s} {lab.line(s)}  halves {H[0].net[H[0].filled].mean():+.3f} {H[1].net[H[1].filled].mean():+.3f}  better than no filter: {lab.diff(o, base)}")
    print("\nAny candle with the 4-hour trend, when flat")
    for tf in ("1h", "15m", "5m"):
        r = lab.pmap(anytime, [(s, tf) for s in lab.MAJORS], 2)
        a, f = pd.concat([x for x, _ in r]), pd.concat([x for _, x in r])
        lab.trial("regime", f"any candle {tf}", a, dict(entry="any", tf=tf))
        lab.trial("regime", f"any candle {tf} | range place 30d >.9", f, dict(entry="any", tf=tf, place=.9))
        print("   halves", *[f"{x.net[(x.t < RS.MID) & (x.why != 'END')].mean():+.3f} {x.net[(x.t >= RS.MID) & (x.why != 'END')].mean():+.3f}" for x in (a, f)], lab.diff(f, a))
