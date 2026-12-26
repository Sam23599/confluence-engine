"""Breakdowns behind the conclusions; nothing here is a new variant, so nothing is written to the registry.

    python smartmoney_checks.py
1. price   edge of every setup in hundredths of a percent of price: wider stops dilute the cost, they do not add edge
2. limit   setup A with v1's limit order: the signals that never come back to the limit are the winners
3. later   strict placebo for setup A at market on 1h: the same coin and side entered 1 to 48 hours later
4. tail    how much of the result comes from a handful of trades
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab, EXITS, load, view
from smartmoney_final import signals, SLOW, Y23


def closed(t): return t[t.filled & (t.why != "END")]


def price():
    for tf in ("1h", "15m", "5m"):
        e = load(tf); e = e[(e.riskATR >= .4) & (e.riskATR <= 3) & (e.entry_as == "v1")]
        for x in EXITS:
            r = []
            for k in "ABCD":
                t = closed(view(e[e.trig == k], x))
                if len(t):
                    v = 1e4 * t.gross * t.riskpct
                    se = np.sqrt(((v - v.mean()).groupby(t.t // lab.WEEK).sum() ** 2).sum()) / len(t)
                    r.append(f"{k} {v.mean():+7.1f} (+-{se:.1f})")
            print(f"  {tf:4s}{x:11s} before costs of 14:  " + "   ".join(r))


def limit():
    for tf, x in (("1h", "c3_t5c"), ("15m", "h3_t5h"), ("5m", "h3_t5h")):
        e = load(tf); e = e[(e.trig == "A") & (e.riskATR >= .4) & (e.riskATR <= 3)]
        m = view(e[e.entry_as == "market"], x).merge(view(e[e.entry_as == "v1"], x)[["sym", "i", "dir", "filled", "net"]], on=["sym", "i", "dir"], suffixes=("", "_lim"))
        m = closed(m); f, u = m[m.filled_lim], m[~m.filled_lim]
        print(f"  {tf}: limit filled {100 * len(f) / len(m):.0f}% of the time. Bought at the close instead: {f.net.mean():+.2f} R if price came back to the limit, {u.net.mean():+.2f} R if it did not")


def later():
    A, P = {5: [], 7: []}, {5: [], 7: []}
    for k, s in enumerate(lab.MAJORS):
        b = lab.bars(s, "1h"); e, a, _ = signals(b, "1h"); rng = np.random.default_rng(900 + k)
        p = pd.concat([e.assign(i=e.i + rng.integers(1, 49, len(e))) for _ in range(4)]); p = p[p.i < len(b["c"]) - 2]
        i = p.i.to_numpy(); p["sl"] = b["c"][i] - p.dir * 3 * a[i]
        for tl in A:
            A[tl].append(lab.simulate(b, e, SLOW(tl))); P[tl].append(lab.simulate(b, p, SLOW(tl)))
    for tl in A:
        x, y = pd.concat(A[tl]), pd.concat(P[tl])
        for nm, w in (("all", lambda z: z), ("2020-22", lambda z: z[z.t < Y23]), ("2023-24", lambda z: z[z.t >= Y23])):
            print(f"  trail {tl}, {nm}: signal minus later entry {lab.diff(w(x), w(y))}")
    t = closed(lab.one_at_a_time(pd.concat(A[7]))).net.sort_values(ascending=False)
    print(f"4. tail\n  trail 7: {len(t)} trades, {t.sum():.0f} R in total, best 10 trades {t[:10].sum():.0f} R, best 1% {t[:len(t) // 100].sum():.0f} R; "
          f"per trade {t.mean():+.3f}, without the best 10 {t[10:].mean():+.3f}, capped at 10 R {t.clip(upper=10).mean():+.3f}, median {t.median():+.2f}")


if __name__ == "__main__":
    for nm, fn in (("1. price", price), ("2. limit", limit), ("3. later", later)):
        print(nm); fn()
