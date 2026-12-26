"""The session ideas that failed on the 15m chart, one representative each on the 5m chart, to confirm the failure there as well."""
from intraday_core import *

V = [("ORB ny>day 30m", "orb", dict(name="ny>day", L=30)), ("ORB day 60m", "orb", dict(name="day", L=60)), ("noise x1.5 back to avg", "noise", dict(mult=1.5)),
     ("vwap reclaim with 4h", "vwap", dict()), ("asia range <0.25D weekdays", "asia", dict(q=.25, days="week"))]

if __name__ == "__main__":
    R = collect("5m", V)
    for name, fn, kw in V:
        report("5m", name, *R[name], dict(fn=fn, **kw))
