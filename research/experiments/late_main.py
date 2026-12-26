"""What does it cost to join a main 2.3 trade some hours after its signal? Same position size as planned, stop as the script shows it then. A trade that
is already over by then is missed and counts as zero, so the numbers are per signal.   python -m experiments.late_main"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V
from evaluate import PARTS

HOURS = (0, 1, 3, 6, 12, 24)


def job(j):
    sym, part = j; where, _, lo, hi = PARTS[part]; b = lab.bars(sym, "1h", where); ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"]); v = V.VERSIONS["v2.3"]; r = V.readings(ch, b["step"]); s = V.signals(v, r)
    t = V.backtest(v, ch, first=max(lab.WARMUP["1h"], int(np.searchsorted(b["t"], lo)))); out = []; step = lambda p, k: p.on_candle(int(b["t"][k]), b["o"][k], b["h"][k], b["l"][k], b["c"][k], r["a1"][k], s["cover"][k])
    for q in t[t.t < hi].itertuples():
        for late in HOURS:
            p = V.Position(v.setups[0], q.dir, q.ref, q.stop, q.entry, q.t_in, b["step"]); k = q.i + 1; net = 0.0
            while k < q.i + 1 + late and not p.why: step(p, k); k += 1
            e = b["o"][k] if k < len(b["c"]) else np.nan; joined = not p.why and not p.leave and (e - p.stop) * q.dir > 0
            if joined:
                while k < len(b["c"]) and not p.why: step(p, k); k += 1
                net = ((p.out - e) * q.dir - V.COST * e) / p.risk
            out.append((late, joined, net, q.size))
    return pd.DataFrame(out, columns=["late", "joined", "net", "w"])


if __name__ == "__main__":
    for part in ("old-years", "discovery", "valid-time", "valid-coins"):
        d = pd.concat(lab.pmap(job, [(s, part) for s in PARTS[part][1]], 5)); d["r"] = d.w * d.net; g = d.groupby("late")
        print(f"{part:12s}", "   ".join(f"{h:2d} h late {g.r.sum()[h] / g.w.sum()[h]:+.2f} R ({100 * (1 - g.joined.mean()[h]):.0f}% missed)" for h in HOURS))
