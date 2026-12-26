"""The effects that were written down beforehand (list in metals_clock.py), each traded once with a wide stop (1 mean daily range) and once with a tight one
(0.3). First line per effect: the plain average move in the expected direction, in % of the price, both halves.
The oil lines here still contain the days on which the candles change to the next contract; metals_clock_oil.py has them without, and those count.

    python experiments/metals_clock_tests.py"""
from metals_clock import *

PLAN = [  # name, markets, settings
    ("1 metals night 18:05-03:00 (out of reach)", METALS, dict(start=65, end=600, side=1)), ("1 metals night 22:30-03:00", METALS, dict(start=330, end=600, side=1)),
    ("1 metals 13:30 to 03:00 next day", METALS, dict(start=1230, end=600, side=1, hold=1)),
    ("2 metals sell 08:00-10:30 London", METALS, dict(start=600, end=750, side=-1, clock="lon")),
    ("3 metals sell 13:20-15:00 London", METALS, dict(start=920, end=1020, side=-1, clock="lon")), ("3 metals sell 08:00-15:00 London", METALS, dict(start=600, end=1020, side=-1, clock="lon")),
    ("4 metals buy 15:00 London to 13:30 NY", METALS, dict(start=1020, end=1230, side=1, clock="lon")), ("4+1 metals buy 15:00 London to 03:00 next day", METALS, dict(start=1020, end=600, side=1, hold=1)),
    ("5 silver sell 08:00-12:00 London", ["XAGUSD"], dict(start=600, end=840, side=-1, clock="lon")), ("5 silver sell 11:00-12:00 London", ["XAGUSD"], dict(start=780, end=840, side=-1, clock="lon")), ("5 silver buy 12:00-13:20 London", ["XAGUSD"], dict(start=840, end=920, side=1, clock="lon")),
    ("6 metals sell 13:20-16:00 London", METALS, dict(start=920, end=1080, side=-1, clock="lon")), ("6 metals buy 16:00 London to 13:30 NY", METALS, dict(start=1080, end=1230, side=1, clock="lon")),
    ("7 metals sell pit session 08:20-13:30", METALS, dict(start=920, end=1230, side=-1)), ("7 metals buy 13:30 to 08:20 next day", METALS, dict(start=1230, end=920, side=1, hold=1)),
    ("8 Monday sell 22:30-13:30, metals", METALS, dict(start=330, end=1230, side=-1, wd=[0])), ("8 Monday sell 22:30-13:30, oil", OILS, dict(start=330, end=1230, side=-1, wd=[0])),
    ("8 Friday buy 22:30-13:30, metals", METALS, dict(start=330, end=1230, side=1, wd=[4])), ("8 Friday buy 22:30-13:30, oil", OILS, dict(start=330, end=1230, side=1, wd=[4])),
    ("11 oil report: with the first 5 min", OILS, dict(start=1055, end=1230, wd=[2], cond="since1050", follow=1)), ("11 oil report: with the first 15 min", OILS, dict(start=1065, end=1230, wd=[2], cond="since1050", follow=1)),
    ("12 US data 08:30: with the first 5 min to the fix", METALS, dict(start=935, end=1020, cond="since930", follow=1)), ("12 US data 08:30: with the first 5 min to 13:30", METALS, dict(start=935, end=1230, cond="since930", follow=1)),
    ("13 against the night, metals 08:20-13:30", METALS, dict(start=920, end=1230, cond="today", follow=-1)), ("13 against the night, oil 09:00-13:30", OILS, dict(start=960, end=1230, cond="today", follow=-1)),
    ("14 oil goes on 09:30-13:30", OILS, dict(start=990, end=1230, cond="today", follow=1)),
]


def plain(markets, kw):
    """Average move in the direction of the trade, % of the price, without stop and costs; t over weeks; both halves; per market."""
    t = pd.concat([M.simulate(b, C) for s in markets for b in [ny(M.load(s))] for C in [fixed(b, **{**kw, "stop": 50.0})]], ignore_index=True); t["pct"] = (t.exit / t.entry - 1) * t.dir * 100
    w = np.unique(t.t // M.lab.WEEK, return_inverse=True)[1]; m = t.pct.mean(); se = np.sqrt((np.bincount(w, t.pct - m) ** 2).sum()) / len(t); y = pd.to_datetime(t.t, unit="ms").dt.year
    return f"move {m:+.3f}% (t {m / se:+.1f}), 2009-13 {t.pct[y < 2014].mean():+.3f}, 2014-18 {t.pct[y >= 2014].mean():+.3f}, " + ", ".join(f"{s[:3]} {x.pct.mean():+.3f}" for s, x in t.groupby("sym"))


if __name__ == "__main__":
    for nm, mk, kw in PLAN:
        print(f"\n{nm}: {plain(mk, kw)}")
        for stop in (1.0, 0.3): M.run(fixed, markets=mk, name=f"clock {nm} stop {stop}", stop=stop, **kw)
