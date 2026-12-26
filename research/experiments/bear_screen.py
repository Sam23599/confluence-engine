"""Bear family, step 1: coarse screen on 15m of the six ideas. The grids were written down before the first result.
Each variant is printed next to random entries in the same regime, on the same side and with the same exits.

    python bear_screen.py [bigfall mixed rebound stall failed breakdown]      (default: all)
"""
from bear_core import *

SIDE = {1: "long", -1: "short"}


def yardsticks(tf, exits=("X4", "X12", "X24")):
    V = [dict(name=f"random {SIDE[d]} {reg} {ex}", rule="random", p=dict(reg=reg), dir=d, ex=ex)
         for reg in ("down", "mixed") for d in (1, -1) for ex in exits]
    return V, {(reg, d, ex): f"random {SIDE[d]} {reg} {ex}" for reg in ("down", "mixed") for d in (1, -1) for ex in exits}


def v(name, rule, p, d, ex, reg): return dict(name=f"{name} {SIDE[d]} {ex}", rule=rule, p=p, dir=d, ex=ex, yard=f"random {SIDE[d]} {reg} {ex}")


TWO = ("X4", "X12")
GRID = dict(
    bigfall=[v(f"fall {k}D/{h}h {reg}", "fall", dict(look=h, k=k, reg=reg), 1, ex, reg)
             for reg in ("down", "mixed") for h, k in ((4, 1.0), (4, 1.25), (4, 1.75), (24, 1.75), (24, 2.5)) for ex in TWO],
    mixed=[v(f"fall {k}D/{h}h mixed", "fall", dict(look=h, k=k, reg="mixed"), 1, ex, "mixed") for h, k in ((4, .8), (24, 1.0)) for ex in TWO]
        + [v(f"rise {k}D/{h}h mixed", "rise", dict(look=h, k=k, reg="mixed"), -1, ex, "mixed") for h, k in ((4, .8), (4, 1.25), (24, 1.0), (24, 1.5)) for ex in TWO],
    rebound=[v("after fall 1D/4h at once", "fall", dict(look=4, k=1.0, reg="down"), -1, ex, "down") for ex in TWO]
        + [v(f"after fall 1D/4h, {int(100 * f)}% won back", "rebound", dict(frac=f), -1, ex, "down") for f in (.38, .5, .62) for ex in TWO]
        + [v(f"after fall 1D/4h, {w}h later", "rebound", dict(wait=w), -1, ex, "down") for w in (2, 4, 8) for ex in TWO],
    stall=[v(f"rise {k}D/{h}h, close < {tf} EMA20", "stall", dict(look=h, k=k, tf=tf), -1, ex, "down")
           for h, k in ((4, .5), (4, 1.0), (24, 1.0), (24, 1.5)) for tf in ("15m", "1h") for ex in TWO]
        + [v("rise 1.0D/24h at once", "rise", dict(look=24, k=1.0, reg="down"), -1, "X12", "down")],
    failed=[v(f"failed rally at {tf} EMA{e}", "failed", dict(tf=tf, ema=e), -1, ex, "down") for tf in ("1h", "4h") for e in (50, 200) for ex in TWO],
    breakdown=[v(f"break of {h}h range <= {w}D", "breakdown", dict(hours=h, tight=w), -1, ex, "down")
               for h, w in ((6, .3), (12, .4), (12, .6), (24, .6), (24, .85)) for ex in TWO])


if __name__ == "__main__":
    f = f"{OUT}/yard_15m.pkl"; yard = pd.read_pickle(f) if os.path.exists(f) else run("yard", "15m", yardsticks("15m")[0], family="bear-yardstick")
    for idea in sys.argv[1:] or list(GRID):
        print(f"\n#### {idea}", flush=True); run(f"s1 {idea}", "15m", GRID[idea], yard=yard)
    print("\nvariants:", {k: len(g) for k, g in GRID.items()}, sum(len(g) for g in GRID.values()))
