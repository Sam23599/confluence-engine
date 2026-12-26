"""Session breakouts on gold, silver and oil, step 7: can the break after a quiet day be used by a person, and what does it hang on?

    simple    the rule with two looks a day: orders in the morning, everything closed or cancelled at one evening look
    costs     1.5 and 2 times the measured costs, and orders filled worse than their price
    few       without the best trades and the best weeks
    border    levels and quiet measured over trading hours up to the morning look, instead of days that end at 17:00 in New York
    india     fixed clock times in India, which are other minutes in summer than in winter
    slices    with and against the longer trend, near and far levels, weekdays (to understand it, not to choose)

    python -m experiments.metals_sessions_robust [simple] [costs] [few] [border] [india] [slices]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M
from experiments.metals_sessions import TAG, lab, look, orders
from experiments.metals_sessions_filters import part
from experiments.metals_sessions_maps import trades

SIMPLE = dict(prev=10, start=330, last=1200, out=1200, stop=("atr", .5), quiet=(1, .8), broken="skip")


def summer(t):
    """True where New York has summer time on the trading day of t."""
    u = pd.to_datetime(np.asarray(t) // M.DAY * M.DAY, unit="ms") + pd.Timedelta(hours=12); return np.asarray((u.tz_localize("America/New_York").map(lambda x: x.dst().total_seconds())) > 0)


if __name__ == "__main__":
    ask = sys.argv[1:] or ["simple", "costs", "few", "border", "india", "slices"]; t = look("two looks a day", show="simple" in ask, **SIMPLE)
    if "simple" in ask:
        for q in (.7, .9): look(f"two looks a day, quiet {q}", **{**SIMPLE, "quiet": (1, q)})
        for n in (5, 20): look(f"two looks a day, {n} days", **{**SIMPLE, "prev": n})
    if "costs" in ask:
        for f in (1.5, 2.): part(f"two looks, costs x {f}", t.assign(net=t.gross - f * t.sym.map(M.COST) / t.risk), t.net.notna())
        for w in (.02, .05): part(f"two looks, filled {w}% worse at entry and stop", t.assign(net=t.net - w * (1 + (t.why == 1)) / t.risk), t.net.notna())
    if "few" in ask:
        r = t.net.sort_values(ascending=False); wk = t.t // lab.WEEK; best = t.net.groupby(wk).sum().sort_values(ascending=False); print(f"\nresults in R: lowest {r.min():.2f}, middle {r.median():+.2f}, best ten {r.head(10).round(1).tolist()}, sum {r.sum():.0f}")
        for n in (5, 10, 20): part(f"two looks without the best {n} trades", t, ~t.index.isin(r.index[:n]))
        for n in (3, 10): part(f"two looks without the best {n} weeks", t, ~wk.isin(best.index[:n]))
    if "border" in ask:
        for st in (330, 600):
            for h in (120, 240, 480): look(f"last {h} trading hours, last 24 below .8, from {st}", **{**SIMPLE, "prev": 0, "quiet": None, "hours": h, "quiet24": .8, "start": st})
    if "india" in ask:
        for a, z in ((8.0, 22.5), (8.5, 22.5), (9.0, 23.0), (10.0, 22.0), (12.0, 23.0)):
            x = []
            for hot in (True, False):
                m = lambda clock: int(round((clock - (2.5 if hot else 3.5)) * 60)); y = trades(**{**SIMPLE, "start": m(a), "last": m(z), "out": m(z)}); x.append(y[summer(y.t) == hot])
            part(f"orders {a:.1f} h, closed {z:.1f} h in India", pd.concat(x, ignore_index=True), slice(None))
    if "slices" in ask:
        for n, q in [("with 20-day trend", t.t20 > 0), ("against 20-day trend", t.t20 < 0), ("with 60-day trend", t.t60 > 0), ("against 60-day trend", t.t60 < 0), ("with yesterday's move", t.t1 > 0), ("against yesterday's move", t.t1 < 0), ("level nearer than 0.25 days", t.far < .25), ("level 0.25 to 0.5 days away", (t.far >= .25) & (t.far < .5)), ("level farther than 0.5 days", t.far >= .5),
                     ("normal day below 1.5%", t.vol < 1.5), ("normal day 1.5 to 2.5%", (t.vol >= 1.5) & (t.vol < 2.5)), ("normal day above 2.5%", t.vol >= 2.5)]: part("two looks, " + n, t, q)
        for n, k in {"10 days, all": {**SIMPLE, "quiet": None}, "yesterday, all": {**SIMPLE, "prev": 1, "quiet": None}, "Asia, all": dict(a=60, z=600, last=1200, out=1200, stop=("atr", .5))}.items():
            y = trades(**k); d = (y.t // M.DAY + 3) % 7
            for w in range(5): part(f"{n}, {'Mon Tue Wed Thu Fri'.split()[w]}", y, d == w)
