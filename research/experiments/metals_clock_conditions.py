"""The windows written down beforehand, split by what is known at the entry: daily trend, 4-hour-like trend, sign of the session before, sign and range of
yesterday, weekday. Plain average move of a BUY in % of the price, no stop, no costs. A cell is marked * when the average is 0.08% or more in the same
direction in both halves and in both markets. Oil without the days of contract change.

    python experiments/metals_clock_conditions.py"""
from metals_clock import *
from metals_clock_oil import clean

WIN = {"metals": (METALS, [("night 18:05-03:00", 65, 600, 0, "ny"), ("night 22:30-03:00", 330, 600, 0, "ny"), ("13:30-03:00 next", 1230, 600, 1, "ny"), ("Ldn 08:00-10:30", 600, 750, 0, "lon"), ("Ldn 08:00-15:00", 600, 1020, 0, "lon"),
                           ("Ldn 13:20-15:00", 920, 1020, 0, "lon"), ("fix-13:30", 1020, 1230, 0, "lon"), ("fix-03:00 next", 1020, 600, 1, "lon"), ("pit 08:20-13:30", 920, 1230, 0, "ny"), ("13:30-08:20 next", 1230, 920, 1, "ny"), ("awake 22:30-13:30", 330, 1230, 0, "ny")]),
       "oil": (OILS, [("night 22:30-03:00", 330, 600, 0, "ny"), ("13:30-03:00 next", 1230, 600, 1, "ny"), ("03:00-09:00", 600, 960, 0, "ny"), ("08:00-10:00", 900, 1020, 0, "ny"), ("09:00-13:30", 960, 1230, 0, "ny"), ("09:30-13:30", 990, 1230, 0, "ny"), ("13:30-09:00 next", 1230, 960, 1, "ny"), ("awake 22:30-13:30", 330, 1230, 0, "ny")])}
COND = ["up5", "down5", "up20", "down20", "up50", "down50", "today_up", "today_down", "yday_up", "yday_down", "wide1.2", "calm0.8"]


def cell(t):
    if len(t) < 60: return "", False
    w = np.unique(t.t // M.lab.WEEK, return_inverse=True)[1]; m = t.pct.mean(); se = np.sqrt((np.bincount(w, t.pct - m) ** 2).sum()) / len(t); h = [t.pct[t.y < 2014].mean(), t.pct[t.y >= 2014].mean()]; s = [x.mean() for _, x in t.groupby("sym").pct]
    ok = all(np.sign(m) * z >= .08 for z in h + s); return f"{m:+.2f} ({m / se:+.1f}) {h[0]:+.2f}|{h[1]:+.2f}" + ("*" if ok else ""), ok


def moves(b, lo, hi, hold, clock, **kw):
    t = M.simulate(b, (clean if b["sym"] in OILS else fixed)(b, start=lo, end=hi, side=1, stop=50.0, hold=hold, clock=clock, **kw)); t["pct"] = (t.exit / t.entry - 1) * 100; t["y"] = pd.to_datetime(t.t, unit="ms").dt.year; return t


if __name__ == "__main__":
    n = 0
    for fam, (mk, W) in WIN.items():
        B = [ny(M.load(s)) for s in mk]; rows = []
        for nm, lo, hi, hold, ck in W:
            r = {"window": nm}
            for c in [None] + COND: r[c or "all"], ok = cell(pd.concat([moves(b, lo, hi, hold, ck, cond=c) for b in B])); n += 1
            for k, wd in enumerate("Mon Tue Wed Thu Fri".split()): r[wd], ok = cell(pd.concat([moves(b, lo, hi, hold, ck, wd=[k]) for b in B])); n += 1
            rows.append(r)
        T = pd.DataFrame(rows).set_index("window").T; pd.set_option("display.width", 330); pd.set_option("display.max_columns", 30); print(f"\n{fam}: average move of a buy, % (t over weeks) 2009-13|2014-18"); print(T.to_string())
    print("cells:", n)
