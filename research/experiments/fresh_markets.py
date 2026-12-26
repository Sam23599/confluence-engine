"""A clean test for "breakouts only": do pullbacks earn their keep on markets this project has never touched?

Written on 26 December 2026 before the candles were loaded. Why: on all five sets of new data so far the pullbacks (P) of the main edition were weaker than the
breakouts (B), but that was seen after the fact (two_entries.py). These markets are fresh, and nobody here can trade them, so they are good for nothing but a test.

Data:   eight currency pairs and five stock indices, 1-minute quotes of histdata.com made into hourly candles, 2010 to 2025, closed hours left out.
Rules:  main 2.3 exactly as it is ("both"), and "v2.3 breakouts". Costs for buying and selling: 0.02% on currencies, 0.03% on indices.
Marks:  CONFIRMED = inside main 2.3 the average of B is above that of P, the 90% range of the difference (whole weeks drawn again) is above zero, and breakouts only
        make at least 90% of the total profit of both entries together (or lose less, if both lose).
        REFUTED   = P is at least as good as B.
        Anything else = open.
Then:   confirmed -> pullbacks are switched off by default (version 2.5), because the same result with a third fewer trades is worth more to somebody with little time.
        Refuted or open -> they stay on, and breakouts only stays an option.
Not a question here: whether the main edition makes money on these markets. Nothing is built from that.

Result: OPEN. In the first run breakouts were 0.21 R better than pullbacks (range -0.005 to +0.50), but one single trade of +427 R made most of that: for some weeks of
2023 the source's file of the German index holds another index (prices of 4,400 instead of 16,000). Without the German index, which is how the script runs now:
both entries 0.00 R, breakouts +0.02 R, pullbacks -0.03 R, difference +0.04 R (-0.05 to +0.13), open as well. So pullbacks stay on by default.
On the side: the rules earn nothing on currencies and stock indices.

    python -m experiments.fresh_markets load        about five minutes
    python -m experiments.fresh_markets
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
import lab, engine_v2 as V

PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "EURJPY"]; INDICES = ["SPXUSD", "NSXUSD", "UKXGBP", "JPXJPY"]          # and GRXEUR in the first run, see above
DIR = os.path.join(lab.ROOT, "fresh-markets"); COST = {**dict.fromkeys(PAIRS, .02), **dict.fromkeys(INDICES, .03)}; H = 3_600_000


def load():
    import get_commodities as G
    os.makedirs(DIR, exist_ok=True)
    for s in PAIRS + INDICES:
        path = os.path.join(DIR, s + "_1h.npz")
        if os.path.exists(path): continue
        with ThreadPoolExecutor(4) as ex: parts = [p for p in ex.map(G.year, [(s, y) for y in range(2010, 2026)]) if p is not None and len(p)]
        d = pd.concat(parts).drop_duplicates("t").sort_values("t"); d = d[pd.to_datetime(d.t, unit="ms").dt.dayofweek < 5]; g = d.groupby(d.t // H * H).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size")); g = g[g.n >= 5]
        np.savez_compressed(path, t=g.index.to_numpy(), **{k: g[k].to_numpy() for k in "ohlc"}); print(f"{s}: {len(parts)} years, {len(g)} hours from {pd.to_datetime(g.index[0], unit='ms'):%d %b %Y} to {pd.to_datetime(g.index[-1], unit='ms'):%d %b %Y}", flush=True)


def job(j):
    s, name = j; z = np.load(os.path.join(DIR, s + "_1h.npz")); ch = {k: z[k] for k in "tohlc"} | dict(step=H); t = V.backtest(V.VERSIONS[name], ch, first=lab.WARMUP["1h"], keep_open=True)
    return t.assign(sym=s, net=t.gross - COST[s] / (100 * (t.ref - t.stop).abs() / t.ref))


def mean(t): return float((t["size"] * t.net).sum() / t["size"].sum())


if __name__ == "__main__":
    if "load" in sys.argv: load(); raise SystemExit
    M = PAIRS + INDICES; both, only = (pd.concat(lab.pmap(job, [(s, n) for s in M], 6), ignore_index=True) for n in ("v2.3", "v2.3 breakouts"))
    for title, k in ((f"all {len(M)} markets", M), ("8 currency pairs", PAIRS), (f"{len(INDICES)} stock indices", INDICES)):
        t, u = both[both.sym.isin(k)], only[only.sym.isin(k)]; b, p = t[t.setup == "B"], t[t.setup == "P"]; wk, i = np.unique(t.t // lab.WEEK, return_inverse=True); n = len(wk); w = t["size"].to_numpy(); r = w * t.net.to_numpy(); B = (t.setup == "B").to_numpy()
        S = lambda x, m: np.bincount(i, np.where(m, x, 0), n); draw = np.random.default_rng(1).multinomial(n, np.full(n, 1 / n), 4000); d = draw @ S(r, B) / (draw @ S(w, B)) - draw @ S(r, ~B) / (draw @ S(w, ~B)); lo, hi = np.percentile(d, [5, 95]); T, U = r.sum(), float((u["size"] * u.net).sum())
        print(f"\n{title}: both entries {mean(t):+.3f} R ({len(t)} trades, sum {T:+.0f}) | breakouts in it {mean(b):+.3f} ({len(b)}) | pullbacks in it {mean(p):+.3f} ({len(p)}) | breakouts only {mean(u):+.3f} ({len(u)}, sum {U:+.0f})")
        print(f"   breakouts minus pullbacks {mean(b) - mean(p):+.3f} R, 90% range {lo:+.3f} to {hi:+.3f}")
        if len(k) == len(M): print("   VERDICT:", "CONFIRMED" if lo > 0 and (U >= .9 * T if T > 0 else U >= T) else "REFUTED" if mean(p) >= mean(b) else "open")
    y = lambda t: t.assign(r=t["size"] * t.net).groupby(pd.to_datetime(t.t, unit="ms").dt.year).agg(r=("r", "sum"), w=("size", "sum")); a, c = y(both), y(only); print("\nby year, both / breakouts only: " + "  ".join(f"{k}: {a.r[k] / a.w[k]:+.2f}/{c.r[k] / c.w[k]:+.2f}" for k in a.index))
    print("by market, breakouts / pullbacks: " + "  ".join(f"{s}: {mean(x[x.setup == 'B']):+.2f}/{mean(x[x.setup == 'P']):+.2f}" for s, x in both.groupby("sym")))
