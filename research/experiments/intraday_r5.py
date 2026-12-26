"""Round 5: (1) strong days bought or sold in the evening (UTC) and held a few hours over midnight, (2) fast falls measured against
how lively the market was before them, instead of against the daily ATR. 5m chart."""
from intraday_core import *

E = dict(k=.75, days="week", stop=2.0, unit="U", leave=None, end_gap=0)
V = [(f"evening {a}h .75D wd hold{h}h", "late", dict(E, at=a, hold=h)) for a in (21, 22, 23) for h in (2, 4)]
V += [("evening 22h .5D wd hold4h", "late", dict(E, at=22, hold=4, k=.5)), ("evening 22h 1.0D wd hold4h", "late", dict(E, at=22, hold=4, k=1.0)),
      ("evening 22h .5D wd any trend, buys", "late", dict(E, at=22, hold=4, k=.5, trend=None, side=1)), ("evening 22h .75D weekend hold4h", "late", dict(E, at=22, hold=4, days="weekend")),
      ("evening 22h .75D wd hold4h 15min late", "late", dict(E, at=22, hold=4, delay=15))]
V += [(f"fall {k} x earlier 1h ATR", "calm", dict(k=k)) for k in (3.5, 5.0, 6.5)] + [(f"fall {k} x usual 4h move at this hour", "calm", dict(k=k, by_clock=True)) for k in (3.0, 4.5)]
V += [("fall 5 x earlier 1h ATR weekend", "calm", dict(k=5.0, days="weekend"))]

if __name__ == "__main__":
    R = collect("5m", V)
    for name, fn, kw in V:
        s = report("5m", name, *R[name], dict(fn=fn, **kw), extra=False)
        t = R[name][0]
        print(f"{'':38s} long {m(t, lambda t: t.dir == 1)} short {m(t, lambda t: t.dir == -1)} | week {m(t, lambda t: ~WKND(t))} wkend {m(t, WKND)} | years", s["by_year"], f"R/yr/coin {s['net'] * s['per_year']:.1f}")
