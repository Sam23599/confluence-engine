"""Clock and calendar effects on gold, silver, US oil and Brent: buy or sell at a fixed time, leave at a fixed time. Discovery candles only (2009 to 2018).

ASKED   Do these markets move by more than the costs (0.04 to 0.07% for buying and selling) at some hour, weekday or day of the month, so that one entry and
one exit at fixed times are enough?

ANSWER  Almost never. One effect is large enough, and it is an old acquaintance: gold and silver fall from the London open into the 15:00 London gold fix and
recover in the Asian night. It is only there while the price is below the mean of its last 20 daily closes; above it nothing happens.
    A  gold            sell at 08:00 London if the last price is below the mean of the last 20 closes (17:00 New York); out at 15:00 London; stop 0.3 mean daily
                       ranges (of 20 days) away, about 0.4%.   1183 trades, +0.109 R after costs, t 3.1, 8 of 10 years positive; random direction -0.07 R
    B  gold + silver   the same, but only after a day that closed higher than the one before; stop 0.5 mean daily ranges, about 0.7 and 1.2%.
                       1001 trades, +0.098 R after costs, t 3.4, 9 of 10 years positive; random direction -0.06 R
In India: in at 12:30 (winter 13:30), out at 19:30 (winter 20:30).     python experiments/metals_clock.py   prints both,   metals_clock_checks.py   the checks.

For it
  - Window, clock and direction were written down before the first look (number 3 below), the trend was one of the conditions named beforehand. The average fall
    is 0.110% (t 5.1; 0.15% in 2009-13, 0.08% in 2014-18). Among 494 combinations of window and condition, chance alone gives a cell that strong once in 1000.
  - Every neighbour is positive: in between 07:00 and 09:00, out between 14:00 and 16:00, means of 5 to 50 days, stops of 0.2 to 1 daily range.
  - It is the hour, not the trend: seven hours of selling in the same state earn 0.11% from 03:00 New York on, and lose 0.06 to 0.08% from 13:00 to 18:00.
  - Oil shows nothing of it at the same hours. The orders do not change when all later prices are spoiled.
Against it
  - IT MAY BE FADING. 2009-11, 2012-15, 2016-18: rule A +0.13, +0.16, +0.02 R; rule B +0.09, +0.13, +0.05 R. The last three years alone prove nothing
    (t 0.4 and 0.9). 2018: A -0.08 R, B -0.01 R.
  - Both only just pass, and out of a handful of versions: rule A on gold and silver together makes +0.081 R with t 2.6 (silver costs more), rule B with the
    tight stop of rule A +0.132 R with t 2.9; 20 days was the best of the three means tried first (5, 20, 50). That the up day helps is likely, not proven
    (the fall is 0.07% larger than after a down day, 90% range -0.00 to +0.14%).
  - The exit must be on time, the price turns at the fix. Five minutes late at both ends: A +0.088 R, B +0.065 R. Costs 0.04% higher: A +0.01 R, B +0.05 R.
  - Without the best ten weeks of ten years half of the profit is left (+0.05 R in both).
  - They are one bet, not two: B trades gold only on days on which A does too, and gold and silver signal together on half of the days (results 0.8 correlated).

REAL, BUT SMALLER THAN THE COSTS (average move before costs, both halves)
  - Metals rise at night. Below the 20-day mean from 13:30 New York to 03:00: +0.08% (t 3.8), after costs +0.00 R; gold alone +0.03 R. From the fix on: the same.
  - Silver falls 0.055% in the hour before its own noon fix in London (t 8.7). Both oils fall 0.06% from 08:00 to 10:00 New York (t 3.9).
NEAR MISS
  - Oil falls on Mondays: 0.19% from 22:30 to 10:00 New York (t 3.2), 08:00 to 19:30 in India (winter 09:00 to 20:30), both halves and both oils. After costs
    +0.04 R (t 2.2, wide stop) or +0.12 R (t 2.1, tight); no condition brings t above 2.4. On Fridays it rises 0.19% from 10:00 to 14:30 (t 3.4), after
    costs +0.05 R (t 2.3), and the exit is after midnight in winter.
  - Metals from Friday's fix to Monday 03:00: +0.17 R with the tight stop (t 2.6), mostly from 2009-13.
NOTHING  Following the oil report or the 08:30 data, trading against or with the night, the pit session, the turn of the month, the index roll, Friday in metals.

COUNTED  294 variants traded with costs (all in the registry), about 21,400 plain averages, 19,860 of them in two automatic scans. All half-hour windows on all
weekdays: in metals no more strong ones than chance gives, in oil somewhat more (4% level), nearly all of them the Monday fall and the Friday rise. By trend
state: oil nothing, metals 137 where chance gives none, all below the mean and nearly all after an up day, around the window above.

WRITTEN DOWN BEFORE ANY AVERAGE WAS LOOKED AT, 26 December 2026. Effects that are known or have a reason, with window, clock and direction:
  1  metals rise at night           buy 18:00 New York, out at 03:00; for a person in India: in at 22:30, or the afternoon before at 13:30, out at 03:00
  2  metals fall to the morning fix  sell 08:00 London, out at the fix 10:30 London
  3  metals fall to the afternoon fix  sell 13:20 London (pit open in New York), out at the fix 15:00 London; longer: sell 08:00 London, out at 15:00 London
  4  metals recover after that fix   buy 15:00 London, out at 13:30 New York
  5  silver falls to its own fix     sell 08:00 London, out at noon London; buy at noon, out at 13:20 London
  6  dollar rises into the 16:00 London currency fix, so metals fall and recover after   sell 13:20 London, out 16:00 London; buy 16:00 London, out 13:30 New York
  7  day against night               metals: sell the pit session 08:20 to 13:30 New York; buy 13:30, out at 08:20 the next day
  8  weekend                         Monday weak, Friday strong, in all four markets
  9  turn of the month               buy before the last trading day, out after the third day of the new month, all four
 10  index funds roll                sell oil on trading days 5 to 9 of the month
 11  oil report, Wednesday 10:30     go with the first 5 or 15 minutes, out at 13:30 New York
 12  US data 08:30                   metals: go with the first 5 minutes, out at the 15:00 London fix or 13:30 New York
 13  the day answers the night       go against the move of the night at 08:20 (metals) or 09:00 (oil), out at 13:30
 14  oil's morning goes on           go with the move from the night's start to 09:30, out at 13:30
Everything else is a map of accidents: it must be there in 2009-13 and 2014-18, in both metals or both oils, and at the neighbouring times. Conditions (trend,
previous session, yesterday's range) are only put on the windows above.

THE CLOCK. The first version of the candles was an hour late in US summer time; it was repaired before the first average here was computed. ny() still measures
the shift from Monday's first candle and would put it right; on the repaired files it measures 0. Oil: days on which the candles change to the next contract
month are left out in every number above (metals_clock_oil.py)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M

METALS, OILS = ["XAUUSD", "XAGUSD"], ["WTIUSD", "BCOUSD"]
HANDS = (330, 1230)                                    # 22:30 to 13:30 New York is 08:00 to 24:00 in India in summer AND winter


def _sunday(y, month, nth):
    """nth Sunday of a month (nth = -1: the last one), as a day number."""
    d = pd.Timestamp(y, month, 1); first = d + pd.Timedelta(days=(6 - d.dayofweek) % 7)
    if nth > 0: s = first + pd.Timedelta(days=7 * (nth - 1))
    else: e = d + pd.offsets.MonthEnd(0); s = e - pd.Timedelta(days=(e.dayofweek + 1) % 7)
    return int(s.timestamp() // 86400)


def ny(b):
    """Adds the true clock: day (trading day, starts 17:00 New York), m (minute of it), wd (0 = Monday), lm (the same minute as London sees it: 1020 is always
    15:00 in London, also in the weeks when the two cities change their clocks on different dates) and shift (what had to be put right)."""
    if "m" in b: return b
    d0 = b["t"] // M.DAY; years = np.unique(pd.to_datetime(b["t"], unit="ms").year); us, uk = np.zeros(len(d0), bool), np.zeros(len(d0), bool)
    for y in years:
        us |= (d0 >= _sunday(y, 3, 2)) & (d0 < _sunday(y, 11, 1)); uk |= (d0 >= _sunday(y, 3, -1)) & (d0 < _sunday(y, 10, -1))
    mon = pd.DataFrame(dict(d=d0, m=(b["t"] % M.DAY) // 60_000, us=us))[(d0 + 3) % 7 == 0].groupby("d").agg(m=("m", "min"), us=("us", "first")); yr = pd.to_datetime(mon.index * M.DAY, unit="ms").year
    gap = [g.m[g.us].median() - g.m[~g.us].median() for _, g in mon.groupby(yr) if g.us.sum() > 8 and (~g.us).sum() > 4]
    b["shift"] = 60 if np.nanmedian(gap) >= 30 else 0
    t = b["t"] - np.where(us, b["shift"] * 60_000, 0); b["day"], b["m"] = t // M.DAY, (t % M.DAY) // 60_000; b["wd"] = (b["day"] + 3) % 7; b["lm"] = b["m"] - np.where(us & ~uk, 60, 0); b["us"], b["uk"] = us, uk
    return b


def days(b):
    """One row per trading day with at least 200 candles: open, high, low, close, and what was known BEFORE it began: atr (mean true range of 20 days, in
    price), means of the last closes, yesterday's return and range. at[i, k]: index of the candle that opens at minute 5k (-1 = none), lat: London's clock."""
    if "D" in b: return b["D"]
    ny(b); live = ~((b["m"] < 60) | (b["m"] >= 1440)); q = pd.DataFrame(dict(d=b["day"], o=b["o"], h=b["h"], l=b["l"], c=b["c"], i=np.arange(len(b["c"]))))
    g = q[live].groupby("d"); D = g.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size")); D = D[(D.n >= 180) & ((D.index + 3) % 7 < 5)].copy()
    pc = D.c.shift(); tr = np.maximum(D.h, pc) - np.minimum(D.l, pc); D["atr"] = tr.rolling(20).mean().shift(); D["rng1"] = (tr / tr.rolling(20).mean()).shift()
    for n in (5, 10, 15, 20, 30, 40, 50): D[f"ma{n}"] = D.c.rolling(n).mean().shift()
    D["ret1"] = (D.c / pc - 1).shift(); D["c1"] = pc; D["wd"] = (D.index + 3) % 7
    ym = pd.to_datetime(D.index * M.DAY, unit="ms"); key = ym.year * 12 + ym.month; D["tdm"] = D.groupby(key).cumcount() + 1; D["tde"] = D.groupby(key).cumcount(ascending=False) + 1; D["month"] = ym.month; D["year"] = ym.year
    pos = np.full(int(b["day"].max()) + 2, -1); pos[D.index] = np.arange(len(D))
    for nm, mm in (("at", b["m"]), ("lat", b["lm"])):
        a = np.full((len(D), 289), -1, np.int64); p = pos[b["day"]]; ok = (p >= 0) & (mm >= 0); a[p[ok], mm[ok] // 5] = np.flatnonzero(ok); b[nm] = a
    b["D"] = D; return D


def fixed(b, start, end, side=1, stop=1.0, hold=0, clock="ny", wd=None, tdm=None, tde=None, months=None, cond=None, follow=None, need=0.0):
    """Orders with a fixed entry and exit time. start, end: minute of the trading day (NY clock) or the same on London's clock (clock = "lon"). hold: how many
    trading days later the exit is. side: 1 buy, -1 sell. stop: distance in mean daily ranges (ATR of 20 completed days). wd, tdm, months: only these weekdays,
    trading days of the month (tde: counted from its end, 1 = the last), months. cond: a filter by name or several, see known(). follow: +1 or -1 = the side is the sign of the move named in cond (or its opposite)."""
    D = days(b); at = b["at" if clock == "ny" else "lat"]; r = np.arange(len(D) - hold); i, out = at[r, start // 5], at[r + hold, end // 5]
    ok = (i > 0) & (out > i) & np.isfinite(D.atr.to_numpy()[r])
    if wd is not None: ok &= np.isin(D.wd.to_numpy()[r], wd)
    if tdm is not None: ok &= np.isin(D.tdm.to_numpy()[r], tdm)
    if tde is not None: ok &= np.isin(D.tde.to_numpy()[r], tde)
    if months is not None: ok &= np.isin(D.month.to_numpy()[r], months)
    r, i, out = r[ok], i[ok], out[ok]; px = b["c"][i - 1]; a = D.atr.to_numpy()[r]; d = np.full(len(r), side)
    if cond is not None:
        names = [cond] if isinstance(cond, str) else list(cond); x = known(b, names[0], r, i); k = np.isfinite(x)
        for c in names[1:]: k &= known(b, c, r, i) > 0
        if follow: d = (np.sign(x) * follow); k &= (d != 0) & (np.abs(x) >= need)
        else: k &= x > 0
        r, i, out, px, a, d = r[k], i[k], out[k], px[k], a[k], d[k]
    return pd.DataFrame(dict(i=i, dir=d.astype(np.int64), sl=px - d * stop * a, out=out))


def known(b, name, r, i):
    """Something known at the close of candle i - 1 (rows r of days(b)). As a filter it must be above 0, as a direction its sign counts. In daily ranges."""
    D = days(b); px = b["c"][i - 1]; a = D.atr.to_numpy()[r]; f = lambda c: D[c].to_numpy()[r]; at, lat = b["at"], b["lat"]
    def since(row, k, table=at): j = table[np.maximum(row, 0), k]; return np.where(j >= 0, (px - b["o"][j]) / a, np.nan)
    if name.startswith("up"): return (px - f("ma" + name[2:])) / a                        # price above its mean of the last n daily closes
    if name.startswith("down"): return -(px - f("ma" + name[4:])) / a
    if name == "yday": return f("ret1") * f("c1") / a                                      # yesterday's move
    if name == "yday_up": return f("ret1")
    if name == "yday_down": return -f("ret1")
    if name == "today": return (px - f("c1")) / a                                         # since the last New York close
    if name == "today_up": return px - f("c1")
    if name == "today_down": return f("c1") - px
    if name.startswith("rose"): n = int(name[4:]); return (px - b["o"][np.maximum(i - n * 12, 0)]) / a      # higher than n trading hours (60 minutes of candles) ago
    if name.startswith("since"): return since(r, int(name[5:]) // 5)                       # since a minute of the same trading day
    if name.startswith("wide"): return f("rng1") - float(name[4:] or 1.2)                  # yesterday's range was large
    if name.startswith("calm"): return float(name[4:] or 0.8) - f("rng1")                  # ... or small
    raise KeyError(name)


_FIX = dict(start=600, end=1020, side=-1, clock="lon")
FINALISTS = {
    "A gold, London open to the fix, below the 20-day mean": dict(fn=fixed, kw=dict(**_FIX, cond="down20", stop=.3), markets=["XAUUSD"], tf="5m"),
    "B gold and silver, the same after an up day": dict(fn=fixed, kw=dict(**_FIX, cond=("down20", "yday_up"), stop=.5), markets=METALS, tf="5m"),
}


if __name__ == "__main__":
    for name, f in FINALISTS.items():                                      # both are in the registry already, so not written again
        t = M.run(f["fn"], markets=f["markets"], tf=f["tf"], name=name[:56], log=False, **f["kw"]); M.coin_flip(f["fn"], markets=f["markets"], tf=f["tf"], **f["kw"])
        y = t.groupby(pd.to_datetime(t.t, unit="ms").dt.year).net.agg(["mean", "size"]); print("   by year: " + "  ".join(f"{k} {r['mean']:+.2f} ({r['size']:.0f})" for k, r in y.iterrows()))
