"""Regime study, part 1: the base signal sets every filter is tested on. Discovery data only.

    python experiments/regime_base.py     builds one table per set: every signal, its result when traded on its own, and
                                           the regime readings known at the signal candle. The tables go to the system's
                                           temporary folder, or to the folder named in REGIME_DIR

All sets share the same exits, so only the entries differ: stop 3 ATR from the reference price, stop trails 5 ATR behind
the best price from the first candle on, no target, no time limit.
  BO1h, BO15m   first close beyond the highest high / lowest low of the 120 candles before it (the close before was not
                beyond its own level yet), 4-hour trend fully agrees
  V1_1h, V1_15m every v1 setup (A, B, C, D, any score) whose direction agrees fully with the 4-hour trend
  V1_5m         the same on 5m, but stop and trail are measured in ATRs of the 1-hour chart (5m ATRs are eaten by costs)
  EMA1h         EMA 21 crosses EMA 50 on 1h, no trend condition
Readings that have a direction (trend, momentum, place in the range) are turned so that + means "in favour of the trade".
"""
import os, sys, tempfile
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, feats

OUT = os.environ.get("REGIME_DIR", os.path.join(tempfile.gettempdir(), "regime_tables"))
X = lab.Exits(tp1R=0, f1=0, tp2R=0, max_bars=0, trailR=0, trail_atr=5)
SETS = {"BO1h": "1h", "BO15m": "15m", "V1_1h": "1h", "V1_15m": "15m", "V1_5m": "5m", "EMA1h": "1h"}
PLAIN = ["atr_pct", "atr_rank", "atr_fast_slow", "bbw_rank", "adx", "eff", "hour_utc", "ny_min", "dow", "btc_atr_rank"]
SIGNED = ["slope50_4h", "tr_4h", "tr_1d", "mom_7d", "mom_30d", "btc_tr_4h", "btc_tr_1d", "btc_mom_1d", "btc_mom_7d"]


def signals(kind, b, d, stop=3.0):
    c, a, tr = b["c"], d["atr"].to_numpy(float), d["tr_4h"].to_numpy(float)
    if kind.startswith("BO"):
        hh, ll, c1 = lab.shift(lab.highest(b["h"], 120), 1), lab.shift(lab.lowest(b["l"], 120), 1), lab.shift(c, 1)
        up, dn = (c > hh) & (c1 <= lab.shift(hh, 1)), (c < ll) & (c1 >= lab.shift(ll, 1))
        i = np.flatnonzero((up & (tr > .9)) | (dn & (tr < -.9)))
        return pd.DataFrame(dict(i=i, dir=np.where(up[i], 1, -1), sl=c[i] - np.where(up[i], 1, -1) * stop * a[i]))
    if kind.startswith("EMA"):
        s = np.sign(d["ema21"].to_numpy() - d["ema50"].to_numpy())
        i = np.flatnonzero((s != lab.shift(s, 1)) & (s != 0)); i = i[i > 0]
        return pd.DataFrame(dict(i=i, dir=s[i].astype(int), sl=c[i] - s[i] * stop * a[i]))
    ev = pd.read_parquet(os.path.join(lab.CACHE, f"v1_discovery_{b['tf']}.parquet"), columns=["i", "dir", "trig", "px", "ref", "exp"],
                         filters=[("sym", "==", b["sym"])])
    ev = ev[tr[ev.i] * ev.dir > .9].copy()
    a = d["atr_1h"].to_numpy(float) if b["tf"] == "5m" else a
    ev["sl"] = ev.ref - ev.dir * stop * a[ev.i]
    return ev.drop(columns="ref").sort_values("i", kind="stable")


def attach(ev, d):
    """Regime readings at the signal candle; directional ones multiplied by the trade direction."""
    j, s = ev.i.to_numpy(), ev.dir.to_numpy()
    for k in PLAIN:
        ev[k] = d[k].to_numpy()[j]
    for k in SIGNED:
        ev[k] = d[k].to_numpy()[j] * s
    r = d["rngpos_30d"].to_numpy()[j]
    ev["rngpos_30d"] = np.where(s == 1, r, 1 - r)
    return ev


def job(j):
    kind, sym = j
    tf = SETS[kind]
    b = lab.bars(sym, tf)
    d = feats.load(sym, tf, columns=list(dict.fromkeys(["t", "atr", "ema21", "ema50", "rngpos_30d"] + (["atr_1h"] if tf == "5m" else []) + PLAIN + SIGNED)))
    assert (d["t"].to_numpy() == b["t"]).all()
    lo = max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START)))
    ev = signals(kind, b, d); ev = ev[ev.i >= lo].reset_index(drop=True)
    tr = lab.simulate(b, attach(ev, d), X, d["atr_1h"].to_numpy(float) if tf == "5m" else None)
    return tr.drop(columns=["tp1hit", "sl"])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for kind in SETS:
        tr = pd.concat(lab.pmap(job, [(kind, s) for s in lab.MAJORS], 2), ignore_index=True)
        tr.to_parquet(os.path.join(OUT, f"{kind}.parquet"))
        o = lab.one_at_a_time(tr)
        want = dict(BO1h=(1499, .149), BO15m=(4174, .0529)).get(kind)          # the calibration run on the first six coins
        if want:
            z = lab.summary(o[o.sym.isin(lab.MAJORS[:6])]); assert z["n"] == want[0] and abs(z["net"] - want[1]) < .0005, z
        lab.trial("regime", f"base {kind}", o, dict(stop=3, trail=5, atr="1h" if kind == "V1_5m" else "chart", signals=len(tr)))
