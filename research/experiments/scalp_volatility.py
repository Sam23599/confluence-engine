"""Scalping, first question: does short-term trading pay when volatility is high enough to cover the costs?
Signals on 5m and 15m, split by how large a normal candle is (ATR in % of price). Discovery data only."""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, feats

COLS = ["atr_pct", "atr_rank", "atr_fast_slow", "tr_4h", "tr_1h", "tr_1d", "vol_ratio", "range_atr", "body", "rsi2", "d_ema21", "prev_hh_20", "prev_ll_20",
        "prev_hh_1d", "prev_ll_1d", "atr", "hour_utc", "mom_1h", "mom_4h", "bbp", "btc_tr_4h"]


def job(j):
    sym, tf = j
    b, d = lab.bars(sym, tf), feats.load(sym, tf, columns=COLS)
    c, a = b["c"], d.atr.values.astype(float)
    ok = (b["t"] >= lab.START) & (np.arange(len(c)) >= lab.WARMUP[tf]) & np.isfinite(a)
    out = []
    sigs = {
        "burst": (d.range_atr.values > 2) & (np.abs(d.body.values) > 0.6) & (d.vol_ratio.values > 2),     # strong candle, follow it
        "break20": (c > d.prev_hh_20.values) | (c < d.prev_ll_20.values),
        "break1d": (c > d.prev_hh_1d.values) | (c < d.prev_ll_1d.values),
        "snap": (np.abs(d.bbp.values) > 1.25) & (d.vol_ratio.values > 2),                                     # stretched, fade it
    }
    for nm, m in sigs.items():
        s = np.sign(b["c"] - b["o"]) if nm == "burst" else np.where(c > (d.prev_hh_20 if nm == "break20" else d.prev_hh_1d).values, 1, -1) if nm != "snap" else -np.sign(d.bbp.values)
        m = m & ok & (s != 0)
        m &= ~np.concatenate([[False], m[:-1]])                                                        # first candle of a run
        i = np.flatnonzero(m)
        for k in (1.5, 3.0):
            ev = pd.DataFrame(dict(i=i, dir=s[i].astype(int), sl=c[i] - s[i] * k * a[i], sig=nm, k=k, atr_pct=d.atr_pct.values[i], tr4=d.tr_4h.values[i] * s[i]))
            for xn, x in (("1R/2R 24c", lab.Exits(1.0, .5, 2.0, 24)), ("trail4 96c", lab.Exits(0, 0, 0, 96, trailR=0, trail_atr=4))):
                t = lab.simulate(b, ev, x, a); t["exit"] = xn
                out.append(t[["i", "sym", "tf", "t", "sig", "k", "exit", "atr_pct", "tr4", "dir", "gross", "net", "filled", "why", "exit_i", "hold_h", "riskpct"]])
    return pd.concat(out)


if __name__ == "__main__":
    for tf in ("5m", "15m"):
        d = pd.concat(lab.pmap(job, [(s, tf) for s in lab.MAJORS], 3))
        edges = [0, .2, .35, .6, 1.0, 99] if tf == "5m" else [0, .35, .6, 1.0, 1.6, 99]
        d["vol"] = pd.cut(d.atr_pct, edges)
        print("\n#####", tf, " net R (gross R, n) by ATR as % of price; both directions, every signal")
        for (sg, k, xn), g in d.groupby(["sig", "k", "exit"]):
            r = []
            for v, q in g.groupby("vol", observed=True):
                s = lab.trial("scalp-vol", f"{tf} {sg} stop{k} {xn} atr%{v}", lab.one_at_a_time(q), quiet=True)
                r.append(f"{v}: {s.get('net', 0):+.3f} ({s.get('gross', 0):+.3f}, {s['n']}, t={s.get('t', 0):+.1f})")
            print(f"{sg:8s} stop {k} {xn:11s}", " | ".join(r), flush=True)
