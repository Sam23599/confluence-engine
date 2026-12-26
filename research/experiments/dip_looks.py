"""Buying dips at the look itself (08, 13, 18, 23 h Indian time) and holding for hours to days: a slow cousin of the scalp for somebody with little time.

At a look, if the daily trend is fully up and the price is at least `fall` daily ATRs below the price of `back` hours ago: buy at the market, stop `stop` x
1-hour ATR below, sold at the first look at least `hold` hours later. One trade at a time per coin.
Decided before the first run (26 December 2026, 09:10): worth an option only with at least +0.10 R and t >= 3 on discovery in a neighbourhood of settings, and
the same sign on 2025, the other coins and 2018 to 2019.      python -m experiments.dip_looks"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, candidates as C, scoreboard
from evaluate import PARTS

H, M5, DAY, IST = 3_600_000, 300_000, 86_400_000, 19_800_000
LOOKS = (8, 13, 18, 23)
GRID = [(b, f, s, h) for b in (4, 12, 24) for f in (.75, 1.25, 1.75) for s in (3.0, 6.0) for h in (12, 24, 48)]


def job(j):
    sym, part, grid = j; where, _, lo, hi = PARTS[part]; b = lab.bars(sym, "5m", where); t, o, l, c = b["t"], b["o"], b["l"], b["c"]
    D, U, T = C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), C.atr1h(b), C.ind(b, "1d", C.daily_up); a, z = max(lo, int(t[min(lab.WARMUP["5m"], len(t) - 1)])), min(hi, int(t[-1])); d0 = (a + IST) // DAY
    at = np.array([(d0 + n) * DAY - IST + h * H for n in range(int((z - a) // DAY) + 2) for h in LOOKS]); at = at[(at >= a) & (at < z)] + M5; looks = np.unique(np.searchsorted(t, at)); looks = looks[looks < len(t)]; out = {}
    for g in grid:
        back, fall, stop, hold = g; rows, busy = [], 0
        for q, i in enumerate(looks):
            if i < busy or i <= back * 12: continue
            if not (T[i - 1] == 1 and D[i - 1] > 0 and U[i - 1] > 0) or (c[i - 1 - back * 12] - c[i - 1]) / D[i - 1] < fall: continue
            e = o[i]; S = c[i - 1] - stop * U[i - 1]; w = np.searchsorted(looks, i + hold * 12)
            if w >= len(looks) or e <= S: continue
            x = looks[w]; low = np.flatnonzero(l[i:x] <= S)
            if len(low): x = i + low[0]; px = S if low[0] == 0 else min(S, o[x])
            else: px = o[x]
            r = c[i - 1] - S; rows.append((int(t[i]), (px - e - lab.COST * e) / r, r / e, (x - i) / 12)); busy = x + 1
        out[g] = pd.DataFrame(rows, columns=["t", "net", "riskpct", "hold_h"]).assign(sym=sym, tf="5m", dir=1, filled=True, why="x"); out[g]["gross"] = out[g].net + lab.COST / out[g].riskpct
    return out


def show(part, grid, least=-9):
    r = lab.pmap(job, [(s, part, grid) for s in PARTS[part][1]], 5)
    for g in grid:
        d = pd.concat([x[g] for x in r if len(x[g])], ignore_index=True); s = lab.trial("dip looks", f"{part} fall {g[1]} D in {g[0]} h, stop {g[2]} U, hold {g[3]} h", d, dict(back=g[0], fall=g[1], stop=g[2], hold=g[3]), where=part, quiet=True)
        if s["n"] >= 5 and s["t"] >= least: print(f"{part:11s} fall {g[1]:.2f} D in {g[0]:2d} h, stop {g[2]:.0f} U, hold {g[3]:2d} h: n {s['n']:5d} ({s['per_year']:3.0f}/yr/coin) win {s['win']:.0f}% {s['net']:+.3f} R [{s['lo']:+.2f}, {s['hi']:+.2f}] t {s['t']:+.1f}")


if __name__ == "__main__":
    show("discovery", GRID + [(4, -99., s, h) for s in (3.0, 6.0) for h in (12, 24, 48)])
