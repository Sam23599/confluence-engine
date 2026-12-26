"""Question 6: long/short ratio of all accounts, of top traders, and the taker buy/sell ratio, as filter and as trigger.   python -m experiments.oi_ratios

All ratios are read as their rank in the coin's last 30 days (0 = lowest, 1 = highest), because their usual level differs by coin and drifts.
acc = accounts that are long / accounts that are short (the crowd); topv = long/short size of the top traders; tak1h = taker buying / selling of the last hour.
Filters on crash buys (daily trend up or mixed) and on shorts after a rise (any trend); yardstick: plain moves with as many trades on rows with a valid ratio.
Triggers: trade against an extreme (highest or lowest 1%, takers 0.5%) with nothing else; yardstick: random entries with the same side and exits."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from experiments import oi_core as O
from experiments.oi_squeeze import same_number


def _extreme(j):
    sym, part, col, lim, side, hold = j; k = O.coin(sym, part); x = k[col]; i = np.flatnonzero(k["live"] & np.isfinite(x) & ((x >= 1 - lim) if side == -1 else (x <= lim))); return O.take(k, i, side, hold_h=hold, keep=["T", "fall", col])


if __name__ == "__main__":
    f = O.falls(side=1, least=.5); f = f[f["T"] >= 0]; r = O.falls(side=-1, least=.5)
    print("crash buys, daily trend up or mixed")
    for c, lim in (("acc", .5), ("acc", .25), ("tak1h", .1)):
        d = f[np.isfinite(f[c])].reset_index(drop=True)
        for L in (1, 1.25): t = O.single(d[O.level(d, L) & (d[c] <= lim)]); y, l = O.plain(d, len(t)); O.show("oi 6 ratios", f"fall {L}, {c} rank <= {lim}", t, y, dict(level=L, ratio=c, rank=lim, side=1), note=f"plain fall {l:.2f}")
    print("shorts after a rise, any daily trend")
    for c, lim in (("acc", .75), ("acc", .9)):
        d = r[np.isfinite(r[c])].reset_index(drop=True)
        for L in (1, 1.25): t = O.single(d[(d["size"] >= L) & (d[c] >= lim)]); y, l = same_number(d, len(t)); O.show("oi 6 ratios", f"rise {L}, {c} rank >= {lim}, short", t, y, dict(level=L, ratio=c, rank=lim, side=-1), note=f"plain rise {l:.2f} | gross {t.gross.mean():+.3f}")
    print("triggers: against the extreme")
    for h in (1, 4, 24):
        rnd = {s: O.random_entries("discovery", s, hold_h=h, draws=5) for s in (1, -1)}
        for c, lim in (("acc", .01), ("topv", .01), ("tak1h", .005)):
            if (h == 1) != (c == "tak1h") and h != 4: continue
            for s in (1, -1):
                t = O.single(pd.concat(lab.pmap(_extreme, [(q, "discovery", c, lim, s, h) for q in lab.MAJORS], 5), ignore_index=True).sort_values(["sym", "i"], kind="stable"))
                O.show("oi 6 ratios", f"{c} {'lowest' if s == 1 else 'highest'} {100 * lim:.1f}% -> {'buy' if s == 1 else 'short'} {h}h", t, rnd[s], dict(ratio=c, extreme=lim, side=s, hold=h), note=f"gross {t.gross.mean():+.3f}")
