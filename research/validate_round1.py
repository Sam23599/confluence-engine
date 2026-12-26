"""First look at the validation data. The list was fixed before running: every rule that survived discovery, its yardstick
(random entries with the same exits) and v1 as published. Each line is run once.   python validate_round1.py"""
import os
import numpy as np
import pandas as pd
import lab, candidates as C
from evaluate import run, PARTS

LIST = [
    ("fast fall buy", C.fast_fall, "5m", {}), ("fast fall buy", C.fast_fall, "15m", {}), ("fast fall buy", C.fast_fall, "1h", {}),
    ("  random buy, same exits", C.random_fall, "5m", {}),
    ("score8 flip 30, stop 5", C.score_flip, "1h", {}), ("7-day position flip", C.pos7_flip, "1h", {}),
    ("20d breakout 3/8", C.breakout, "1h", {}), ("120 breakout 4/10", C.breakout120, "1h", {}),
    ("120 breakout 6/10, half at 1R", C.breakout120, "1h", dict(stop=6.0, tp1R=1.0, f1=0.5)),
    ("range edge 3/5", C.range_edge, "1h", {}), ("range edge 4/7", C.range_edge, "1h", dict(stop=4.0, trail=7.0)),
    ("range edge 3/5", C.range_edge, "15m", {}), ("deep pullback 3/8", C.deep_pullback, "1h", {}),
    ("  random with 4h trend 3/8", C.random_trend, "1h", {}), ("  random with 4h trend 4/10", C.random_trend, "1h", dict(stop=4.0, trail=10.0)),
]


def v1(job):
    sym, tf, lo, hi = job
    ev = pd.read_parquet(os.path.join(lab.CACHE, f"v1_open_{tf}.parquet"), filters=[("sym", "==", sym)])
    ev = ev[(ev.riskATR >= .4) & (ev.riskATR <= 3) & (ev["t"] >= lo) & (ev["t"] < hi)]
    tr = lab.simulate(lab.bars(sym, tf, "open"), ev, lab.Exits())
    return tr[lab.COST / tr.riskpct <= .35]


def sides(t):
    f = t[t.filled & (t.why != "END")]
    g = lambda d: f"{f[f.dir == d].net.mean():+.3f} ({(f.dir == d).sum()})" if (f.dir == d).any() else "-"
    return f"long {g(1)}  short {g(-1)}"


if __name__ == "__main__":
    for part in ("valid-time", "valid-coins"):
        print(f"\n################ {part}")
        for name, fn, tf, kw in LIST:
            t = run(name, fn, tf, part, family="validation-1", workers=4, **kw)
            print("        ", sides(t), " by year", lab.summary(t, boot=0).get("by_year"))
        _, coins, lo, hi = PARTS[part]
        for tf in ("5m", "15m", "1h"):
            d = pd.concat(lab.pmap(v1, [(s, tf, lo, hi) for s in coins], 4))
            lab.trial("validation-1", f"{tf} {part} v1 every setup", d, where=part)
            for thr in (35, 55):
                lab.trial("validation-1", f"{tf} {part} v1 score>={thr}", lab.one_at_a_time(d[(d.score >= thr) & d.vol_ok]), where=part)
