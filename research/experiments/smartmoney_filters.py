"""Stage 3: v1's setups and random entries under the same direction filters, with a 1h-scaled and a 4h-scaled exit.

T1 = the coin's own 4h trend agrees (tr_4h = +1 for longs, -1 for shorts)
T2 = T1 and Bitcoin's 4h trend agrees        T3 = T2 and no entries on Saturday or Sunday (UTC, candle close)

    python smartmoney_filters.py [1h 15m 5m]
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab, load, view
from smartmoney_exits import random_table
from smartmoney_detail import show

FAM = "smartmoney"


def mask(e, t):
    m = e.dir * e.tr_4h > .9
    if t >= 2:
        m &= e.dir * e.btc_tr_4h > .9
    if t >= 3:
        m &= e.dow < 5
    return m


def both(tf, exit_, name, a, b=None):
    """Log a variant one at a time, show its splits, and compare ALL its signals with those of b (random entries)."""
    tr = lab.one_at_a_time(a)
    lab.trial(FAM, f"{tf} {exit_} {name}"[:60], tr, dict(tf=tf, exit=exit_, set=name))
    show("", tr)
    if b is not None:
        q = [lab.diff(a[a.dir == s], b[b.dir == s]) for s in (1, -1)]
        print("      timing value against random entries under the same filter: long %+.3f [%+.3f,%+.3f]  short %+.3f [%+.3f,%+.3f]" % (
            q[0]["diff"], q[0]["lo"], q[0]["hi"], q[1]["diff"], q[1]["lo"], q[1]["hi"]), flush=True)


if __name__ == "__main__":
    for tf in sys.argv[1:] or ["1h", "15m", "5m"]:
        ev = load(tf)
        ev = ev[(ev.riskATR >= .4) & (ev.riskATR <= 3) & (ev.entry_as == "v1")]
        rnd = pd.concat(lab.pmap(random_table, [(s, tf) for s in lab.MAJORS], 2), ignore_index=True)
        for exit_ in ("c3_t5c" if tf == "1h" else "h3_t5h", "q3_t5q"):
            print(f"\n=== {tf} {exit_}")
            V, R = view(ev, exit_), view(rnd, exit_)
            for t in (1, 2, 3):
                both(tf, exit_, f"all setups T{t}", V[mask(V, t)], R[mask(R, t)])
            both(tf, exit_, "random T2", R[mask(R, 2)])
            if tf != "5m":
                for k in "ABCD":
                    x = V[mask(V, 2) & (V.trig == k)]
                    if len(x):
                        both(tf, exit_, f"setup {k} T2", x, R[mask(R, 2)])
