"""1h chart: setup A taken at market (sweep, then a close beyond the last swing with a gap in the move) against the plain
swing break without any sweep or gap. If both do the same, the sweep and the gap are decoration.

    python smartmoney_bos.py [1h]
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab, feats, FEATS, KEEP, EXITS, load, view, run
from smartmoney_exits import random_table
from smartmoney_filters import mask, both

FAM = "smartmoney"


def plain(job):
    """First close beyond the last confirmed 3-candle swing high (long) or low (short)."""
    sym, tf = job
    b, f = lab.bars(sym, tf), feats.load(sym, tf, columns=FEATS)
    lo = max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START)))
    c, ph, pl = b["c"], f.ph15.to_numpy(float), f.pl15.to_numpy(float)
    c1 = np.concatenate([[np.nan], c[:-1]])
    out = []
    for d, hit in ((1, (c > ph) & (c1 <= ph)), (-1, (c < pl) & (c1 >= pl))):
        i = np.flatnonzero(hit); i = i[(i >= lo) & (i < len(c) - 2)]
        out.append(pd.DataFrame(dict(i=i, dir=d)))
    e = pd.concat(out).sort_values("i", kind="stable").reset_index(drop=True)
    i = e.i.to_numpy()
    e["t"], e["ref"], e["sym"], e["tf"], e["trig"] = b["t"][i], c[i], sym, tf, "BOS"
    for k in KEEP:
        e[k] = f[k].to_numpy(float)[i]
    e["atr"] = f.atr.to_numpy(float)[i]
    e["sl"] = e.ref - e.dir * 1e-9 * e.ref
    for name in EXITS:
        r = run(b, f, e, name)
        for k in ("fill_i", "exit_i", "gross", "net", "why", "hold_h", "riskpct"):
            e[f"{name}.{k}"] = r[k].to_numpy()
    return e


if __name__ == "__main__":
    tf = sys.argv[1] if len(sys.argv) > 1 else "1h"
    ev = load(tf)
    ev = ev[(ev.riskATR >= .4) & (ev.riskATR <= 3) & (ev.entry_as == "market")]
    bos = pd.concat(lab.pmap(plain, [(s, tf) for s in lab.MAJORS], 2), ignore_index=True)
    rnd = pd.concat(lab.pmap(random_table, [(s, tf) for s in lab.MAJORS], 2), ignore_index=True)
    for x in ("c3_t5c" if tf == "1h" else "h3_t5h", "q3_t5q"):
        print(f"\n=== {tf} {x}")
        A, P, R = view(ev, x), view(bos, x), view(rnd, x)
        both(tf, x, "A at market, no filter (again)" if x == "c3_t5c" else "A at market, no filter", A, R)
        for t in (1, 2):
            both(tf, x, f"A at market T{t}", A[mask(A, t)], R[mask(R, t)])
        both(tf, x, "plain swing break, no filter", P, R)
        both(tf, x, "plain swing break T2", P[mask(P, 2)], R[mask(R, 2)])
        print("      A at market minus plain swing break, all signals:", lab.diff(A, P), " with T2:", lab.diff(A[mask(A, 2)], P[mask(P, 2)]))
