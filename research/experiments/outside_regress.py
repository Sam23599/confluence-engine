"""First look for questions 1 and 4: does a reading say anything about the trade once the size of the move is known?
    python -m experiments.outside_regress up        buys after a fall of 0.75 daily ATRs or more, daily trend up or mixed
    python -m experiments.outside_regress down      the same in a full daily downtrend, and shorts after a rise there
    further words choose readings (Bitcoin's premium and DVOL were ready earlier than the other pairs)

The result in R (stop 1.5 x 1h ATR, 4 hours) of the trades of the plain rule "fall of 0.75 or more", one at a time per coin, is explained by the size of the move (bent at 1.25), the trend,
and one reading. Second t: also with the move of the last hour and the last 15 minutes and the 1h ATR in %, so that only what price does not already show is left. Errors by week.
`10 to 90%` = change of the result in R when the reading goes from its 10% to its 90% point. Each line is one variant.

The first version used all closes and oi_core.ols, which gives every coin and 4-hour block the same weight. That is wrong here: a block with only one close beyond 0.75 is one in which price turned at
once, so these weights know the future (they make small falls look as good as deep ones). Its 15 lines are in the registry as "regression ...", the ones that count as "regression on trades ..."."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from experiments import oi_core as O, outside_core as X

READINGS = ["bp", "mp", "bc4", "mu", "v30", "v90", "v4", "vrp"]
CLIP = {"v4": 25, "v24": 40, "vrp": 2, "v30": 9, "v90": 9}


def ols(d, cols, y="net"):
    """Plain least squares on trades with errors by whole weeks: slopes and their t."""
    M = np.column_stack([np.ones(len(d))] + [d[c].to_numpy(float) for c in cols]); Y = d[y].to_numpy(float); P = np.linalg.pinv(M.T @ M, hermitian=True); b = P @ (M.T @ Y); e = Y - M @ b
    _, inv = np.unique(d.t.to_numpy() // lab.WEEK, return_inverse=True); G = np.zeros((inv.max() + 1, M.shape[1])); np.add.at(G, inv, M * e[:, None]); k = len(G); V = P @ (G.T @ G) @ P * k / max(k - 1, 1); return b[1:], (b / np.sqrt(np.maximum(np.diag(V), 1e-12)))[1:]


def columns(q, r, side):
    q = q.copy(); q["x"] = np.clip(q[r], -CLIP.get(r, 8), CLIP.get(r, 8)); q["s"], q["s1"], q["mix"] = np.minimum(q["size"], 4), np.clip(q["size"] - 1.25, 0, 2.75), (q["T"] == 0) * 1.0
    q["last"], q["l15"], q["hot"] = np.clip(side * q.fall1, -1, 3), np.clip(side * q.fall15, -1, 2), np.minimum(q.atrpct, 5); return q


def fit(d, name, side, reads, fam):
    for r in reads:
        q = columns(O.single(d[np.isfinite(d[r])]), r, side); trend = ["mix"] if 0 < q.mix.mean() < 1 else []; b, t = ols(q, ["x", "s", "s1"] + trend); b2, t2 = ols(q, ["x", "s", "s1"] + trend + ["last", "l15", "hot"]); lo, hi = np.percentile(q.x, [10, 90])
        lab.trial("outside " + fam, f"regression on trades {name} | {r}", q, dict(slope=b[0], t=t[0], slope_price=b2[0], t_price=t2[0], lo=lo, hi=hi), quiet=True)
        print(f"{name:26s} {r:4s} trades {len(q):5d} weeks {q.t.floordiv(lab.WEEK).nunique():3d} | 10 to 90%: {lo:+7.2f} to {hi:+7.2f} -> {b[0] * (hi - lo):+.3f} R, t {t[0]:+.1f} | with the last moves and ATR {b2[0] * (hi - lo):+.3f} R, t {t2[0]:+.1f}", flush=True)
    print()


if __name__ == "__main__":
    only = sys.argv[2:]; pick = lambda x: [r for r in x if not only or r in only]
    if sys.argv[1] == "up":
        f = X.falls(side=1, least=.75); fit(f[f["T"] >= 0], "buy a fall, up or mixed", 1, pick(READINGS), "1 crash")
    else:
        f, r = X.falls(side=1, least=.75), X.falls(side=-1, least=.75); fit(f[f["T"] == -1], "buy a fall, downtrend", 1, pick(READINGS), "4 downtrend"); fit(r[r["T"] == -1], "short a rise, downtrend", -1, pick(["bp", "mp", "v30"]), "4 downtrend")
