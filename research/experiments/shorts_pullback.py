"""Shorts study, part 7: the one short entry that beat random shorts, taken apart. Discovery data, 1h.

    python shorts_pullback.py

Entry: the coin's daily trend is not up, its 4h trend is at least 2 of 3 up, and an hour closes below the 1h EMA200 while the
hour before closed at or above it. Exits: stop 3, trail 8 ATR of 1h, and out after a fast fall of 1.25 daily ATR in 4 hours.
One part is changed at a time. Every version is compared with random shorts that share its daily condition and its exits.
"""
from shorts_core import *
from shorts_exits import FALL
from shorts_yardstick import pooled

f3 = lambda x: (np.sign(x["c"] - lab.ema(x["c"], 50)) + np.sign(lab.ema(x["c"], 20) - lab.ema(x["c"], 50)) + np.sign(x["c"] - lab.ema(x["c"], 200))) / 3
DAILY = {"not up": lambda R: np.isfinite(R["d"]) & (R["d"] < 1), "down": lambda R: R["d"] == -1, "any": lambda R: np.isfinite(R["d"])}
Q3 = {}


def signals(B, ema=200, daily="not up", h4min=0.3):
    out = {}
    for s, b in B.B.items():
        R, c = B.R[s], b["c"]; E = lab.ema(c, ema)
        if s not in Q3: Q3[s] = C.ind(b, "4h", f3)
        with np.errstate(invalid="ignore"):
            m = (c < E) & (lab.shift(c, 1) >= lab.shift(E, 1)) & DAILY[daily](R) & (Q3[s] > h4min) & R["ok"] & np.isfinite(R["A1"])
        out[s] = pd.DataFrame(dict(i=np.flatnonzero(m), dir=-1))
    return out


GRID = {"as described": ({}, {}), "no fast-fall cover": ({}, dict(cover=None)), "EMA100": (dict(ema=100), {}), "EMA300": (dict(ema=300), {}),
        "daily trend down": (dict(daily="down"), {}), "any daily trend": (dict(daily="any"), {}), "4h trend all 3 up": (dict(h4min=.9), {}),
        "any 4h trend": (dict(h4min=-9), {}), "trail 5": ({}, dict(trail_atr=5.0)), "trail 12": ({}, dict(trail_atr=12.0)), "stop 5": ({}, dict(stop=5.0))}

if __name__ == "__main__":
    B = Bench(rules=dict(breakout=C.breakout)); Y = {}
    for nm, (e, x) in GRID.items():
        x = {"cover": FALL(1.25), **x}; key = (e.get("daily", "not up"), nm if x != {"cover": x["cover"]} or x["cover"] is None else "")
        t = B.run(signals(B, **e), "breakout", "short", **x)
        s = show(f"pullback short, {nm}", t, dict(entry=e, exits={k: v for k, v in x.items() if k != "cover"}, cover=1.25 if x["cover"] else None),
                 quiet=nm == "no fast-fall cover")                             # already counted and printed as entry C, repeated for the comparison
        if key not in Y: Y[key] = pooled(B, DAILY[key[0]], "breakout", seeds=6, **x)
        z = lab.diff(t, Y[key]); print(f"      minus random shorts with the same daily condition and exits ({closed(Y[key]).net.mean():+.3f}): "
                                       f"{z['diff']:+.3f} [{z['lo']:+.2f},{z['hi']:+.2f}] chance it is better {z['p_better']:.2f}", flush=True)
