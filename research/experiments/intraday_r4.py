"""Round 4: neighbourhoods of the two rules that survived. (1) strong day carried into the UTC close, weekdays; (2) smaller fast
falls bought at weekends. 5m chart; yardstick matched on weekday / weekend as well."""
from intraday_core import *

L = dict(at=16, k=.75, days="week", stop=2.0, unit="U")
W = dict(k=.5, days="weekend")
V = [("late base 16h .75D wd", "late", L)] + [(f"late 16h {k}D wd", "late", dict(L, k=k)) for k in (.5, .6, .9, 1.1)]
V += [(f"late 16h .75D wd stop{s}{u}", "late", dict(L, stop=s, unit=u)) for s, u in ((1.5, "U"), (3.0, "U"), (.5, "D"))]
V += [("late 16h .75D wd out after 4h", "late", dict(L, hold=4)), ("late 16h .75D wd any trend", "late", dict(L, trend=None)), ("late 16h .75D wd 4h trend", "late", dict(L, trend="4")),
      ("late 16h .75D wd 15min late", "late", dict(L, delay=15))]
V += [(f"first close .75D {a}-{z}h", "day", dict(k=.75, trend="D", hours=(a, z), stop=2.0, unit="U", end_gap=180)) for a, z in ((12, 20), (15, 20))]
V += [("weekend fall .5D base", "fall", W)] + [(f"weekend fall .5D hold{h}h", "fall", dict(W, hold=h)) for h in (2, 6, 8)]
V += [(f"weekend fall .5D stop{s}U", "fall", dict(W, stop=s)) for s in (1.0, 2.0, 3.0)]
V += [("weekend fall .5D Fri22-Sun22", "fall", dict(W, days=(118, 166))), ("weekend fall .5D Saturday", "fall", dict(W, days=(120, 144))), ("weekend fall .5D Sunday", "fall", dict(W, days=(144, 168))),
      ("weekend fall .5D 15min late", "fall", dict(W, delay=15)), ("Friday fall .5D (check)", "fall", dict(W, days=(96, 120)))]

if __name__ == "__main__":
    R = collect("5m", V)
    for name, fn, kw in V:
        s = report("5m", name, *R[name], dict(fn=fn, **kw), extra=False)
        print(f"{'':38s} long {m(R[name][0], lambda t: t.dir == 1)} short {m(R[name][0], lambda t: t.dir == -1)}  years", {k: v for k, v in s["by_year"].items()})
