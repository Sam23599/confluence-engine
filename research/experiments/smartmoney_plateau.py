"""1h chart, setup A at market with the 4h trend (T1): what happens when each setting is moved, when the gap or the sweep
is left out, when the stop or the trail changes, and when the trade is not also a 120-candle breakout.

    python smartmoney_plateau.py
"""
import os, sys
from dataclasses import replace
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab, feats
from smartmoney_exits import random_table
from smartmoney_table import view
from smartmoney_filters import mask
from smartmoney_detail import show
import engine as E

FAM, TF = "smartmoney", "1h"
P0 = E.Params(useB=False, useC=False, useD=False)
SETUPS = {
    "v1 settings": P0,
    "no gap needed": replace(P0, minGapATR=-99.0),
    "gap .05 ATR": replace(P0, minGapATR=.05),
    "gap .25 ATR": replace(P0, minGapATR=.25),
    "break within 10 candles": replace(P0, shiftWin=10),
    "break within 40 candles": replace(P0, shiftWin=40),
    "swings of 2 candles": replace(P0, swingL=2, swingR=2),
    "swings of 5 candles": replace(P0, swingL=5, swingR=5),
    "sweep closed back in 1 candle": replace(P0, sweepWin=1),
    "sweep closed back in 3 candles": replace(P0, sweepWin=3),
}
EXIT = {"stop 3 trail 5": (3, 5), "stop 2 trail 5": (2, 5), "stop 4 trail 5": (4, 5), "stop 3 trail 3.5": (3, 3.5), "stop 3 trail 7": (3, 7)}


def sim(b, f, e, stop, trail):
    i = e.i.to_numpy()
    e = e.assign(ref=b["c"][i], atr=f.atr.to_numpy(float)[i], tr_4h=f.tr_4h.to_numpy(float)[i], btc_tr_4h=f.btc_tr_4h.to_numpy(float)[i], dow=f.dow.to_numpy()[i])
    risk = np.maximum((e.ref - e.sl) * e.dir, stop * e.atr)
    e["sl"] = e.ref - e.dir * risk
    return lab.simulate(b, e, lab.Exits(tp1R=0, tp2R=0, f1=0, max_bars=0, trailR=0, trail_atr=trail))


def job(sym):
    b, f = lab.bars(sym, TF), feats.load(sym, TF, columns=["atr", "tr_4h", "btc_tr_4h", "dow", "ph15", "pl15"])
    F = E.build_features(lab.frame(b))
    out = {}
    hh, ll = lab.shift(lab.highest(b["h"], 120), 1), lab.shift(lab.lowest(b["l"], 120), 1)
    for nm, p in SETUPS.items():
        e = pd.DataFrame([dict(i=s["i"], dir=s["dir"], sl=s["sl"], sweep=s["sw"]) for s in E.detect(F, p, lab.WARMUP[TF])])
        e = e[b["t"][e.i] >= lab.START]
        e["brk"] = np.where(e.dir == 1, b["c"][e.i] > hh[e.i], b["c"][e.i] < ll[e.i])
        for xn, (st, tr) in EXIT.items() if nm == "v1 settings" else [("stop 3 trail 5", (3, 5))]:
            out[nm, xn] = sim(b, f, e, st, tr)
    # swing break with a gap in the last 5 candles, no sweep needed
    c, c1, o, h, l = b["c"], np.concatenate([[np.nan], b["c"][:-1]]), b["o"], b["h"], b["l"]
    a, ph, pl = f.atr.to_numpy(float), f.ph15.to_numpy(float), f.pl15.to_numpy(float)
    mid_up = np.concatenate([[False], (c > o)[:-1]]); mid_dn = np.concatenate([[False], (c < o)[:-1]])
    gu = (l - lab.shift(h, 2) > .1 * a) & mid_up; gd = (lab.shift(l, 2) - h > .1 * a) & mid_dn
    rec = lambda g: pd.Series(g.astype(float)).rolling(5).max().to_numpy() > 0
    lo = max(lab.WARMUP[TF], int(np.searchsorted(b["t"], lab.START)))
    e = pd.concat([pd.DataFrame(dict(i=np.flatnonzero((c > ph) & (c1 <= ph) & rec(gu)), dir=1)), pd.DataFrame(dict(i=np.flatnonzero((c < pl) & (c1 >= pl) & rec(gd)), dir=-1))])
    e = e[(e.i >= lo) & (e.i < len(c) - 2)].sort_values("i", kind="stable")
    e["sl"], e["brk"], e["sweep"] = c[e.i], False, ""
    out["swing break with a gap, no sweep", "stop 3 trail 5"] = sim(b, f, e, 3, 5)
    return out


if __name__ == "__main__":
    res = lab.pmap(job, lab.MAJORS, 2)
    rnd = pd.concat(lab.pmap(random_table, [(s, TF) for s in lab.MAJORS], 2), ignore_index=True)
    R = view(rnd, "c3_t5c"); R = R[mask(R, 1)]
    T = {k: pd.concat([r[k] for r in res], ignore_index=True) for k in res[0]}
    T = {k: v[mask(v, 1)] for k, v in T.items()}
    base = T["v1 settings", "stop 3 trail 5"]
    for (nm, xn), v in T.items():
        tr = lab.one_at_a_time(v)
        lab.trial(FAM, f"1h A mkt T1: {nm}, {xn}"[:60], tr, dict(tf=TF, setup=nm, exit=xn, filter="T1"))
        show("", tr)
        if xn == "stop 3 trail 5":
            q = [lab.diff(v[v.dir == s], R[R.dir == s]) for s in (1, -1)]
            print("      against random T1 entries: long %+.3f [%+.3f,%+.3f]  short %+.3f [%+.3f,%+.3f]" % tuple(z[k] for z in q for k in ("diff", "lo", "hi")))
    for nm, v in (("also a 120-candle breakout", base[base.brk]), ("not a 120-candle breakout", base[~base.brk])):
        tr = lab.one_at_a_time(v)
        lab.trial(FAM, f"1h A mkt T1: {nm}", tr, dict(tf=TF, split="breakout120"))
        show("", tr)
    base.to_parquet(os.path.join(os.environ.get("SM_TMP", "."), "a_mkt_1h_T1.parquet"))
