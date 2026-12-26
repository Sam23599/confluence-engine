"""Questions 1 and 2: crash buys with a drop of open interest, against the plain fall with the same number of trades.
    python -m experiments.oi_crash up          daily trend up or mixed (the scalp's own ground)
    python -m experiments.oi_crash down        full daily downtrend

plain   fall >= L (L + 0.35 in a mixed trend)
filter  the same fall, but only when open interest also dropped by at least so many % in 1 or 4 hours (or, turned around, did not drop)
sum     fall + w x drop of open interest over 4 hours in %, buy when the sum passes a level: a larger drop makes up for a smaller fall
The yardstick next to each rule is the plain fall on the same rows with the level set so that it makes the same number of trades."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from experiments import oi_core as O


def against(d, m, name, fam, **p):
    """The rule (rows m of d) next to the plain fall with as many trades."""
    t = O.single(d[m]); y, L = O.plain(d, len(t)); return O.show(fam, name, t, y, p | dict(plain_level=round(L, 3)), note=f"plain fall {L:.2f}")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "up"; f = O.falls(side=1, least=.5); f = f[(f["T"] >= 0) if what == "up" else (f["T"] == -1)]; f = f[np.isfinite(f.d1h) & np.isfinite(f.d4h) & np.isfinite(f.z1h) & np.isfinite(f.z4h)].reset_index(drop=True)
    fam = "oi 1 crash" if what == "up" else "oi 2 downtrend"; r = O.random_entries("discovery", 1, (1, 0) if what == "up" else (-1,)); one = r[r.draw == 0]
    print(f"{what}: random buys, average of 20 draws {r.net.mean():+.3f} R, gross {r.gross.mean():+.3f}, {len(r) / 20 / O.coin_years():.0f} trades a year per coin; week t of all draws {r.net.mean() / (O.versus(r, r.assign(net=0.))['see'] / 3):+.1f}")
    lab.trial("oi yardstick", f"random buys {what}", one, dict(mean_of_20=r.net.mean()), quiet=True)
    for L in (.6, .75, 1, 1.25, 1.6, 2): O.show("oi yardstick", f"plain fall {L}{' / %.2f' % (L + .35) if what == 'up' else ''}", O.single(f[O.level(f, L)]), None, dict(level=L, trend=what))
    print()
    for L in (.75, 1, 1.25):
        base = O.level(f, L)
        for c, k in (("d4h", 4), ("d4h", 8), ("d1h", 2), ("d1h", 4)): against(f, base & (f[c] <= -k), f"fall {L}, OI {c[1:]} down {k}%+", fam, level=L, reading=c, k=k, trend=what)
        against(f, base & (f.d4h > 0), f"fall {L}, OI 4h up", fam, level=L, reading="d4h > 0", trend=what)
    print()
    drop = np.clip(-f.d4h, -10, 20)
    for w in (.05, .1):
        for n in (300, 600, 1000):
            x = f["size"] + w * drop - .35 * (f["T"] == 0); lo, hi = 0., 9.                               # level that gives n trades (counts only)
            for _ in range(24):
                mid = (lo + hi) / 2
                if len(O.single(f[x >= mid])) > n: lo = mid
                else: hi = mid
            against(f, x >= lo, f"fall + {w} x OI drop 4h >= {lo:.2f}", fam, weight=w, level=round(lo, 3), trend=what)
