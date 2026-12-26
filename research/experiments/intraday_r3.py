"""Round 3: (1) does a smaller fast fall suffice at weekends, when markets are quieter, and is it only a weekend effect,
(2) the same outside the daily uptrend and for sales, (3) strong days followed on weekdays only, and held longer. 5m chart."""
from intraday_core import *

V = [(f"fall {k}D 4h {d}", "fall", dict(k=k, days=d)) for d in ("weekend", "week") for k in (.4, .5, .6, .75, 1.0)]
V += [("fall .6D weekend, daily trend not up", "fall", dict(k=.6, days="weekend", trend="notup")), ("spike .6D weekend sold, daily down", "fall", dict(k=.6, days="weekend", spike=True)),
      ("spike .6D weekend sold, any trend", "fall", dict(k=.6, days="weekend", spike=True, trend=None))]
V += [(f"late {at}h .75D withD weekdays", "late", dict(at=at, k=.75, days="week", stop=2.0, unit="U")) for at in (14, 16, 18)]
V += [("late 16h .75D withD weekdays, 24h", "late", dict(at=16, k=.75, days="week", stop=2.0, unit="U", hold=24, leave=None))]

if __name__ == "__main__":
    R = collect("5m", V)
    for name, fn, kw in V:
        report("5m", name, *R[name], dict(fn=fn, **kw))
