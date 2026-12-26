"""First look for questions 1, 2, 3 and 6: does a reading say anything about the trade once the size of the move is known?   python -m experiments.oi_regress

Three groups of closes (discovery): buys after a fall of 0.75 daily ATRs or more in a daily up or mixed trend; the same in a full downtrend; shorts after a rise of
0.75 or more in any trend. For each group the result in R (stop 1.5 x 1h ATR, 4 hours) is explained by the size of the move (bent at 1.25 and 2), the trend, and one reading.
Second column of t: with the size of the last hour's move and the 1h ATR in % as well, so that only what price does not already show is left.
Every coin and 4-hour block weighs the same, errors by week. `10 to 90%` = change of the result in R when the reading goes from its 10% to its 90% point.
Each line is one variant (family "oi regression")."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from experiments import oi_core as O

READINGS = ["z1h", "z4h", "d1h", "d4h", "z15m", "z24h", "acc", "topv", "tak1h"]
CLIP = {"z1h": 20, "z4h": 20, "z15m": 20, "z24h": 15, "d1h": 15, "d4h": 25}


def fit(d, name, side):
    for r in READINGS:
        q = d[np.isfinite(d[r])].copy(); q["s"], q["s1"], q["s2"], q["mix"], q["dn"] = np.minimum(q["size"], 4), np.clip(q["size"] - 1.25, 0, 3), np.clip(q["size"] - 2, 0, 2), (q["T"] == 0) * 1.0, (q["T"] == -1) * 1.0
        q["x"] = np.clip(q[r], -CLIP.get(r, 9), CLIP.get(r, 9)); q["last"] = np.clip(side * q.fall1, -1, 3); q["hot"] = np.minimum(q.atrpct, 5)
        trend = [c for c in ("mix", "dn") if 0 < q[c].mean() < 1]; b, t = O.ols(q, ["x", "s", "s1", "s2"] + trend); b2, t2 = O.ols(q, ["x", "s", "s1", "s2"] + trend + ["last", "hot"]); lo, hi = np.percentile(q.x, [10, 90])
        s = O.single(q); lab.trial("oi regression", f"{name} | {r}", s, dict(slope=b[0], t=t[0], slope_price=b2[0], t_price=t2[0], lo=lo, hi=hi, rows=len(q)), quiet=True)
        print(f"{name:34s} {r:6s} rows {len(q):6d} trades {len(s):5d} weeks {s.t.floordiv(lab.WEEK).nunique():3d} | 10 to 90%: {lo:+7.2f} to {hi:+7.2f} -> {b[0] * (hi - lo):+.3f} R, t {t[0]:+.1f} | with last hour and ATR {b2[0] * (hi - lo):+.3f} R, t {t2[0]:+.1f}", flush=True)
    print()


if __name__ == "__main__":
    f, r = O.falls(side=1, least=.75), O.falls(side=-1, least=.75)
    fit(f[f["T"] >= 0], "buy after a fall, up or mixed", 1); fit(f[f["T"] == -1], "buy after a fall, downtrend", 1); fit(r, "short after a rise, any trend", -1)
