"""Shorts study, part 3: when to short. The exits stay as in the rule, a condition on the signal candle is added. Discovery, 1h.

    python shorts_filters.py

Each condition is tried on all four rules and on random shorts with the exits of the 20-day breakout (stop 3, trail 8 ATR of
1h). If random shorts improve as much as the rule does, the condition is a market call and not a better entry; if only the
rule improves, the entry matters. Weeks are resampled for both sides of every comparison.
"""
from shorts_core import *
from shorts_yardstick import pooled

FILTERS = {
    "BTC daily down": lambda R: R["bd"] == -1,
    "BTC 4h down": lambda R: R["bh4"] == -1,
    "BTC 4h and daily down": lambda R: (R["bh4"] == -1) & (R["bd"] == -1),
    "own daily down": lambda R: R["d"] == -1,
    "own daily not up": lambda R: np.isfinite(R["d"]) & (R["d"] < 1),
    "30-day change no better than BTC": lambda R: R["rs30"] <= 0,
    "lowest fifth of the 30-day range": lambda R: R["p30"] < 0.2,
    "24h fall below 1 daily ATR": lambda R: R["fall24"] < 1.0,
}

if __name__ == "__main__":
    B = Bench(); T = {}
    ry = lambda t: closed(t).net.sum() / closed(t).groupby("sym").t.agg(lambda x: (x.max() - x.min()) / (365.25 * 86_400_000)).sum()
    base = {n: B.run(B.signals(n, "short"), n, "short") for n in RULES}
    rnd0 = pooled(B, None, "breakout", seeds=5)
    print("SHORTS: net R per trade (trades; difference to the rule without the condition, chance it is better)")
    print(f"{'no condition':36s} " + " | ".join(f"{n[:9]:9s}{closed(base[n]).net.mean():+.2f} ({len(closed(base[n])):4d}               )" for n in RULES) + f" | random {closed(rnd0).net.mean():+.3f}")
    for f, fn in FILTERS.items():
        o, ds = [], []
        for n in RULES:
            t = T[n, f] = B.run(B.signals(n, "short", fn), n, "short")
            lab.trial(FAMILY, f"short {n}, only if {f}", t, dict(rule=n, only_if=f), quiet=True)
            q = lab.diff(t, base[n]); ds.append(q["diff"]); a = closed(t)
            o.append(f"{n[:9]:9s}{a.net.mean():+.2f} ({len(a):4d}; {q['diff']:+.2f} {q['p_better']:.2f})")
        r = pooled(B, fn, "breakout", seeds=5); q = lab.diff(r, rnd0)
        lab.trial(FAMILY, f"random short, only if {f}, exits of breakout", r, dict(yardstick=f, seeds=5), quiet=True)
        print(f"{f:36s} " + " | ".join(o) + f" | mean diff {np.mean(ds):+.3f} | random {closed(r).net.mean():+.3f} ({q['diff']:+.2f} {q['p_better']:.2f})", flush=True)
    print("\nby year, all four rules pooled: net R (trades)")
    for f in [None] + list(FILTERS):
        t = pd.concat([closed(base[n] if f is None else T[n, f]) for n in RULES]); y = pd.to_datetime(t.t, unit="ms").dt.year
        print(f"  {f or 'no condition':36s} " + " ".join(f"{k}: {v.mean():+.2f} ({len(v):3d})" for k, v in t.groupby(y).net) +
              f"   20-22 {t[t.t < CUT].net.mean():+.3f}  23-24 {t[t.t >= CUT].net.mean():+.3f}  weeks {t.t.floordiv(lab.WEEK).nunique()}")
