"""Stage 4 (1h chart): how wide should the trail be, and does the lookback plateau hold with it?

The filter stage showed that nothing about the breakout candle matters much, while a wider trail does. This fills in the
outer cells of the stop x trail surface, repeats the lookback check with stop 3 / trail 8, and measures random entries
(with the 4h trend, and at any time) with exactly that exit.   python breakout_exits.py
"""
import numpy as np
import pandas as pd
import breakout_core as B
import lab

X = dict(unit="1h", stop=3.0, trail=8.0)
r = lambda lb=20, **k: {**dict(lb=lb, tr4=0.9, **X), **k}
SURF = {"20d stop 3 trail 12": r(trail=12.0), "20d stop 5 trail 12": r(stop=5.0, trail=12.0), "20d stop 3 trail 16": r(trail=16.0),
        "20d stop 1.5 trail 4 (4h ATR)": r(unit="4h", stop=1.5, trail=4.0)}
LOOK = {f"{lb}d stop 3 trail 8": r(lb) for lb in (3, 5, 10, 30, 40)}
RND = {"random with-trend stop 3 trail 8": dict(tr4=0.9, **X)}


def anytime(sym):
    b, D = B.coin(sym, "1h")
    rng = np.random.default_rng(200 + lab.MAJORS.index(sym))
    i = np.sort(rng.choice(np.arange(D["start"], len(b["c"]) - 2), 3000, replace=False))
    return B.finish(b, D["atr_1h"], i, rng.choice([1, -1], len(i)), X, single=False).assign(vid="any time stop 3 trail 8")[B.KEEP]


def cap(t, k=10):
    f = t[t.why != "END"]; return f.net.clip(upper=k).mean()


if __name__ == "__main__":
    A = pd.concat(lab.pmap(anytime, lab.MAJORS, 2), ignore_index=True)
    T = pd.concat([B.run("1h", {**SURF, **LOOK}, "exits2", RND), A], ignore_index=True)
    T.to_parquet(B.OUT + "/exits2_1h.parquet")
    B.report(T, {**SURF, **LOOK, **RND, "any time stop 3 trail 8": X}, "1h", "wide trail")
    F = pd.read_parquet(B.OUT + "/filters_exits_trend_candle_market_entry_1h.parquet")
    c = F[F.vid == "stop 3 trail 8"].assign(vid="20d stop 3 trail 8")          # counted before
    T = pd.concat([T, c], ignore_index=True)
    print("\nwins capped at 10R, and the gap to random entries with the same exit (all | long | short)")
    side = lambda t, d: t if d == 0 else t[t.dir == d]
    for v in [f"{lb}d stop 3 trail 8" for lb in (3, 5, 10, 20, 30, 40)] + list(SURF) + list(RND) + ["any time stop 3 trail 8"]:
        t = T[T.vid == v]; o = []
        if v in LOOK or v == "20d stop 3 trail 8":
            for nm, ref in (("with-trend", list(RND)[0]), ("any time", "any time stop 3 trail 8")):
                q = [lab.diff(side(t, d), side(T[T.vid == ref], d)) for d in (0, 1, -1)]
                o.append(nm + " " + " | ".join(f"{z['diff']:+.3f} [{z['lo']:+.2f},{z['hi']:+.2f}] p{z['p_better']:.2f}" for z in q))
        print(f"{v:36s} capped {cap(t):+.3f}  " + "  ##  ".join(o), flush=True)
