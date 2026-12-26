"""How much does price move in the trade's direction after a v1 setup, without any stop or target? Hundredths of a percent
of price (the round trip costs 14), minus what every other candle of the same coin, half and trend state gives that side.

    python smartmoney_drift.py [15m 5m 1h]
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab, feats, load
from smartmoney_detail import Y23

FAM = "smartmoney"
HOURS = (1, 4, 12, 24, 48, 96)


def study(job):
    sym, tf = job
    b, f = lab.bars(sym, tf), feats.load(sym, tf, columns=["tr_4h", "btc_tr_4h", "atr_1h"])
    n, h = len(b["c"]), 3_600_000 // b["step"]
    e = load(tf, ["sym", "i", "t", "dir", "trig", "entry_as", "riskATR"])
    e = e[(e.sym == sym) & (e.entry_as != "v1") | (e.sym == sym) & (e.trig != "A")]      # A counted at its signal, not at its limit
    e = e[(e.riskATR >= .4) & (e.riskATR <= 3)].reset_index(drop=True)
    lo = max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START)))
    s = np.where((f.tr_4h > .9) & (f.btc_tr_4h > .9), 1, np.where((f.tr_4h < -.9) & (f.btc_tr_4h < -.9), -1, 0))
    half = (b["t"] >= Y23).astype(int)
    op = np.append(b["o"][1:], np.nan)                                                  # fill at the next open
    for hr in HOURS:
        x = np.full(n, np.nan)
        x[:n - hr * h] = 1e4 * (b["c"][hr * h:] / op[:n - hr * h] - 1)
        base = {(d, z, t2): np.nanmean(d * x[lo:][(half[lo:] == z) & ((s[lo:] == d) if t2 else True)]) for d in (1, -1) for z in (0, 1) for t2 in (0, 1)}
        i, d = e.i.to_numpy(), e.dir.to_numpy()
        e[f"raw{hr}"] = d * x[i]
        e[f"all{hr}"] = d * x[i] - np.array([base[(q, half[k], 0)] for q, k in zip(d, i)])
        e[f"t2{hr}"] = d * x[i] - np.array([base[(q, half[k], 1)] for q, k in zip(d, i)])
    e["with"] = s[e.i.to_numpy()] == e.dir.to_numpy()
    ev = e[["i", "dir", "trig", "with"]].copy()
    ev["sl"] = b["c"][e.i] - e.dir * 10 * f.atr_1h.to_numpy(float)[e.i]                   # a stop too far away to matter
    tr = lab.simulate(b, ev, lab.Exits(tp1R=0, tp2R=0, f1=0, max_bars=24 * h))
    return e, tr


def cell(v, t):
    v, t = v[v.notna()], t[v.notna()]
    g = (v - v.mean()).groupby(t // lab.WEEK).sum()
    se = np.sqrt((g ** 2).sum()) / len(v)
    return f"{v.mean():+6.1f} ({v.mean() / se:+.1f})"


if __name__ == "__main__":
    for tf in sys.argv[1:] or ["15m"]:
        out = lab.pmap(study, [(s, tf) for s in lab.MAJORS], 2)
        e, tr = pd.concat([a for a, _ in out]), pd.concat([a for _, a in out])
        print(f"\n=== {tf}: move after the signal minus the benchmark, in 1/100 of a percent (t-value)")
        rows = {}
        for k in "ABCD":
            x = e[e.trig == k]
            if len(x):
                rows[f"{k} all {len(x)}"] = {f"{h}h": cell(x[f"all{h}"], x.t) for h in HOURS}
                y = x[x["with"]]
                rows[f"{k} with trend T2 {len(y)}"] = {f"{h}h": cell(y[f"t2{h}"], y.t) for h in HOURS}
                for z, nm in ((y[y.t < Y23], "   2020-22"), (y[y.t >= Y23], "   2023-24"), (y[y.dir == 1], "   long"), (y[y.dir == -1], "   short")):
                    rows[f"{k} T2{nm}"] = {f"{h}h": cell(z[f"t2{h}"], z.t) for h in HOURS}
        print(pd.DataFrame(rows).T.to_string())
        if tf == "15m":
            for k in "ABCD":
                lab.trial(FAM, f"{tf} setup {k} T2, no stop, out after 24h", lab.one_at_a_time(tr[(tr.trig == k) & tr["with"]]), dict(tf=tf, exit="24h", set=f"{k} T2"))
