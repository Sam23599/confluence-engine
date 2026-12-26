"""Final check of the surviving rules on the 5m and 15m charts: years, halves, coins, without the best five weeks, and other costs.
A  weekend dip     Saturday / Sunday (UTC), daily uptrend, price fell at least half a daily ATR in 4 hours: buy, 4 hours, stop 1.5 U
B  evening buy     Monday to Friday 21:00 UTC, price at least half a daily ATR above the day's open: buy, 4 hours, stop 2 U
C  fast fall with the smaller size at weekends (1.0 daily ATR on weekdays, 0.5 at weekends) against 1.0 everywhere"""
from intraday_core import *

E = dict(at=21, k=.5, days="week", stop=2.0, unit="U", leave=None, end_gap=0, hold=4, trend=None, side=1)
A = ("A weekend dip .5D", "fall", dict(k=.5, days="weekend"))
B = ("B evening buy 21h .5D", "late", E)
C1, C0 = ("C fast fall 1.0D, weekend .5D", "fall", dict(k=1.0, k_weekend=.5)), ("C0 fast fall 1.0D", "fall", dict(k=1.0))
V = {"5m": [A, B, C1, C0, ("B at 17:00 New York", "late", dict(E, at=17, ny=True)), ("B mirrored: sells, daily trend down", "late", dict(E, trend="D", side=-1))], "15m": [A, B, C1]}


def without_best(t, k=5):
    t = done(t); w = t.t // lab.WEEK; best = t.groupby(w).net.sum().nlargest(k).index
    return f"{t.net.mean():+.3f} -> {t[~w.isin(best)].net.mean():+.3f} (best {k} weeks hold {100 * t[w.isin(best)].net.sum() / t.net.sum():.0f}% of the profit)"


if __name__ == "__main__":
    for tf, W in V.items():
        R = collect(tf, W)
        for name, fn, kw in W:
            t, y = R[name]; s = report(tf, name, t, y, dict(fn=fn, **kw), extra=False); q = done(t)
            print(f"      years {s['by_year']} | 20-22 {m(t, lambda t: YEAR(t) <= 2022)} 23-24 {m(t, lambda t: YEAR(t) > 2022)} | {without_best(t)}")
            print("      coins", {k[:-4]: round(v, 2) for k, v in q.groupby("sym").net.mean().items()}, "| net at cost .10% / .20%:", " / ".join(f"{(q.gross - (q.gross - q.net) * c / lab.COST).mean():+.3f}" for c in (.001, .002)),
                  f"| median {q.net.median():+.2f} exits {q.why.value_counts(normalize=True).round(2).to_dict()} R/yr/coin {s['net'] * s['per_year']:.1f}")
