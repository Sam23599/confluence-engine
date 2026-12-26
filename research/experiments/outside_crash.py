"""Questions 1 and 4: crash buys filtered by the premium or by DVOL, against the plain fall with the same number of trades.
    python -m experiments.outside_crash up          daily trend up or mixed (the scalp's own ground); further words choose readings (p, mp, v30)
    python -m experiments.outside_crash down        full daily downtrend
    python -m experiments.outside_crash sum v90 bp  daily trend up or mixed: fall + weight x reading (weight = slope of the reading / slope of the fall in a straight-line fit), as many trades as 1.25 / 1.6

Yardstick next to each rule: the plain fall on the same rows (rows where the reading exists), with the level set so that it makes the same number of trades."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from experiments import oi_core as O, outside_core as X
from experiments.outside_regress import columns, ols

FILTERS = {"own premium >= +1": ("p", lambda x: x >= 1), "own premium <= -1": ("p", lambda x: x <= -1), "market premium >= +1": ("mp", lambda x: x >= 1), "market premium <= -1": ("mp", lambda x: x <= -1),
           "DVOL up 5%+ in 4h": ("v4", lambda x: x >= 5), "DVOL in top 10% of 30 days": ("v30", lambda x: x >= .9)}


def against(d, m, name, fam, need, **p):
    """The rule (rows m of d) next to the plain fall with as many trades."""
    t = O.single(d[m]); y, L = O.plain(d, len(t)); return X.show(fam, name, t, y, p | dict(plain_level=round(L, 3)), need=need, note=f"plain fall {L:.2f} | {X.by_year(t)}")


def by_count(d, x, n):
    """Level of x that gives n trades (counts only)."""
    lo, hi = float(np.nanmin(x)), float(np.nanmax(x))
    for _ in range(26):
        mid = (lo + hi) / 2
        if len(O.single(d[x >= mid])) > n: lo = mid
        else: hi = mid
    return lo


if __name__ == "__main__":
    what = sys.argv[1]; f = X.falls(side=1, least=.5); f = f[(f["T"] == -1) if what == "down" else (f["T"] >= 0)].reset_index(drop=True); fam = "4 downtrend" if what == "down" else "1 crash"
    if what == "sum":
        for r in sys.argv[2:]:
            top = 25 if r[0] == "v" else 8; d = f[np.isfinite(f[r])].reset_index(drop=True); q = columns(O.single(d[d["size"] >= .75]), r, 1); (sx, ss, _), _ = ols(q, ["x", "s", "mix"]); w = sx / ss
            x = d["size"] - .35 * (d["T"] == 0) + w * np.clip(d[r], -top, top); print(f"{r}: one unit of the reading is worth {w:+.3f} daily ATRs of fall (straight line through the trades: {sx:+.4f} R and {ss:+.3f} R)")
            for L in (1.25,): n = len(O.single(d[O.level(d, L)])); lo = by_count(d, x, n); against(d, x >= lo, f"fall + weight x {r}, as many as fall {L}", fam, r, weight=float(w), reading=r, level=round(lo, 3))
        raise SystemExit
    need = {"down": ("mp", "v30"), "up": ("p", "mp", "v30")}[what]; need = [r for r in need if len(sys.argv) < 3 or r in sys.argv[2:]]
    for r in need:
        d = f[np.isfinite(f[r])].reset_index(drop=True); print(f"rows with {r}: {X.years(r):.1f} coin-years")
        for L in (.75, 1.25, 1.6): t = O.single(d[O.level(d, L)]); X.show("yardstick", f"{what} plain fall {L}, rows with {r}", t, None, dict(level=L, trend=what), need=r, note=X.by_year(t))
    print()
    for L in (.75, 1.25):
        for name, (r, rule) in FILTERS.items():
            if (r if r != "v4" else "v30") not in need: continue
            d = f[np.isfinite(f[r])].reset_index(drop=True); against(d, O.level(d, L) & rule(d[r]), f"{'down: ' if what == 'down' else ''}fall {L}, {name}", fam, r, level=L, reading=r, trend=what)
        print()
