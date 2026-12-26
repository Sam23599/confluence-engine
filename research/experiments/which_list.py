"""Which markets belong on the list once funding is paid: the largest coins alone, or with gold and silver?

Written on 26 December 2026 before the first run. Version 2.4 put gold and silver in the places of ADA and LINK. Two things were wrong with that comparison: it left out
funding, which takes half of the profit on gold and silver (what_is_left.py), and it never looked at the six coins alone. There the six coins alone did about as well. But
those six were picked in 2026, so here the lists are the ones known at the time: the coins with the largest turnover of the December before, as in by_turnover.py, on
futures prices and after the funding that was really paid, 2021 to 2026, valued every hour. Gold and silver at 0.06% costs, longs pay 0.01% every 8 hours before 2026
(`gold=0.005` for half of that) and the real funding after.

Every list risks 0.1% per trade. More markets earn and fall more, so the lists are compared at the same deepest fall: yearly result if the risk were set so that the
deepest fall is 6%.
Decision: gold and silver stay default markets only if they improve the six largest coins by that measure. If not, they become optional.
    python -m experiments.which_list [gold=0.005]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import lab
from evaluate import MS
from experiments.by_turnover import universe
from experiments.turnover_futures import DIR, job as coin_year
from experiments.what_is_left import METALS, job as metal

H = 3_600_000; LO, HI = MS("2021-01-01") // H, MS("2027-01-01") // H; YEARS = range(2021, 2027)


def coin(j):
    """Hourly changes of value, in R, of one coin in one year."""
    s, y, place = j; x = np.zeros(HI - LO); q = coin_year(j)
    if "funded" not in q: return j, x
    z = np.load(os.path.join(DIR, f"{s}_{y}.npz")); T, C = z["t"], z["c"]
    for t in q.itertuples():
        a, b = np.searchsorted(T, [t.t_in, t.t_out]); h = np.r_[T[a:b], t.t_out] // H - LO; ok = (h >= 0) & (h < HI - LO)
        np.add.at(x, h[ok], t.size * np.diff(np.r_[0.0, (C[a:b] - t.entry) * t.dir / abs(t.ref - t.stop), t.funded])[ok])
    return j, x


def account(x, risk):
    eq = np.cumprod(1 + risk / 100 * x); top = np.maximum.accumulate(np.r_[1.0, eq])[1:]; return eq, 1 - eq / top


if __name__ == "__main__":
    L = [(s, y, i + 1) for y, c in universe().items() if y in YEARS for i, s in enumerate(c[:10])]; coins = lab.pmap(coin, L, 6); extra = np.zeros(HI - LO)
    for _, curves, _ in lab.pmap(metal, list(METALS), 2):
        for w, h, inc in curves["with funding"]: i = np.asarray(h, "int64") - LO; ok = (i >= 0) & (i < HI - LO); np.add.at(extra, i[ok], w * inc[ok])
    year = pd.to_datetime(np.arange(LO, HI) * H, unit="ms").year.to_numpy(); print(f"{'':28s}" + "".join(f"{y:>8d}" for y in YEARS) + "   average   deepest fall   average at a deepest fall of 6%")
    for n in (2, 3, 6, 8, 10):
        base = sum(x for (s, y, p), x in coins if p <= n)
        for name, x in ((f"{n} largest coins", base), ("  with gold and silver", base + extra)):
            eq, fall = account(x, .1); end = [1.0] + [eq[year == y][-1] for y in YEARS]; r = [100 * (b / a - 1) for a, b in zip(end, end[1:])]
            lo, hi = .001, 5.0
            for _ in range(40): mid = (lo + hi) / 2; lo, hi = (mid, hi) if account(x, mid)[1].max() < .06 else (lo, mid)
            eq6 = account(x, lo)[0]; end = [1.0] + [eq6[year == y][-1] for y in YEARS]; r6 = np.mean([100 * (b / a - 1) for a, b in zip(end, end[1:])])
            print(f"{name:28s}" + "".join(f"{v:+8.1f}" for v in r) + f"{np.mean(r):+10.1f}{100 * fall.max():15.1f}{r6:+15.1f}  (risk {lo:.2f}%)")
    eq, fall = account(extra, .1); end = [1.0] + [eq[year == y][-1] for y in YEARS]; r = [100 * (b / a - 1) for a, b in zip(end, end[1:])]; print(f"{'gold and silver alone':28s}" + "".join(f"{v:+8.1f}" for v in r) + f"{np.mean(r):+10.1f}{100 * fall.max():15.1f}")
