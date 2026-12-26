"""Stage 1b (1h chart): the best lookback sat on the edge of the grid, so go further out; and measure plain drift.

- Lookbacks of 30, 40 and 60 days with the same three exits.
- "any time": random candles, coin-flip direction, no trend filter, same stop and trail. This is what no skill earns in a
  market that mostly went up. Compare long with long and short with short.
python breakout_extend.py
"""
import numpy as np
import pandas as pd
import breakout_core as B
import lab
from breakout_grid import EXITS

LB = (30, 40, 60)
GRID = {f"{lb}d {e}": dict(lb=lb, tr4=0.9, **x) for lb in LB for e, x in EXITS.items()}


def anytime(a):
    sym, tf = a
    b, D = B.coin(sym, tf)
    rng = np.random.default_rng(100 + lab.MAJORS.index(sym))
    out = []
    for e, x in EXITS.items():
        u = D["atr_" + x["unit"]]
        i = np.sort(rng.choice(np.arange(D["start"], len(b["c"]) - 2), 3000, replace=False))
        out.append(B.finish(b, u, i, rng.choice([1, -1], len(i)), x, single=False).assign(vid=f"any time {e}")[B.KEEP])
    return pd.concat(out)


if __name__ == "__main__":
    A = pd.concat(lab.pmap(anytime, [(s, "1h") for s in lab.MAJORS], 2), ignore_index=True)
    A.to_parquet(B.OUT + "/anytime_1h.parquet")
    B.report(A, {f"any time {e}": x for e, x in EXITS.items()}, "1h", "drift yardstick")
    T = B.run("1h", GRID, "extend")
    B.report(T, GRID, "1h", "grid")
    G = pd.concat([T, pd.read_parquet(B.OUT + "/grid_1h.parquet")])
    side = lambda t, d: t[t.dir == d]
    print("\nnet R minus random entries on the same side: against any-time entries | against with-trend entries")
    for e in EXITS:
        for lb in (5, 10, 20, *LB):
            t = G[G.vid == f"{lb}d {e}"]
            o = []
            for nm, ref in (("any", A[A.vid == f"any time {e}"]), ("trend", G[G.vid == f"random with-trend {e}"])):
                for s, d in (("L", 1), ("S", -1)):
                    q = lab.diff(side(t, d), side(ref, d)); o.append(f"{nm} {s} {q['diff']:+.3f} (p {q['p_better']:.2f})")
                q = lab.diff(t, ref); o.append(f"{nm} both {q['diff']:+.3f} (p {q['p_better']:.2f})")
            print(f"{lb:2d}d {e:5s}", " | ".join(o))
