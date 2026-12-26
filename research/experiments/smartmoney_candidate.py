"""The one form in which a v1 setup survives: setup A of the 1h chart, bought or sold at the close of the structure break,
with the 4h trend, stop 3 and trail 7 ATRs of the 1h chart. On 15m and 5m charts the same 1h signal is used and the trail
moves only when a 1h candle closes, so all three charts take the same trades.

    python smartmoney_candidate.py
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab
from smartmoney_final import signals, SLOW
from smartmoney_detail import show

FAM = "smartmoney"


def job(sym):
    b = lab.bars(sym, "1h")
    e, a, _ = signals(b, "1h")
    out = {("1h", 7): lab.simulate(b, e, SLOW(7)), ("1h", 10): lab.simulate(b, e, SLOW(10))}
    for tf in ("15m", "5m"):
        q = lab.bars(sym, tf)
        x = lab.htf(q, "1h"); a1 = lab.up(lab.atr(x["h"], x["l"], x["c"]), x["map"])
        a1[(q["t"] + q["step"]) % lab.STEP["1h"] != 0] = np.nan                  # no ATR = the trail does not move on this candle
        j = np.searchsorted(q["t"], b["t"][e.i] + lab.STEP["1h"]) - 1
        out[tf, 7] = lab.simulate(q, e.assign(i=j), SLOW(7), a1)
    return out


if __name__ == "__main__":
    res = lab.pmap(job, lab.MAJORS, 2)
    for k in (("1h", 7), ("15m", 7), ("5m", 7), ("1h", 10)):
        tr = lab.one_at_a_time(pd.concat([r[k] for r in res], ignore_index=True))
        nm = f"{k[0]} candidate: 1h setup A at market T1, stop 3 trail {k[1]}"
        s = lab.summary(tr) if k == ("1h", 7) else lab.trial(FAM, nm, tr, dict(tf=k[0], trail=k[1], filter="T1", trail_moves="1h closes"))
        if k == ("1h", 7):
            print(nm, "(already logged)", lab.line(s))
        x = show("", tr)
        t = tr[tr.filled & (tr.why != "END")]
        print("      long n %d net %+.3f win %.0f%%, short n %d net %+.3f win %.0f%% | median stop %.1f%% of price, mean cost %.3f R | years n %s | hold h: mean %.0f, 90th pct %.0f | best %.0f R, worst %.1f R" % (
            (t.dir == 1).sum(), x["long"], 100 * (t.net[t.dir == 1] > 0).mean(), (t.dir == -1).sum(), x["short"], 100 * (t.net[t.dir == -1] > 0).mean(),
            100 * t.riskpct.median(), (t.gross - t.net).mean(), x["n_year"], t.hold_h.mean(), t.hold_h.quantile(.9), t.net.max(), t.net.min()))
        if k == ("1h", 7):
            print("      ", s)
