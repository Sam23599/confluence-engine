"""Fall and futures gap added up: buy when fall + weight * discount passes a level. Levels are set so that the number of trades equals the plain
rule's (1.25 up / 1.6 mixed).  python -m experiments.flush_mix [discovery|valid-time]"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, candidates as C
from evaluate import PARTS
from experiments.flush_basis import gap

ROWS = [(w, a) for w in (0, 5, 10, 20) for a in ((1.0, 1.25, 1.4, 1.5, 1.6, 1.8, 2.0) if w else (1.0, 1.25, 1.4, 1.6))]


def job(j):
    sym, part = j; where, _, lo, hi = PARTS[part]; b, raw, g = gap(sym, where); c = b["c"]
    D, U, T = C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), C.atr1h(b), C.ind(b, "1d", C.daily_up)
    f = (lab.shift(c, 48) - c) / D; gd = np.clip(-g / (100 * D / c), 0, .15); ok = np.isfinite(U) & np.isfinite(gd) & (f >= .75) & (np.arange(len(c)) >= lab.WARMUP["5m"]) & (b["t"] >= max(lo, lab.START)) & (b["t"] < hi); out = {}
    for w, a in ROWS:
        x = f + w * gd; i = np.flatnonzero(ok & (((T == 1) & (x >= a)) | ((T == 0) & (x >= a + .35))))
        out[w, a] = lab.one_at_a_time(lab.simulate(b, pd.DataFrame(dict(i=i, dir=1, sl=c[i] - 1.5 * U[i])), lab.Exits(0, 0, 0, max_bars=48), U)) if len(i) else None
    return out


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "discovery"; r = lab.pmap(job, [(s, part) for s in lab.MAJORS], 5)
    for k in ROWS:
        t = pd.concat([x[k] for x in r if x[k] is not None], ignore_index=True)
        lab.trial("flush mix", f"{part} fall + {k[0]:2d} x discount >= {k[1]}/{k[1]+.35:.2f}", t, dict(weight=k[0], level=k[1]), where=part)
