"""Round 6: neighbourhood of the evening buy (weekdays, 22:00 UTC, price at least half a daily ATR above the day's open, four hours,
any trend). 5m chart. The last block is a clock control: the same buy at four other hours."""
from intraday_core import *

E = dict(at=22, k=.5, days="week", stop=2.0, unit="U", leave=None, end_gap=0, hold=4, trend=None, side=1)
V = [("evening buy base", E)] + [(f"evening buy {k}D", dict(E, k=k)) for k in (.35, .75, 1.0)]
V += [("evening buy 21h hold5h", dict(E, at=21, hold=5)), ("evening buy 21h", dict(E, at=21)), ("evening buy 23h", dict(E, at=23))]
V += [("evening buy hold2h", dict(E, hold=2)), ("evening buy hold6h", dict(E, hold=6)), ("evening buy stop1.5U", dict(E, stop=1.5)), ("evening buy stop3U", dict(E, stop=3.0)),
      ("evening buy, daily trend up", dict(E, trend="D"))]
V += [(f"clock control {a}h", dict(E, at=a)) for a in (10, 14, 18)]
V = [(n, "late", k) for n, k in V]

if __name__ == "__main__":
    R = collect("5m", V)
    for name, fn, kw in V:
        s = report("5m", name, *R[name], dict(fn=fn, **kw), extra=False)
        t = R[name][0]
        print(f"{'':38s} 20-22 {m(t, lambda t: YEAR(t) <= 2022)} 23-24 {m(t, lambda t: YEAR(t) > 2022)} | withD {m(t, lambda t: t.T1 == 1)} betw {m(t, lambda t: t.T1 == 0)} againstD {m(t, lambda t: t.T1 == -1)} | years", s["by_year"])
    t = R["evening buy base"][0]
    print("base by weekday (Mon..Fri):", [m(t, lambda t: (t.t // DAY + 3) % 7 == d) for d in range(5)])
    mo = lambda t: pd.to_datetime(t.t, unit="ms").dt.month
    print("base, New York summer time months (Apr-Oct):", m(t, lambda t: mo(t).between(4, 10)), " winter:", m(t, lambda t: ~mo(t).between(4, 10)))
