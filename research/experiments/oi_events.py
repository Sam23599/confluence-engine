"""Question 4: open interest drops sharply within 15, 30 or 60 minutes. Trade against the price move of that window.
    python -m experiments.oi_events count      how many events each size gives (no results), used to set SIZES
    python -m experiments.oi_events            the test on discovery

Event: at a 5-minute close, open interest has changed by z <= -size over the window (z = change / the coin's usual change over that span). Price fell in the
window: buy. Price rose: short. Next open, stop 1.5 x 1h ATR, out after 1 or 4 hours. One trade at a time per coin and side.
"small move" = price moved less than 1.25 daily ATRs in 4 hours, so the known crash rule would not have acted.
Yardstick 1: the plain price move of the same window in 1h ATRs, with the level that gives as many trades (same rows, open interest ignored).
Yardstick 2: random entries of the same side, trends and exits."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from evaluate import PARTS
from experiments import oi_core as O

SIZES = {"15m": (12, 20), "30m": (9, 15), "1h": (7, 11)}            # about 100 and 25 events a year per coin, both sides together (set by counts)
LEAST = {"15m": .7, "30m": .9, "1h": 1.2}                                # smallest price move kept for yardstick 1, in 1h ATRs


def move(k, w):
    """Price move over the window against the side that would be traded, in 1h ATRs: positive = price fell."""
    c = k["b"]["c"]; return (lab.shift(c, O.SPANS[w]) - c) / k["U"]


def _count(j):
    sym, w = j; k = O.coin(sym); m = move(k, w); z = k["z" + w]; live = k["live"] & np.isfinite(z); out = {}
    for s in (4, 6, 8, 10, 12, 15, 18, 22, 27):
        for side in (1, -1):
            i = np.flatnonzero(live & (z <= -s) & (side * m > 0)); n = int(O._free(np.zeros(len(i), np.int64), i, i + 12).sum()); out[w, s, "buy" if side == 1 else "short"] = n
    return out


def _table(j):
    sym, part, w, side, hold = j; k = O.coin(sym, part); m, z = side * move(k, w), k["z" + w]; k = k | dict(m=m, z=z)
    i = np.flatnonzero(k["live"] & np.isfinite(z) & (m > 0) & ((m >= LEAST[w]) | (z <= -SIZES[w][0]))); return O.take(k, i, side, hold_h=hold, keep=["T", "fall", "m", "z"])


def table(w, side, hold, part="discovery"):
    d = pd.concat(lab.pmap(_table, [(s, part, w, side, hold) for s in PARTS[part][1]], 5), ignore_index=True); return d.sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def same_number(d, col, n, lo, hi):
    for _ in range(22):
        mid = (lo + hi) / 2
        if len(O.single(d[d[col] >= mid])) > n: lo = mid
        else: hi = mid
    return O.single(d[d[col] >= lo]), lo


if __name__ == "__main__":
    if sys.argv[1:] == ["count"]:
        r = pd.DataFrame(lab.pmap(_count, [(s, w) for w in O.SPANS if w in SIZES for s in lab.MAJORS], 5)); n = (r.sum() / O.coin_years()).round(1); n.index = pd.MultiIndex.from_tuples(n.index); print(n.unstack(1).to_string()); raise SystemExit
    rnd = {(side, h): O.random_entries("discovery", side, hold_h=h, draws=10) for side in (1, -1) for h in (1, 4)}
    for (side, h), r in rnd.items():
        lab.trial("oi yardstick", f"random {'buys' if side == 1 else 'shorts'} any trend, {h}h", r[r.draw == 0], dict(mean_of_10=r.net.mean()), quiet=True)
        print(f"random {'buys ' if side == 1 else 'shorts'} {h}h: net {r.net.mean():+.3f} gross {r.gross.mean():+.3f} | by daily trend " + ", ".join(f"{int(t):+d}: {g.net.mean():+.3f}" for t, g in r.groupby("T")))
    for w in SIZES:
        for side in (1, -1):
            for h in (1, 4):
                d = table(w, side, h)
                for s in SIZES[w]:
                    for nm, m in (("", d.z <= -s),) + ((("small move, ", (d.z <= -s) & (side * d.fall < 1.25)),) if w == "1h" else ()):
                        t = O.single(d[m]); y, L = same_number(d if not nm else d[side * d.fall < 1.25], "m", len(t), .3, 12)
                        O.show("oi 4 events", f"OI {w} z<=-{s} {nm}{'buy' if side == 1 else 'short'} {h}h", t, y, dict(window=w, size=s, side=side, hold=h, small=bool(nm)),
                               note=f"move {L:.2f} | gross {t.gross.mean():+.3f} | trend up/mixed/down " + "/".join(f"{t.net[t['T'] == q].mean():+.2f}" for q in (1, 0, -1)))
        print()
