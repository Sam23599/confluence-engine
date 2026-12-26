"""Trade only the strongest walk-forward predictions.   python experiments/ceiling_trades.py 1h|15m

Threshold: the q-quantile of |prediction| over all coins in the 365 days before the current month, so nothing from the
future is used. Direction = sign of the prediction. Stop 3 ATR. Two ways out: trail 5 ATR with no target and no time
limit, or simply hold for the horizon that was predicted. One position per coin.
"""
import sys
import numpy as np
import pandas as pd
from ceiling_data import *
from ceiling_ic import load

TRAIL = lab.Exits(tp1R=0, tp2R=0, max_bars=0, trailR=0, trail_atr=5)


def thresholds(Z, col, q):
    """month number -> threshold taken from the 365 days before that month"""
    t = np.concatenate([z["t"] for z in Z.values()]); p = np.abs(np.concatenate([z[col] for z in Z.values()]))
    k = np.isfinite(p); t, p = t[k], p[k]
    out = {}
    for m in pd.date_range("2020-01-01", "2024-12-01", freq="MS"):
        t1 = int(m.timestamp() * 1000)
        out[m.year * 12 + m.month] = np.quantile(p[(t < t1) & (t >= t1 - 365 * 24 * HOUR)], q)
    return out


def signals(z, b, a, col, thr, stop=3.0):
    T = pd.to_datetime(z["t"], unit="ms"); mk = np.asarray(T.year * 12 + T.month)
    lim = np.full(mk.max() + 1, np.inf)
    for k, v in thr.items():
        if k < len(lim):
            lim[k] = v
    p = z[col]
    i = np.flatnonzero((z["t"] >= lab.START) & (np.abs(np.nan_to_num(p)) >= lim[mk]) & np.isfinite(p) & np.isfinite(a))
    d = np.sign(p[i]).astype(int)
    return pd.DataFrame(dict(i=i, dir=d, sl=b["c"][i] - d * stop * a[i], strength=np.abs(p[i]) / lim[mk[i]]))


def sides(tr):
    """net result of longs and shorts, and of the two halves"""
    t = tr[tr.filled & (tr.why != "END")]; y = pd.to_datetime(t.t, unit="ms").dt.year
    return (f"long {t.net[t.dir > 0].mean():+.3f} (n {int((t.dir > 0).sum())}) short {t.net[t.dir < 0].mean():+.3f} (n {int((t.dir < 0).sum())})"
            f" | 2020-22 {t.net[y <= 2022].mean():+.3f}  2023-24 {t.net[y >= 2023].mean():+.3f}")


if __name__ == "__main__":
    tf = sys.argv[1]; Z = load(tf)
    B = {s: lab.bars(s, tf) for s in Z}; A = {s: feats.load(s, tf, columns=["atr"]).atr.to_numpy(float) for s in Z}
    jobs = [(f"trees_{h}", q, e) for h in HORIZONS for q in (.90, .98) for e in ("trail", "hold")] + [(f"ridge_{h}", .90, "trail") for h in HORIZONS]
    for col, q, e in jobs:
        thr = thresholds(Z, col, q)
        x = TRAIL if e == "trail" else lab.Exits(tp1R=0, tp2R=0, max_bars=HORIZONS[col[-2:]] // lab.STEP[tf] - 1)
        tr = lab.one_at_a_time(pd.concat([lab.simulate(B[s], signals(Z[s], B[s], A[s], col, thr), x) for s in Z]))
        r = lab.trial("ceiling", f"{tf} {col} top {100 * (1 - q):.0f}% {e}", tr, dict(tf=tf, col=col, q=q, exit=e, stop=3))
        print("      ", sides(tr), r["by_year"], flush=True)
