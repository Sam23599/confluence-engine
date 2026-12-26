"""Scalp 1.5 for somebody who acts on phone alerts: orders go in some minutes late, only while awake (07 to 23 h Indian time), with a limit on open trades.
The stop is the one from the alert and rests at the exchange; the position is sold 4 hours after the buy. A signal whose stop is already passed is skipped.
After a stop the script's next signal for the same coin is taken again.      python -m experiments.scalp_phone [parts ...]"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V, scoreboard
from evaluate import PARTS

M5, IST = 300_000, 19_800_000


def job(j):
    """Every signal of the script on one coin: result when bought `late` candles after the script, and when that trade ends."""
    sym, part = j; where, _, lo, hi = PARTS[part]; b = lab.bars(sym, "5m", where); ch = {k: b[k] for k in "tohlc"} | dict(step=M5); v = V.VERSIONS["s1.5"]; r = V.readings(ch, M5); s = V.signals(v, r); i = np.flatnonzero(s["dir"] > 0)
    i = i[(i >= lab.WARMUP["5m"]) & (b["t"][i] >= lo) & (b["t"][i] < hi) & (i < len(b["c"]) - 60)]; out = []
    for late in (0, 1, 2):
        ev = pd.DataFrame(dict(i=i + late, dir=1)); ref, stop = b["c"][i], s["stop"][i]; e = b["o"][i + 1 + late]; ok = e > stop
        for k in np.flatnonzero(ok):
            a = i[k] + 1 + late; z = min(a + 49, len(b["c"]) - 1); low = np.flatnonzero(b["l"][a:z] <= stop[k])
            if len(low): x = a + low[0]; px = min(stop[k], b["o"][x]) if low[0] > 0 else stop[k]
            else: x = z; px = b["o"][z]
            out.append((late, int(b["t"][i[k]]), int(b["t"][a]), int(b["t"][x]), (px - e[k] - V.COST * e[k]) / (ref[k] - stop[k])))
    return pd.DataFrame(out, columns=["late", "t", "t_in", "t_out", "net"]).assign(sym=sym)


def pick(d, awake, most):
    """The trades one person can take: in order of time, one per coin, at most `most` at once."""
    h = ((d.t + M5 + IST) % 86_400_000) / 3_600_000; d = d[(h >= 7) & (h < 23)] if awake else d; d = d.sort_values(["t", "sym"]); open_, free, keep = [], {}, []
    for q in d.itertuples():
        open_ = [e for e in open_ if e >= q.t_in]
        if free.get(q.sym, 0) >= q.t_in or len(open_) >= most: continue          # a coin is free again on the candle after its trade ended
        keep.append(q.Index); open_.append(q.t_out); free[q.sym] = q.t_out
    return d.loc[keep]


if __name__ == "__main__":
    EIGHT = [c + "USDT" for c in "BTC ETH SOL XRP BNB DOGE ADA LINK".split()]
    for part in sys.argv[1:] or ["discovery", "valid-time", "old-years"]:
        d = pd.concat(lab.pmap(job, [(s, part) for s in PARTS[part][1] if s in EIGHT], 5), ignore_index=True); print(f"== {part}, the eight default coins")
        for nm, late, awake, most in (("the script: at once, day and night", 0, False, 99), ("5 minutes late, day and night", 1, False, 99), ("5 minutes late, awake", 1, True, 99), ("5 minutes late, awake, at most 3", 1, True, 3), ("5 minutes late, awake, at most 1", 1, True, 1), ("10 minutes late, awake, at most 3", 2, True, 3)):
            t = pick(d[d.late == late], awake, most); s = lab.trial("scalp phone", f"{part} {nm}", t.assign(tf="5m", filled=True, why="x", gross=t.net, hold_h=0.0), dict(late=late, awake=awake, most=most), where=part, quiet=True)
            print(f"  {nm:38s} {s['n']:4d} trades, won {s['win']:.0f}%, {s['net']:+.3f} R [{s['lo']:+.2f}, {s['hi']:+.2f}]")
