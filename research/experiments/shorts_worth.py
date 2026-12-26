"""Are the shorts of main 2.3 worth their trouble? The account with longs only, with half-size shorts (the default) and with full-size shorts.
    python -m experiments.shorts_worth [parts ...]"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V
from evaluate import PARTS
from experiments.cap_main import job

if __name__ == "__main__":
    for part in sys.argv[1:] or ["discovery", "valid-time", "valid-coins", "old-years"]:
        lo, hi = PARTS[part][2:]; st = V.STEP["1h"]; r = lab.pmap(job, [("v2.3", s, part) for s in PARTS[part][1]], 5); yrs = (hi - lo) / (365.25 * 86_400_000); print("==", part)
        t = pd.concat([x[0] for x in r], ignore_index=True); marks = [m for x in r for m in x[1]]
        for nm, w in (("longs only", 0.0), ("shorts at half risk", 1.0), ("shorts at full risk", 2.0)):       # the marks already hold the half size
            p = np.zeros((hi - lo) // st + 1)
            for k in range(len(t)):
                if t.dir[k] == 1 or w: np.add.at(p, marks[k][0], marks[k][1] * (1 if t.dir[k] == 1 else w))
            eq = np.cumsum(p); fall = (np.maximum.accumulate(eq) - eq).max(); wk = np.add.reduceat(p, np.arange(0, len(p), 168))
            x = t if w else t[t.dir == 1]; s = lab.trial("shorts worth", f"{part} {nm}", x.assign(tf="1h", filled=True), dict(short=w / 2), where=part, quiet=True)
            print(f"{nm:20s} {s['n']:5d} trades | {eq[-1] / yrs:6.1f} R a year, deepest fall {fall:5.1f} R, profit / fall {eq[-1] / yrs / fall:.2f}, Sharpe {wk.mean() / wk.std() * np.sqrt(52.18):.2f}")
