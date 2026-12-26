"""Round 2: what the map suggested, as trades. (1) strong days carried into the UTC close, (2) price stretched below the day's average
in a daily uptrend, (3) quiet Asia range, (4) first close 0.3-0.7 daily ATRs from the open with the daily trend, (5) weekend gap,
(6) the known fast-fall buy by session. 15m chart, yardstick as in round 1."""
from intraday_core import *

U2 = dict(stop=2.0, unit="U")
V = [(f"late {at}h {k}D withD", "late", dict(at=at, k=k, **U2)) for at in (12, 16, 20) for k in (.5, .75, 1.0)]
V += [("late 20h 0.5D any trend", "late", dict(at=20, k=.5, trend=None, **U2))]
V += [(f"below avg {k}D withD 4h", "stretch", dict(k=k)) for k in (.4, .55, .7)] + [("below avg .55D, no fast fall", "stretch", dict(k=.55, no_fall=1.0))]
V += [(f"asia range <{q}D weekdays", "asia", dict(q=q, days="week")) for q in (.2, .25, .3, .35)]
V += [(f"day open +-{k}D withD", "day", dict(k=k, trend="D")) for k in (.3, .5, .7)]
V += [("weekend gap fade .25D", "gap", dict()), ("weekend gap follow .25D", "gap", dict(fade=False))]
V += [("fast fall all", "fall", dict())] + [(f"fast fall {a}-{z}h UTC", "fall", dict(hours=(a, z))) for a, z in ((0, 8), (8, 13), (13, 18), (18, 24))]
V += [("fast fall weekdays", "fall", dict(days="week")), ("fast fall weekend", "fall", dict(days="weekend"))]

if __name__ == "__main__":
    R = collect("15m", V)
    for name, fn, kw in V:
        report("15m", name, *R[name], dict(fn=fn, **kw), extra=fn != "fall")
