"""Session breakouts on gold and silver, step 11: how good must the fill be?

The price often runs when a level of several days breaks, and a stop order is filled a little behind it. The bench fills exactly at the level. Asked here, for the rule of
step 7 on gold and silver: what is left with worse fills, and does an order a little INSIDE the level help, because it is filled before everybody else's?

Came out: one candle late leaves +0.08 of +0.15 R (t 1.9), because the price stands 0.05 to 0.07% behind the level after the first five minutes. An order 0.05 to 0.1 normal days inside
the level makes late fills better for every length of the range on gold and silver; on oil it brings nothing. The finalist uses 0.05, about as much as the price runs.
Filled a quarter of the way to the far end of the candle: +0.10 R at the level, +0.12 R inside it.

    late      in at the open of the candle after the break, the harshest reading of "a bit late"
    worse     filled 0.02% or 0.05% behind the order price, at the entry and at the stop
    way       filled a part of the way from the order price to the far end of the candle in which it is filled
    inside    is the order inside the level better for other lengths of the range, in both halves and on oil without its contract jumps, or only where it was found?
    python -m experiments.metals_sessions_fills [worse] [way] [inside]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M
from experiments.metals_sessions import HALF, TAG
from experiments.metals_sessions_maps import trades
from experiments.metals_sessions_robust import SIMPLE

METALS = ["XAUUSD", "XAGUSD"]


def late(t): return pd.concat([M.simulate(M.load(s), pd.DataFrame(dict(i=x.fill_i.astype(int) + 1, dir=x.dir, sl=x.sl, out=x.out))) for s, x in t.groupby("sym")], ignore_index=True)


def worse(t, w): return t.assign(net=t.net - w * (1 + (t.why == 1)) / t.risk)


def line(name, t):
    out = []
    for n, x in (("at the level", t), ("0.02% worse", worse(t, .02)), ("0.05% worse", worse(t, .05)), ("one candle late", late(t))): s = M.summary(f"{TAG}{name}, {n}", x, show=False); out.append(f"{s['avg']:+.3f} t{s['t']:+.1f} {s['years']:>5s}")
    print(f"{name:34s} n {len(t):4d}   " + "   ".join(out), flush=True)


if __name__ == "__main__":
    ask = sys.argv[1:] or ["worse", "way", "inside"]
    if "worse" in ask:
        print(f"{'gold and silver':44s}" + "".join(f"{c:21s}" for c in ("at the level", "0.02% worse", "0.05% worse", "one candle late")))
        for b in (.1, .05, .02, 0., -.02, -.05, -.1, -.15, -.2, -.3): line(f"order {abs(b)} days {'inside' if b < 0 else 'outside'}", trades(markets=METALS, **{**SIMPLE, "buf": b}))
        print()
        for n in (3, 5, 7, 10, 15, 20): line(f"{n} days", trades(markets=METALS, **{**SIMPLE, "prev": n}))
        for q in (.6, .7, .9): line(f"10 days, quiet {q}", trades(markets=METALS, **{**SIMPLE, "quiet": (1, q)}))
        for w in (.75, 1.): line(f"10 days, stop {w}", trades(markets=METALS, **{**SIMPLE, "stop": ("atr", w)}))
    if "way" in ask:
        for b in (0., -.05):
            t = trades(markets=METALS, **{**SIMPLE, "buf": b}); far = np.concatenate([np.where(x.dir > 0, M.load(s)["h"][x.fill_i.astype(int)] / x.px - 1, 1 - M.load(s)["l"][x.fill_i.astype(int)] / x.px) * 100 for s, x in t.groupby("sym", sort=False)])
            for w in (.1, .25, .5): r = M.summary(f"{TAG}order {-b} days inside, filled {w} of the way", t.assign(net=t.net - w * far / t.risk), show=False); print(f"order {-b} days inside, filled {100 * w:.0f}% of the way to the far end of its candle ({w * far.mean():.3f}%): {r['avg']:+.3f} R t {r['t']:+.1f}")
    if "inside" in ask:
        from experiments.metals_sessions_oil import OILS, adjusted, orders
        def both(name, t, u):                                                                              # t at the level, u one candle late
            old = t.t < HALF; a, b = M.summary(f"{TAG}{name}, at the level", t, show=False), M.summary(f"{TAG}{name}, one candle late", u, show=False); return f"{a['avg']:+.3f} t{a['t']:+.1f} ({t.net[old].mean():+.2f}/{t.net[~old].mean():+.2f}) late {b['avg']:+.3f} t{b['t']:+.1f}"
        B = (0., -.05, -.1, -.15); print(f"\n{'after costs (to 2013 / from 2014), and one candle late':58s}" + "".join(f"{('at the level' if b == 0 else f'{-b} days inside'):46s}" for b in B))
        for n in (3, 5, 7, 10, 15, 20): print(f"gold and silver, {n:2d} days{'':34s}" + "".join(f"{both(f'gold and silver, {n} days, inside {-b}', t, late(t)):46s}" for b in B for t in [trades(markets=METALS, **{**SIMPLE, 'prev': n, 'buf': b})]), flush=True)
        for n in (5, 10, 20):
            c = []
            for b in B:
                k = {**SIMPLE, "prev": n, "buf": b}; P = {o: adjusted(o) for o in OILS}; t = pd.concat([M.simulate(P[o], orders(P[o], **k)) for o in OILS], ignore_index=True)
                u = pd.concat([M.simulate(P[o], pd.DataFrame(dict(i=x.fill_i.astype(int) + 1, dir=x.dir, sl=x.sl, out=x.out))) for o, x in t.groupby("sym")], ignore_index=True); c.append(f"{both(f'oil adjusted, {n} days, inside {-b}', t, u):46s}")
            print(f"oil without jumps, {n:2d} days{'':32s}" + "".join(c), flush=True)
