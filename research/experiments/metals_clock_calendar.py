"""The calendar effects that were written down beforehand and need more than one day, and Monday and Friday in oil.
The oil lines here still contain the days on which the candles change to the next contract; metals_clock_oil.py has them without, and those count.

    python experiments/metals_clock_calendar.py"""
from metals_clock import *
from metals_clock_tests import plain

PLAN = [
    ("9 turn of the month, buy day -2 13:30 to day 3, metals", METALS, dict(start=1230, end=1230, side=1, hold=4, tde=[2]), (2.0, 1.0)), ("9 turn of the month, buy day -2 13:30 to day 3, oil", OILS, dict(start=1230, end=1230, side=1, hold=4, tde=[2]), (2.0, 1.0)),
    ("9 last day only, 13:30 to 13:30, metals", METALS, dict(start=1230, end=1230, side=1, hold=1, tde=[2]), (1.0,)), ("9 last day only, 13:30 to 13:30, oil", OILS, dict(start=1230, end=1230, side=1, hold=1, tde=[2]), (1.0,)),
    ("10 index roll, sell day 4 13:30 to day 9, oil", OILS, dict(start=1230, end=1230, side=-1, hold=5, tdm=[4]), (2.0, 1.0)), ("10 index roll, sell day 4 13:30 to day 9, metals", METALS, dict(start=1230, end=1230, side=-1, hold=5, tdm=[4]), (2.0,)),
    ("8 oil Monday sell 22:30-10:00", OILS, dict(start=330, end=1020, side=-1, wd=[0]), (1.0, .3)), ("8 oil Monday sell 22:30-11:00", OILS, dict(start=330, end=1080, side=-1, wd=[0]), (1.0, .3)), ("8 oil Monday sell 03:00-10:00", OILS, dict(start=600, end=1020, side=-1, wd=[0]), (1.0, .3)),
    ("8 oil Monday sell 22:30-13:30 below the 20-day mean", OILS, dict(start=330, end=1230, side=-1, wd=[0], cond="down20"), (1.0, .3)), ("8 oil Monday sell 22:30-13:30 above the 20-day mean", OILS, dict(start=330, end=1230, side=-1, wd=[0], cond="up20"), (1.0, .3)),
    ("8 oil Friday buy 10:00-13:30", OILS, dict(start=1020, end=1230, side=1, wd=[4]), (1.0, .3)), ("8 oil Friday 13:30 to Monday 03:00, buy", OILS, dict(start=1230, end=600, side=1, hold=1, wd=[4]), (1.0,)),
    ("8 metals Friday 13:30 to Monday 03:00, buy", METALS, dict(start=1230, end=600, side=1, hold=1, wd=[4]), (1.0, .3)), ("8 metals Friday 15:00 London to Monday 03:00, buy", METALS, dict(start=1020, end=600, side=1, hold=1, wd=[4]), (1.0, .3)),
    ("8 metals Monday sell 22:30-10:00", METALS, dict(start=330, end=1020, side=-1, wd=[0]), (1.0, .3)),
]

if __name__ == "__main__":
    for nm, mk, kw, stops in PLAN:
        print(f"\n{nm}: {plain(mk, kw)}")
        for stop in stops: M.run(fixed, markets=mk, name=f"clock {nm} stop {stop}", stop=stop, **kw)
