"""Main edition, step 6: can it be simpler, steadier, or long only? And do the levels sit on a plateau?

    python experiments/combine_simplify.py simple | sides | steady | levels
"""
import sys
from combine_core import *
from combine_unions import by_module

BD, ST = ["BO20", "DEEP"], ["SCORE"]
X = dict(stop=5, trail=0, leave=30)
flat = lambda x: np.nan_to_num(x).astype(np.int8)


def flip_of(reading, z=30, stop=5, **p):
    """Always-in rule of any reading on the -100..+100 scale: long at +z, short at -z, out at the opposite level."""
    sg = {K["sym"]: np.where(reading(K) >= z, 1, np.where(reading(K) <= -z, -1, 0)).astype(np.int8) for K in coins()}
    return run(None, sigs=sg, stop=stop, trail=0, leave=lambda K: np.where(reading(K) < -z, 1, np.where(reading(K) > z, -1, 0)).astype(np.int8), **p)


def place(K, *ks):
    """Average place in the ranges of the last k candles, on a scale from -100 (at the lows) to +100 (at the highs)."""
    c, b = K["b"]["c"], K["b"]
    return np.nan_to_num(np.mean([200 * (c - lab.lowest(b["l"], k)) / (lab.highest(b["h"], k) - lab.lowest(b["l"], k)) - 100 for k in ks], axis=0))


def breakout_days(K, days):
    n = days * 24; c, b = K["b"]["c"], K["b"]
    with np.errstate(invalid="ignore"): return (c > lab.shift(lab.highest(b["h"], n), 1)).astype(np.int8) - (c < lab.shift(lab.lowest(b["l"], n), 1)).astype(np.int8)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "simple":
        show("full 4h trend, flip, stop 5", *flip_of(lambda K: 100 * np.nan_to_num(K["T4"])), dict(rule="tr4 flip", stop=5))
        show("place 7d+30d, flip, stop 5", *flip_of(lambda K: place(K, 168, 720)), dict(rule="mean place 168,720", stop=5, z=30))
        show("place 1d+7d+30d, flip, stop 5", *flip_of(lambda K: place(K, 24, 168, 720)), dict(rule="mean place 24,168,720", stop=5, z=30))
        for m in (["BO20"], ["DEEP"], ["BO120", "DEEP"]): show("+".join(m) + " stop 5 score exit", *run(m, **X), dict(modules=m, **X))
    if what == "sides":
        for nm, m in (("SCORE", ST), ("BO20+DEEP", BD)):
            for side, sn in ((1, "long only"), (-1, "short only")): show(f"{nm} stop 5 score exit, {sn}", *run(m, side=side, **X), dict(modules=m, side=side, **X))
            show(f"{nm} stop 5 score exit, shorts in daily downtrend", *run(m, gate=lambda K, d: np.ones(len(K["S"]), bool) if d == 1 else K["D1"] < -.9, **X), dict(modules=m, shorts="daily 3 of 3 down", **X))
    if what == "steady":
        for nm, m in (("BO20+DEEP", BD), ("SCORE", ST)):
            for p in (dict(tp1=1.0, f1=.5), dict(tp1=.75, f1=.5), dict(tp1=1.0, f1=.5, be=1)):
                if nm == "SCORE" and p == dict(tp1=1.0, f1=.5): continue
                show(f"{nm} stop 5 score exit, half at {p['tp1']}R" + (" then even" if "be" in p else ""), *run(m, **X, **p), dict(modules=m, **X, **p))
        show("BO20+DEEP stop 3 trail 8, half at 1R then even", *run(BD, stop=3, trail=8, tp1=1.0, f1=.5, be=1), dict(modules=BD, stop=3, trail=8, tp1=1.0, f1=.5, be=1))
    if what == "levels":
        for z, x in ((20, 20), (40, 40), (50, 50), (30, 15), (30, 45)):
            sg = {K["sym"]: np.where(K["S"] >= z, 1, np.where(K["S"] <= -z, -1, 0)).astype(np.int8) for K in coins()}
            show(f"SCORE enter {z} leave -{x} stop 5", *run(None, sigs=sg, stop=5, trail=0, leave=x), dict(enter=z, leave=x, stop=5))
        for x in (15, 45): show(f"BO20+DEEP stop 5 leave -{x}", *run(BD, stop=5, trail=0, leave=x), dict(modules=BD, stop=5, trail=0, leave=x))
        for d in (10, 30, 40):
            sg = {}
            for K in coins(): a, b = breakout_days(K, d), K["sig"]["DEEP"]; sg[K["sym"]] = np.where(b != 0, b, a).astype(np.int8)
            show(f"BO{d}+DEEP stop 5 score exit", *run(None, sigs=sg, **X), dict(modules=[f"BO{d}", "DEEP"], **X))
