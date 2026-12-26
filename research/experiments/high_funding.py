"""Should a trade be left out when funding is high at that moment?

Written on 26 December 2026 before the first run. Longs paid 0.05 R per trade in funding on average (turnover_futures.py), and the order form is the place where a trader
could still say no. Against it: funding is highest when everybody is long, and those are the trends that pay for all the losers.

Trades of main 2.3 on the ten largest coins of each year, futures prices, 2021 to 2026, results after the funding really paid. Each trade is sorted by the last rate paid
before its entry, turned into % per 8 hours.
A rule "no longs above 0.03%" (or 0.05%) is worth writing down only if those longs lost money after funding both in 2021 to 2023 and in 2024 to 2026, with at least 50 trades
in each half. The same for shorts below -0.01%, where shorts pay. Anything else: no rule.
    python -m experiments.high_funding"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import lab
from experiments.by_turnover import universe
from experiments.more_coins_2026 import line
from experiments.turnover_futures import DIR, job

H = 3_600_000


def rated(j):
    q = job(j)
    if "funded" not in q: return pd.DataFrame()
    z = np.load(os.path.join(DIR, f"{j[0]}_{j[1]}.npz")); ft, fr = z["ft"], z["fr"]; k = np.searchsorted(ft, q.t_in, side="right") - 1; hours = np.diff(ft, prepend=ft[0] - 8 * H) / H
    return q.assign(net=q.funded, paid=q.net - q.funded, rate=np.where(k >= 0, 100 * fr[k] * 8 / np.clip(np.round(hours[k]), 1, 8), np.nan))


if __name__ == "__main__":
    L = [(s, y, i + 1) for y, c in universe().items() if y >= 2021 for i, s in enumerate(c[:10])]; t = pd.concat(lab.pmap(rated, L, 6), ignore_index=True).dropna(subset=["rate"]); half = np.where(t.year <= 2023, "2021 to 2023", "2024 to 2026")
    for side, d, edges in (("longs", 1, (-9, 0, .0099, .0101, .03, .05, 9)), ("shorts", -1, (-9, -.03, -.01, 0, .0099, .0101, 9))):
        print(f"\n{side}, by the last funding rate before entry (% per 8 hours)")
        for a, b in zip(edges, edges[1:]):
            x = t[(t.dir == d) & (t.rate > a) & (t.rate <= b)]
            if len(x): print(f"  {a if a > -9 else '   ':>7} to {b if b < 9 else '   ':<7} {line(x)} | funding {(x['size'] * x.paid).sum() / x['size'].sum():+.3f} R")
    for name, x in (("longs above 0.03%", t[(t.dir == 1) & (t.rate > .03)]), ("longs above 0.05%", t[(t.dir == 1) & (t.rate > .05)]), ("shorts below -0.01%", t[(t.dir == -1) & (t.rate < -.01)])):
        h = [x[half[x.index.map(t.index.get_loc)] == n] for n in ("2021 to 2023", "2024 to 2026")]; r = [(g["size"] * g.net).sum() / max(g["size"].sum(), 1e-9) for g in h]
        print(f"\n{name}: 2021 to 2023 {r[0]:+.2f} R ({len(h[0])} trades), 2024 to 2026 {r[1]:+.2f} R ({len(h[1])})  ->", "RULE" if all(v < 0 for v in r) and min(len(g) for g in h) >= 50 else "no rule")
