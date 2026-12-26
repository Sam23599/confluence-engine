"""Do moves with falling open interest reverse and moves with rising open interest go on?   python -m experiments.oi_reversal

Idea formed on discovery after oi_regress / oi_squeeze: in a full daily downtrend both the bounce after a fall and the drop after a rise looked better when open
interest had gone down during the move. Here buys after falls and shorts after rises (0.75 daily ATRs in 4 hours or more) are put together and the result is
explained by the size of the move, the side, last hour, ATR and the change of open interest over 1h or 4h, per daily trend and per year (family "oi regression").
A negative slope means: the more open interest dropped, the better the trade against the move."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from experiments import oi_core as O

CLIP = {"d1h": 15, "d4h": 25, "z1h": 20, "z4h": 20}


def both(part="discovery", least=.75, **kw):
    d = pd.concat([O.falls(part, 1, least, **kw), O.falls(part, -1, least, **kw)], ignore_index=True); d = d[np.isfinite(d.d1h) & np.isfinite(d.d4h) & np.isfinite(d.z1h) & np.isfinite(d.z4h)]
    d["year"] = pd.to_datetime(d.t, unit="ms").dt.year; return d.sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def slope(d, r, name, log=True):
    q = d.copy(); q["x"] = np.clip(q[r], -CLIP[r], CLIP[r]); q["buy"] = (q.dir == 1) * 1.0; q["s"], q["s1"], q["s2"] = np.minimum(q["size"], 4), np.clip(q["size"] - 1.25, 0, 3), np.clip(q["size"] - 2, 0, 2)
    q["sb"] = q.s * q.buy; q["last"], q["hot"] = np.clip(q.dir * q.fall1, -1, 3), np.minimum(q.atrpct, 5); c = ["x"] + ["s", "s1", "s2", "last", "hot"] + (["buy", "sb"] if 0 < q.buy.mean() < 1 else [])
    b, t = O.ols(q, c); lo, hi = np.percentile(q.x, [10, 90]); wk = (q.t // lab.WEEK).nunique()
    if log: lab.trial("oi regression", f"{name} | {r}", O.single(q), dict(slope=b[0], t=t[0], lo=lo, hi=hi, rows=len(q)), quiet=True)
    return f"{b[0] * (hi - lo):+.2f} (t {t[0]:+.1f}, {wk} wks)"


if __name__ == "__main__":
    d = both(); T = {1: "up", 0: "mixed", -1: "down"}
    print("effect on the result in R when open interest goes from its 10% to its 90% point (rising instead of falling)\n")
    for t in (1, 0, -1):
        for nm, m in (("both sides", d.dir != 0), ("buys", d.dir == 1), ("shorts", d.dir == -1)):
            q = d[(d["T"] == t) & m]; print(f"daily trend {T[t]:6s}{nm:11s}" + "   ".join(f"{r}: {slope(q, r, f'{T[t]} {nm}', nm == 'both sides')}" for r in ("d1h", "d4h")), flush=True)
    print("\nby year: effect of open interest over 4h on both sides (first) and on buys alone (second)"); y = sorted(d.year.unique())
    for t in (1, 0, -1):
        o = []
        for k in y:
            q = d[(d["T"] == t) & (d.year == k)]
            if (q.t // lab.WEEK).nunique() > 8: o.append(f"{k}: {slope(q, 'd4h', '', False)} / {slope(q[q.dir == 1], 'd4h', '', False)}")
        print(f"daily trend {T[t]:6s}" + "   ".join(o))
    q = d[d["T"] == -1]; print("\nweeks in a full downtrend by year:", q.assign(w=q.t // lab.WEEK).groupby("year").w.nunique().to_dict())
    print("\nfull downtrend, buys after a fall of 1.0+, one at a time: open interest 1h down 2%+ against the rest, by year")
    b = O.single(d[(d["T"] == -1) & (d.dir == 1) & (d["size"] >= 1) & (d.d1h <= -2)]); r = O.single(d[(d["T"] == -1) & (d.dir == 1) & (d["size"] >= 1) & (d.d1h > -2)])
    print(pd.DataFrame({"with drop n": b.groupby("year").size(), "net": b.groupby("year").net.mean().round(2), "without n": r.groupby("year").size(), "net ": r.groupby("year").net.mean().round(2)}).T.to_string())
