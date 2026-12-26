"""Round 1: every session and day-structure idea once, coarse settings, 15m chart, both directions, stop half a daily ATR, held to
the end of the session or UTC day. Printed next to random entries at the same time of day, side and trend state."""
from intraday_core import *

V = [(f"ORB {s} {L}m", "orb", dict(name=s, L=L)) for s in SESSIONS for L in (30, 60, 120)]
V += [(f"noise x{k} back to avg", "noise", dict(mult=k)) for k in (1.0, 1.5, 2.0)] + [("noise x1.5 to day end", "noise", dict(mult=1.5, back=False))]
V += [(f"day open +-{k}D", "day", dict(k=k)) for k in (.5, .75, 1.0)]
V += [("vwap reclaim with 4h", "vwap", dict()), ("vwap reclaim against 4h", "vwap", dict(trend=-1)), ("vwap bounce with 4h", "vwap", dict(kind="bounce")),
      ("vwap reclaim with 4h, 4h hold", "vwap", dict(hold=4, leave_day=False))]
V += [(f"asia range <{q}D", "asia", dict(q=q)) for q in (.25, .4, 9)]
V += [(f"after trend day dip {k}D", "after", dict(dip=k)) for k in (.25, .5)] + [("after trend day dip .25D reclaim", "after", dict(how="reclaim"))]

if __name__ == "__main__":
    R = collect("15m", V)
    for name, fn, kw in V:
        report("15m", name, *R[name], dict(fn=fn, **kw))
