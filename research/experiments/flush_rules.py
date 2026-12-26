"""Rules with the futures gap next to plain falls, one trade at a time.  python -m experiments.flush_rules [discovery|valid-time]"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, candidates as C
from evaluate import PARTS
from experiments.flush_basis import gap

ROWS = [(up, mx, g) for up, mx in ((.75, 1.0), (1.0, 1.25), (1.25, 1.6), (1.6, 2.0)) for g in (None, 0.0, .01, .02, .04)]


def job(j):
    sym, part = j; where, _, lo, hi = PARTS[part]; b, raw, g = gap(sym, where); c = b["c"]
    D, U, T = C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), C.atr1h(b), C.ind(b, "1d", C.daily_up)
    f = (lab.shift(c, 48) - c) / D; gd = g / (100 * D / c); ok = np.isfinite(U) & np.isfinite(gd) & (np.arange(len(c)) >= lab.WARMUP["5m"]) & (b["t"] >= max(lo, lab.START)) & (b["t"] < hi); out = {}
    for up, mx, lim in ROWS:
        s = ok & (((T == 1) & (f >= up)) | ((T == 0) & (f >= mx)))
        if lim is not None: s &= gd <= -lim
        i = np.flatnonzero(s); out[up, mx, lim] = lab.one_at_a_time(lab.simulate(b, pd.DataFrame(dict(i=i, dir=1, sl=c[i] - 1.5 * U[i])), lab.Exits(0, 0, 0, max_bars=48), U)) if len(i) else None
    return out


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "discovery"; r = lab.pmap(job, [(s, part) for s in lab.MAJORS], 5)
    for k in ROWS:
        t = pd.concat([x[k] for x in r if x[k] is not None], ignore_index=True)
        s = lab.trial("flush rules", f"{part} fall {k[0]}/{k[1]} gap {'any' if k[2] is None else '<= -%.2f' % k[2]}", t, dict(up=k[0], mixed=k[1], gap=k[2]), where=part)
