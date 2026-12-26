"""Clock and calendar effects on gold, silver, US oil and Brent: buy or sell at a fixed time, leave at a fixed time. (Work in progress: results follow.)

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
Everything else (hours, weekdays, pit opens without a direction) is a map of accidents: it must be there in 2009-13 and 2014-18, in both metals or both
oils, and at the neighbouring times. Conditions (trend, previous session, yesterday's range) are only put on the windows above.

THE CLOCK. The bench calls minute 0 17:00 in New York. In US summer time the candles are in fact one hour later than that: the 10:30 oil report sits at
minute 1110 instead of 1050, the 08:30 data at 990 instead of 930, Monday's first candle at 120 instead of 60, in every year. ny() below measures the shift
in the file it is given (60 or 0 minutes) and puts the clock right, so it also works on repaired candles."""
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


FINALISTS = {}
