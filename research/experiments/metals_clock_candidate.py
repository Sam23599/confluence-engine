"""Checks on the one registered window that came near the marks: sell gold and silver at 08:00 London, out at the 15:00 London fix, only while the price is below
the mean of its last 20 daily closes. Neighbours of every setting, the same trade at other times of the day, the other side, the other trend state.

    python experiments/metals_clock_candidate.py"""
from metals_clock import *
from metals_clock_tests import plain

BASE = dict(start=600, end=1020, side=-1, clock="lon", cond="down20", stop=.3)


def go(nm, mk=METALS, **kw):
    k = {**BASE, **kw}; M.run(fixed, markets=mk, name=f"clock fix short {nm}", **k)


if __name__ == "__main__":
    print("start (London)")
    for m, t in ((480, "06:00"), (540, "07:00"), (570, "07:30"), (600, "08:00"), (630, "08:30"), (660, "09:00"), (720, "10:00")): go("in " + t, start=m)
    print("end (London)")
    for m, t in ((960, "14:00"), (990, "14:30"), (1020, "15:00"), (1050, "15:30"), (1080, "16:00")): go("out " + t, end=m)
    print("mean")
    for n in (5, 10, 15, 20, 30, 40, 50): go(f"{n}-day mean", cond=f"down{n}")
    print("stop")
    for x in (.15, .2, .25, .3, .4, .5, .75, 1.0): go(f"stop {x}", stop=x)
    print("other side, other state, no state"); go("BUY below the mean", side=1); go("sell ABOVE the mean", cond="up20"); go("buy above the mean", cond="up20", side=1); go("sell always", cond=None)
    print("per market")
    for s in METALS + OILS: go(s, mk=[s])
    print("the same seven hours of selling below the mean at every other start time (plain averages, % of the price; New York clock)")
    r = []
    for st in range(60, 1440, 60):
        e = st + 420; hold = int(e >= 1440); e = e % 1440
        if e < 60: e = 60
        r.append((f"{(17 + st // 60) % 24:02d}:00", plain(METALS, dict(start=st, end=e, side=-1, hold=hold, cond="down20"))))
    for a, z in r: print("  from", a, z)
