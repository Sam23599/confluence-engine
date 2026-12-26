"""Session breakouts on gold, silver and oil, step 2: do the filters named before the first run help, and does a longer trade help?

Step 1 (metals_sessions.py) showed a small move in the direction of nearly every break, 0.01 to 0.06% of the price, about as large as the costs.
The highs and lows of the last 5 and 20 days had the largest. Asked here, each question for all four markets and both halves:
    filters    size of the range, trend of 1 and 20 days, yesterday's range, size of a normal day in % (costs weigh less when days are large)
    distance   stop orders at a multiple of a normal day away from the price at a fixed time, instead of at the edge of a range
    hold       breaks of the 5- and 20-day high or low, held until the evening, the next morning or the next evening in India, with closer stops

Came out: the filter that helps every kind of range in both halves is a quiet day before: +0.10 to +0.21 R before costs, against -0.03 to +0.02 R after a wide day.
The 20-day trend helps a little.
Moves of a fixed size away from the open make -0.07 to +0.03 R. Holding until the next day is no better than closing in the evening.

    python -m experiments.metals_sessions_filters [filters] [distance] [hold]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M
from experiments.metals_sessions import HALF, TAG, at, days, look, orders, pit, lab

BASE = {"Asia": dict(a=60, z=600, last=840), "London 60": dict(a=600, z=660, last=840), "pit 60": dict(a="pit", z="pit60", last=1140),
        "yesterday": dict(prev=1, start=600, last=1140, stop=("atr", .5)), "5 days": dict(prev=5, start=600, last=1140, stop=("atr", .5)), "20 days": dict(prev=20, start=600, last=1140, stop=("atr", .5))}


def part(name, t, k):
    """A part of a trade table that was run already: counted as a variant of its own."""
    x = t[k]; s = M.summary(TAG + name, x, show=False)
    if not s: return
    a = x.t < HALF; g = "  ".join(f"{m[:3]} {y.gross[y.t < HALF].mean():+.2f}/{y.gross[y.t >= HALF].mean():+.2f}" for m, y in x.groupby("sym")); mv = ((x.exit - x.entry) * x.dir / x.entry * 100).groupby(x.sym).mean()
    print(f"   {name:34s} n {s['n']:5d}  net {s['avg']:+.3f} t {s['t']:+.1f}  gross {s['gross']:+.3f} ({x.gross[a].mean():+.2f}/{x.gross[~a].mean():+.2f})  years {s['years']:5s} | {g} | move % " + " ".join(f"{v:+.2f}" for v in mv), flush=True)


def distance(b, anchor=600, k=.5, stop=1., last=1140, out=1200, tp=None, side="both", trend=20):
    """Buy stop k normal days above and sell stop k normal days below the price at a fixed time, stop loss `stop` times that distance away."""
    m = pit(b) if anchor == "pit" else anchor; d, H, L, C, A = days(b); i, end = at(b, d, m), at(b, d, out) if out < 1440 else np.append(at(b, d[1:], out - 1440), len(b["t"])); c1 = lab.shift(C, 1); e = np.sign(c1 - lab.shift(C, 1 + trend))
    ok = np.isfinite(A) & (i > 0) & (i < len(b["t"])); ok[ok] = b["t"][i[ok]] <= (d[ok] * M.DAY + (m + 10) * 60_000); o = b["c"][np.maximum(i, 1) - 1]; rows = []          # the last price before the orders are placed
    for s in (1, -1):
        q = ok & ((e == s) if side == "with" else True); x = o + s * k * A; rows.append(pd.DataFrame(dict(i=i, dir=s, kind=1, px=x, sl=x - s * k * stop * A, tp=x + s * k * stop * A * tp if tp else np.nan, last=at(b, d, last) - 1, out=end))[q])
    q = pd.concat(rows, ignore_index=True); return q[(q["last"] >= q.i) & (q.out > q["last"])].sort_values("i", kind="stable").reset_index(drop=True)


if __name__ == "__main__":
    ask = sys.argv[1:] or ["filters", "distance", "hold"]
    if "filters" in ask:
        for n, k in BASE.items():
            t = look(f"{n}, base", **{"out": 1200, **k}); print()
            if "days" not in n:
                lo, hi = (.7, 1.) if n == "yesterday" else t.w.quantile([1 / 3, 2 / 3]).round(1)
                for m, q in ((f"range below {lo} days", t.w < lo), (f"range {lo} to {hi} days", (t.w >= lo) & (t.w < hi)), (f"range above {hi} days", t.w >= hi)): part(f"{n}, {m}", t, q)
            for m, q in (("with 20-day trend", t.t20 > 0), ("against 20-day trend", t.t20 < 0), ("with yesterday's move", t.t1 > 0), ("against yesterday's move", t.t1 < 0), ("yesterday below 0.7 days", t.yday < .7), ("yesterday above 1 day", t.yday >= 1),
                         ("normal day below 1.5%", t.vol < 1.5), ("normal day 1.5 to 2.5%", (t.vol >= 1.5) & (t.vol < 2.5)), ("normal day above 2.5%", t.vol >= 2.5), ("long", t.dir > 0), ("short", t.dir < 0)): part(f"{n}, {m}", t, q)
    if "distance" in ask:
        for a in (60, 600, "pit"):
            for k in (.25, .5, .75, 1.): look(f"distance {k} days from the price at {a}, out 1200", fn=distance, anchor=a, k=k, stop=1. if k > .3 else 2.)
    if "hold" in ask:
        for p in (1, 5, 20):
            for out in (1200, 1440 + 330, 1440 + 1200):
                for st in (.25, .5, 1.): look(f"{p}-day high/low from London, stop {st} days, out {out}", prev=p, start=600, last=1140, out=out, stop=("atr", st))
