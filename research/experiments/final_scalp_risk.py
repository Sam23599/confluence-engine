"""Scalp edition: (1) risk by depth of the fall, (2) skip trades whose stop is so close that costs weigh too much. All development data.
Result per unit of risk = sum(risk x R) / sum(risk); ranges from resampling weeks."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab
from evaluate import PARTS
from experiments.final_extras import job, PART


def stat(t, w):
    wk = t.t.to_numpy() // lab.WEEK; u, k = np.unique(wk, return_inverse=True)
    S, N = np.bincount(k, w * t.net), np.bincount(k, w); m = np.random.default_rng(1).multinomial(len(u), np.full(len(u), 1 / len(u)), 2000)
    b = (m @ S) / np.maximum(m @ N, 1e-9); eq = np.cumsum(S); dd = (np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max()
    return f"{S.sum() / N.sum():+.3f} [{np.percentile(b, 5):+.2f},{np.percentile(b, 95):+.2f}] total/fall {S.sum() / dd:5.1f}"


if __name__ == "__main__":
    for nm in ("s1.2", "s1.2 hold"):
        T = {p: pd.concat(lab.pmap(job, [(nm, s, p) for s in PARTS[p][1]], 4)) for p in PART}
        print(nm)
        for name, f in (("same risk on every trade", lambda t: np.ones(len(t))), ("ordinary falls (<1.6) half risk", lambda t: np.where(t.fall >= 1.6, 1, .5)),
                        ("ordinary falls (<1.5) half risk", lambda t: np.where(t.fall >= 1.5, 1, .5)), ("ordinary falls (<1.75) half risk", lambda t: np.where(t.fall >= 1.75, 1, .5)),
                        ("ordinary falls a third", lambda t: np.where(t.fall >= 1.6, 1, 1 / 3)), ("only falls >= 1.6", lambda t: np.where(t.fall >= 1.6, 1, 0.0))):
            print(f"  {name:34s}| " + " | ".join(stat(T[p], f(T[p])) for p in PART))
        print("  by distance of the stop (% of price): average R (trades)")
        for p in PART:
            g = T[p].groupby(pd.cut(100 * T[p].riskpct, [0, 1, 1.5, 2, 3, 4, 6, 99]), observed=True).net.agg(["mean", "size"]); print(f"    {p:12s}", "  ".join(f"{k}: {a:+.2f} ({n})" for k, a, n in g.itertuples()))
