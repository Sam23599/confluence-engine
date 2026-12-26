"""Main edition: four readings that sorted trades the same way on all three development parts, tested as rules with natural cut-offs.
python -m experiments.final_main_filters"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import candidates as C, lab
from evaluate import run


def rule(b, btc, p30=None, bdays=20, body=None, calm=None, b30=None):
    """p30: pullback only if price is above (short: below) its level 30 days ago. bdays: breakout range. body: breakout candle's body in ATRs.
    calm: breakout only if ATR% ranks below this against the last 30 days. b30: same 30-day test for breakouts."""
    c = b["c"]; x = C._own(b, "1h"); A = lab.up(lab.atr(x["h"], x["l"], x["c"]), x["map"]); a = lab.atr(b["h"], b["l"], c)
    m30 = np.sign(c - lab.shift(c, 720)); d = np.zeros(len(c), int)
    e = C.breakout(b, btc, days=bdays)[0]; k = np.ones(len(e), bool); i, s = e.i.to_numpy(), e.dir.to_numpy()
    if body is not None: k &= s * (c[i] - b["o"][i]) / a[i] >= body
    if calm is not None: k &= lab.prank(a / c, 720)[i] <= calm
    if b30: k &= m30[i] == s
    d[i[k]] = s[k]
    e = C.deep_pullback(b, btc)[0]; i, s = e.i.to_numpy(), e.dir.to_numpy(); k = d[i] == 0
    if p30: k &= m30[i] == s
    d[i[k]] = s[k]
    D = C.ind(b, "1d", lambda q: lab.atr(q["h"], q["l"], q["c"])); d[(d == -1) & (C.ind(b, "1d", C.daily_up) == 1)] = 0
    leave = np.where(lab.shift(c, 4) - c >= 1.5 * D, -1, 0).astype(np.int8)
    i = np.flatnonzero((d != 0) & np.isfinite(A))
    return C.frame(i, d[i], c, 3 * A), lab.Exits(0, 0, 0, 0, trailR=0, trail_atr=8), A, leave


CASES = {"v2.2": {}, "P: 30-day move agrees": dict(p30=True), "B and P: 30-day move agrees": dict(p30=True, b30=True), "B: 30-day range": dict(bdays=30), "B: 40-day range": dict(bdays=40),
         "B: 30-day range + P 30-day": dict(bdays=30, p30=True), "B: 40-day range + P 30-day": dict(bdays=40, p30=True), "B: body >= 0.5 ATR": dict(body=.5), "B: body >= 1 ATR": dict(body=1.0), "B: quiet (rank <= .67)": dict(calm=.67), "B: quiet (rank <= .5)": dict(calm=.5),
         "30-day agrees + body >= 1": dict(body=1.0, p30=True, b30=True), "30-day agrees + quiet .67": dict(calm=.67, p30=True, b30=True)}

if __name__ == "__main__":
    only = sys.argv[1:]
    for name, a in CASES.items():
        if only and not any(q in name for q in only): continue
        o = []
        for part in ("discovery", "valid-time", "valid-coins"):
            t = run(f"filter {name}", rule, "1h", part, family="final-filters", quiet=True, workers=5, **a); r = lab.summary(t)
            o.append(f"{r['net']:+.3f} [{r['lo']:+.2f},{r['hi']:+.2f}] t {r['t']:.1f} PF {r['pf']:.2f} {r['per_year']:.0f}/yr {r['net'] * r['per_year']:+5.1f}R/yr")
        print(f"{name:28s}| " + " | ".join(o), flush=True)
