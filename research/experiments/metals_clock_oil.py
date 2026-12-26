"""The oil effects once more without the days on which the candles change to the next contract month. The two oils are compared: a lasting jump of more than
0.4% of one against the other, in the first candles of the day or around the settlement (14:20 to 14:50 New York), marks a day; a trade that touches such a
day is left out. Nobody could have earned these jumps, so only the numbers printed here count for oil.

    python experiments/metals_clock_oil.py [part of a name]"""
from metals_clock import *


def change_days():
    w, c = ny(M.load("WTIUSD")), ny(M.load("BCOUSD")); t = np.intersect1d(w["t"], c["t"]); i, j = np.searchsorted(w["t"], t), np.searchsorted(c["t"], t)
    s = pd.Series(np.log(w["c"][i]) - np.log(c["c"][j])) * 100; d = s.diff().fillna(0); last = s[::-1].rolling(12).mean()[::-1] - s.rolling(12).mean().shift(1); m = w["m"][i]
    k = (d.abs() > .4) & (last.abs() > .6 * d.abs()) & (np.sign(last) == np.sign(d)) & ((m <= 260) | ((m >= 1280) & (m <= 1310))); return np.unique(w["day"][i][k.to_numpy()])


ROLL = None


def clean(b, **kw):
    """fixed() without the trades that touch a day of change."""
    global ROLL
    if ROLL is None: ROLL = change_days()
    ev = fixed(b, **kw); a, z = b["day"][ev.i.to_numpy()], b["day"][ev.out.to_numpy()]; return ev[np.searchsorted(ROLL, a) == np.searchsorted(ROLL, z, side="right")]


PLAN = [("8 Monday sell 22:30-13:30", dict(start=330, end=1230, side=-1, wd=[0])), ("8 Monday sell 22:30-10:00", dict(start=330, end=1020, side=-1, wd=[0])), ("8 Monday sell 03:00-10:00", dict(start=600, end=1020, side=-1, wd=[0])),
        ("8 Monday sell 22:30-10:00 below the 20-day mean", dict(start=330, end=1020, side=-1, wd=[0], cond="down20")), ("8 Monday sell 22:30-10:00 above the 20-day mean", dict(start=330, end=1020, side=-1, wd=[0], cond="up20")),
        *[(f"8 Monday sell 22:30-10:00, {nm}", dict(start=330, end=1020, side=-1, wd=[0], cond=c)) for nm, c in (("after an up day", "yday_up"), ("after a down day", "yday_down"), ("Friday's range small", "calm1.0"), ("Friday's range large", "wide1.0"))],
        ("8 Friday buy 22:30-13:30", dict(start=330, end=1230, side=1, wd=[4])), ("8 Friday buy 10:00-13:30", dict(start=1020, end=1230, side=1, wd=[4])), ("8 Friday buy 10:00-14:30 (after midnight in India in winter)", dict(start=1020, end=1290, side=1, wd=[4])), ("8 Friday buy 10:30-14:30 (after midnight in India in winter)", dict(start=1050, end=1290, side=1, wd=[4])), ("8 Friday 13:30 to Monday 03:00, buy", dict(start=1230, end=600, side=1, hold=1, wd=[4])),
        ("9 turn of the month, buy day -2 to day 3", dict(start=1230, end=1230, side=1, hold=4, tde=[2], stop=2.0)), ("9 last day only", dict(start=1230, end=1230, side=1, hold=1, tde=[2])), ("10 index roll, sell day 4 to day 9", dict(start=1230, end=1230, side=-1, hold=5, tdm=[4], stop=2.0)),
        ("11 with the first 5 min after the report", dict(start=1055, end=1230, wd=[2], cond="since1050", follow=1)), ("11 with the first 15 min after the report", dict(start=1065, end=1230, wd=[2], cond="since1050", follow=1)),
        ("13 against the night 09:00-13:30", dict(start=960, end=1230, cond="today", follow=-1)), ("14 with the morning 09:30-13:30", dict(start=990, end=1230, cond="today", follow=1)),
        ("map: sell 08:00-10:00", dict(start=900, end=1020, side=-1)), ("map: sell 08:00-10:00 below the 20-day mean", dict(start=900, end=1020, side=-1, cond="down20")), ("map: buy 13:30 to 03:00 next day", dict(start=1230, end=600, side=1, hold=1)), ("map: buy 13:30 to 09:00 next day", dict(start=1230, end=960, side=1, hold=1))]


if __name__ == "__main__":
    print("days of change:", len(change_days()))
    for nm, kw in [p for p in PLAN if len(sys.argv) < 2 or sys.argv[1] in p[0]]:
        t = pd.concat([M.simulate(b, clean(b, **{**kw, "stop": 50.0})) for s in OILS for b in [ny(M.load(s))]]); t["pct"] = (t.exit / t.entry - 1) * t.dir * 100; y = pd.to_datetime(t.t, unit="ms").dt.year
        k = np.unique(t.t // M.lab.WEEK, return_inverse=True)[1]; m = t.pct.mean(); se = np.sqrt((np.bincount(k, t.pct - m) ** 2).sum()) / len(t); print(f"\n{nm}: move {m:+.3f}% (t {m / se:+.1f}), 2011-13 {t.pct[y < 2014].mean():+.3f}, 2014-18 {t.pct[y >= 2014].mean():+.3f}, " + ", ".join(f"{s[:3]} {x.pct.mean():+.3f}" for s, x in t.groupby("sym")))
        for stop in ([kw["stop"]] if "stop" in kw else [1.0, .3]): M.run(clean, markets=OILS, name=f"clock oil clean {nm} stop {stop}", **{**kw, "stop": stop})
