"""Buying crashes with orders placed in advance, for somebody who looks at the market four times a day (08, 13, 18 and 23 h Indian time).

At each look, if the daily trend is fully up (or mixed) and nothing is open on the coin: a limit buy k daily ATRs below the price of that moment, with a
stop and a take-profit attached, good until the next look. If neither is reached, the position is closed at the first look at least 4 hours after the fill.
Decided before the first run (26 December 2026, 08:58): worth an option if a neighbourhood of settings makes at least +0.10 R per trade with t >= 3 on
discovery, keeps the sign on 2025, the other coins and 2018 to 2019, and beats buying at the look itself with the same stop and target.
Inside a candle the stop counts first, a target in the candle of the fill is not counted, and the price must trade 0.05% through the limit to fill it.
    python -m experiments.scalp_ahead                      grid on discovery
    python -m experiments.scalp_ahead <part> k stop target  one setting on another part"""
import os, sys
import numpy as np, pandas as pd, numba as nb
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, candidates as C, scoreboard
from evaluate import PARTS

H, M5, DAY, IST = 3_600_000, 300_000, 86_400_000, 19_800_000
LOOKS = (8, 13, 18, 23)


@nb.njit(cache=True)
def play(o, h, l, c, looks, D, U, T, k, stop, target, trend_min, need_h, cost, thr):
    """One coin. looks: index of the first candle that opens after each look. Returns rows: look, fill, exit, result in R, risk share, how."""
    out = []; n = len(c); busy = 0
    for q in range(len(looks) - 1):
        i, z = looks[q], min(looks[q + 1], n - 1)
        if i < busy or i >= n - 2: continue
        d, u, t = D[i - 1], U[i - 1], T[i - 1]
        if not (d > 0 and u > 0) or not (t >= trend_min): continue
        P = c[i - 1]; L = P - k * d; S = L - stop * u; G = L + target * k * d if target > 0 else 1e18
        if k == 0: L = o[i]; S = L - stop * u; G = L + target * d if target > 0 else 1e18                       # yardstick: buy at the look, target in daily ATRs
        fill = -1
        for j in range(i, z):
            if k == 0 or l[j] <= L * (1 - thr): fill = j; break
        if fill < 0: continue
        e = min(L, o[fill]); how = 0; x = 0.0; j = fill
        while j < n:
            if l[j] <= S:
                x = S if j == fill or o[j] >= S else o[j]; how = 1; break
            if j > fill and h[j] >= G: x = max(G, o[j]); how = 2; break
            j += 1
            if j < n and j - fill >= need_h * 12:                                                                # at a look at least need_h hours after the fill?
                w = np.searchsorted(looks, j)
                if w < len(looks) and looks[w] == j: x = o[j]; how = 3; break
        if how == 0: break
        out.append((i, fill, j, (x - e) / (L - S) - cost * e / (L - S), (L - S) / L, float(how))); busy = j + 1
    return out


def job(j):
    sym, part, grid = j; where, _, lo, hi = PARTS[part]; b = lab.bars(sym, "5m", where); t = b["t"]
    D, U, T = C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), C.atr1h(b), C.ind(b, "1d", C.daily_up)
    a, z = max(lo, int(t[min(lab.WARMUP["5m"], len(t) - 1)])), min(hi, int(t[-1])); d0 = (a + IST) // DAY; at = np.array([(d0 + n) * DAY - IST + h * H for n in range(int((z - a) // DAY) + 2) for h in LOOKS])
    at = at[(at >= a) & (at < z)] + M5; looks = np.searchsorted(t, at); looks = np.unique(looks[looks < len(t)]); out = {}
    for g in grid:
        k, stop, target, mixed = g; r = play(b["o"], b["h"], b["l"], b["c"], looks, D, U, T, k, stop, target, 0.0 if mixed else 1.0, 4, lab.COST, .0005)
        out[g] = pd.DataFrame(r, columns=["i", "fill_i", "exit_i", "net", "riskpct", "how"]).assign(sym=sym, tf="5m", dir=1, filled=True, why="x")
        if len(out[g]): out[g]["t"] = t[out[g].fill_i.astype(int)]; out[g]["gross"] = out[g].net + lab.COST / out[g].riskpct; out[g]["hold_h"] = (out[g].exit_i - out[g].fill_i) / 12
    return out


def show(part, grid):
    r = lab.pmap(job, [(s, part, grid) for s in PARTS[part][1]], 5)
    for g in grid:
        x = [q[g] for q in r if len(q[g])]
        if not x: print(g, "no trades"); continue
        d = pd.concat(x, ignore_index=True); k, stop, target, mixed = g; nm = f"{'buy at the look' if k == 0 else f'limit {k} D below'}, stop {stop} U, target {target}{', mixed too' if mixed else ''}"
        s = lab.trial("scalp ahead" if k else "scalp ahead yardstick", f"{part} {nm}", d, dict(k=k, stop=stop, target=target, mixed=mixed), where=part, quiet=True)
        if s["n"] < 5: print(f"{nm:58s} n {s['n']}"); continue
        print(f"{nm:58s} n {s['n']:5d} ({s['per_year']:3.0f}/yr/coin) win {s['win']:.0f}% {s['net']:+.3f} R [{s['lo']:+.2f}, {s['hi']:+.2f}] t {s['t']:+.1f} | stop {100 * (d.how == 1).mean():.0f}% target {100 * (d.how == 2).mean():.0f}% time {100 * (d.how == 3).mean():.0f}% | risk {100 * d.riskpct.median():.1f}%", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 4: show(sys.argv[1], [(float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), m) for m in (False, True)]); raise SystemExit
    for mixed in (False, True):
        print("== discovery,", "daily trend up or mixed" if mixed else "daily trend fully up")
        show("discovery", [(k, s, g, mixed) for s in (1.5, 3.0) for g in (.25, .5, .75, 0.) for k in (.75, 1.0, 1.25, 1.5, 2.0)] + [(0., s, g, mixed) for s in (1.5, 3.0) for g in (.25, .75, 0.)])
