"""Question 3: short after a rise that came with falling open interest (short squeeze), any daily trend.   python -m experiments.oi_squeeze

Rise of at least 1, 1.25 or 1.6 daily ATRs in 4 hours at a 5-minute close, short at the next open, stop 1.5 x 1h ATR, out after 4 hours (or 1).
Yardsticks: the plain rise with as many trades on the same rows (one level for all trends), and random shorts (about -0.10 R)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from experiments import oi_core as O


def same_number(d, n):
    lo, hi = .5, 9.
    for _ in range(24):
        mid = (lo + hi) / 2
        if len(O.single(d[d["size"] >= mid])) > n: lo = mid
        else: hi = mid
    return O.single(d[d["size"] >= lo]), lo


by = lambda t: "trend up/mixed/down " + "/".join(f"{t.net[t['T'] == q].mean():+.2f} ({(t['T'] == q).sum()})" for q in (1, 0, -1))

if __name__ == "__main__":
    for h in (4, 1):
        d = O.falls(side=-1, least=.5, hold_h=h); d = d[np.isfinite(d.d1h) & np.isfinite(d.d4h)].reset_index(drop=True); print(f"--- out after {h} hours")
        for L in (.75, 1, 1.25, 1.6, 2): t = O.single(d[d["size"] >= L]); O.show("oi yardstick", f"plain rise {L}, short {h}h", t, None, dict(level=L, hold=h), note=by(t))
        for L in (1, 1.25, 1.6) if h == 4 else (1.25,):
            for c, k in (("d4h", 0), ("d4h", 4), ("d1h", 1), ("d1h", 3)):
                t = O.single(d[(d["size"] >= L) & (d[c] <= -k)]); y, l = same_number(d, len(t)); O.show("oi 3 squeeze", f"rise {L}, OI {c[1:]} down {k}%+, short {h}h", t, y, dict(level=L, reading=c, k=k, hold=h), note=f"plain {l:.2f} | {by(t)}")
        if h == 4:
            for L in (1, 1.25): t = O.single(d[(d["size"] >= L) & (d.d4h >= 8)]); y, l = same_number(d, len(t)); O.show("oi 3 squeeze", f"rise {L}, OI 4h UP 8%+, short {h}h", t, y, dict(level=L, reading="d4h", k=-8, hold=h), note=f"plain {l:.2f} | {by(t)}")
