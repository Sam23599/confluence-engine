"""What chance earns under the same conditions, averaged over 20 random draws.
    python yardsticks.py [parts ...]
main:  a random hour in the direction of the 4-hour trend, first stop 3 ATR, trail 8 ATR (shorts at half risk, as in 2.3)
scalp: a random buy while the daily trend is fully up, stop 1.5 ATR, out after 4 hours"""
import sys
import numpy as np, pandas as pd
import lab, candidates as C, scoreboard
from evaluate import PARTS


def job(j):
    kind, s, part, seed = j; where, _, lo, hi = PARTS[part]; tf = "1h" if kind == "main" else "5m"
    b = lab.bars(s, tf, where)
    ev, x, a = C.random_trend(b, None, per_day=.25, seed=seed) if kind == "main" else C.random_fall(b, None, per_day=.25, seed=seed)
    ev = ev[(ev.i >= lab.WARMUP[tf]) & (b["t"][ev.i] >= lo) & (b["t"][ev.i] < hi)]
    if not len(ev): return seed, 0.0, 0.0, 0
    t = lab.one_at_a_time(lab.simulate(b, ev, x, a)); t = t[t.filled]; w = np.where(t.dir == 1, 1, .5) if kind == "main" else np.ones(len(t))
    return seed, float((w * t.net).sum()), float(w.sum()), len(t)


if __name__ == "__main__":
    for kind in ("main", "scalp"):
        for part in sys.argv[1:] or ["old-years", "discovery", "valid-time", "valid-coins"]:
            r = pd.DataFrame(lab.pmap(job, [(kind, s, part, 100 + k) for s in PARTS[part][1] for k in range(20)], 6), columns=["seed", "sum", "w", "n"]).groupby("seed").sum()
            m = r["sum"] / r.w
            print(f"{kind:6s}{part:16s} per unit of risk {m.mean():+.3f}   spread between draws {m.min():+.2f} to {m.max():+.2f}   trades per draw {r.n.mean():.0f}", flush=True)
