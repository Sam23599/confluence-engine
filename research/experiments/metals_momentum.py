"""Round 4: trades that follow a move on gold, silver, US oil and Brent. Built on the discovery part only (2009 to 2018).

Asked: does a move go on for the next half hour to two days, on 5- and 15-minute candles, by clearly more than the costs? Six ideas were written down before the first run.
293 different rules were tried, each twice: with the oil quotes as they are, and without their contract switches (see without_rolls). On top of that two tables of the average path were
looked at without logging: 11 steps around the settlement for two sizes of day, and 12 horizons after a 240-hour breakout. The numbers are averages per trade after costs over all four
markets, oil without switches unless it says otherwise. A normal day = average high-low range of the last 20 finished days.

 1 go on       After 0.3 to 1.5 normal days within 1 to 24 hours the move does not go on: -0.04 to +0.02 R. Between 08:20 and 12:00 New York it does a little (+0.06 R, t 1.3); in Asia
               and London it rather turns back.
 2 half hours  The first half hour of New York says nothing about the last one. But the hour before the settlement goes on in the day's direction, the more the bigger the day: finalist.
 3 breakouts   Of the last 4 to 24 hours: the costs eat them. The longer the range, the better: 72 hours +0.08 R (t 2.3), 240 hours +0.16 R (t 3.3), 480 hours +0.20 R (t 3.4), which is
               the slow 20-day breakout again. Trailing stops do not help. In the direction of the 4-hour trend 72 hours make +0.12 R (t 2.9), and with a box of 1.3 to 2 normal days
               +0.15 to +0.20 R (t 3.1 to 3.4): the best rule on ranges of three days or less, but not checked further (stops, late entry, random direction).
 4 pullbacks   To an average of the 15m or 1h chart inside a 4-hour or daily trend: at most +0.04 R before costs.
 5 quiet       Breakouts are better when the range is narrow for its length. True for ranges of 3, 5, 7, 10 and 15 days, not of 1 or 2: finalist. The narrowest day of seven is not enough.
 6 partner     Silver follows gold, and gold silver, by about as much as the costs within 2 hours; held for a day it is +0.12 R (t 2.9), but nearly all of that came before 2014. The oils
               do not follow each other.

Finalists
 box           Five looks a day (LOOKS). If the range of the last 240 trading hours (10 days) is at most 2.5 normal days high: a buy stop at its high and a sell stop at its low, each with
               its stop loss half a normal day away, valid until the next look. One cancels the other; no new orders while a trade is open. Whatever is open at the same look a day later is closed.
               Quotes as they are: 693 trades, +0.21 R, t 3.8, 8 of 10 years positive, random direction -0.02 R. Without switches: +0.21 R, t 4.0, 10 of 10 years. All 31 neighbours positive
               (+0.10 to +0.30 R). Weak: the oils made nothing before 2014, silver little after 2013; the best 10 of 299 weeks make half the profit; an hour late it is +0.12 R.
 settlement    60 minutes before the settlement (gold 13:30, silver 13:25, oils 14:30 New York): if the price has moved at least 1.4 normal days since yesterday's settlement, go with it.
               Stop a quarter of a normal day, out at the settlement. Quotes as they are: 340 trades, +0.26 R, t 3.5, 10 of 10 years, random direction -0.04 R. Without switches the same.
               Every threshold from 1.2 to 2.0 is positive and it grows with the threshold (1.5 would be rounder but has only 272 trades). The same rule at seven other hours: -0.17 to +0.08 R.
               Weak: nothing can be placed in advance; 30 minutes late it is +0.11 R, out 5 minutes early +0.14 R, 5 minutes late +0.20 R; US oil is thin (+0.11 R); the best 10 of 185 weeks
               make two thirds of the profit. In winter the oils settle at 01:00 in India; without those trades 300 are left with +0.27 R, t 3.4.

Orders use only what is known before their first candle (checked with cut and with changed futures). One trade at a time per market. Hours are trading hours.
    python experiments/metals_momentum.py 1 2 3          parts of the search in the order they were run (1 to 21); add  raw  for the oil quotes as they are"""
import functools, os, sys
import numba as nb, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, metals_lab as M

TAG, OILS = "momentum", ("WTIUSD", "BCOUSD")
SETTLE = {"XAUUSD": 1230, "XAGUSD": 1225, "WTIUSD": 1290, "BCOUSD": 1290}                       # 13:30, 13:25 and 14:30 New York, minutes since 17:00
PARTNER = {"XAGUSD": "XAUUSD", "XAUUSD": "XAGUSD", "BCOUSD": "WTIUSD", "WTIUSD": "BCOUSD"}


# ------------------------------------------------------------------------------------------------ tools
def cn(b, hours): return max(int(round(hours * 3_600_000 / b["step"])), 1)                       # hours in candles


def days(b):
    """High, low and number of every trading day, and for every candle which of them it belongs to."""
    new = np.concatenate([[True], b["day"][1:] != b["day"][:-1]]); f = np.flatnonzero(new)
    return np.maximum.reduceat(b["h"], f), np.minimum.reduceat(b["l"], f), f, np.cumsum(new) - 1


def unit(b, n=20):
    """A normal day in price units, for every candle: average range of the last n finished days."""
    hi, lo, _, k = days(b); return lab.shift(lab.sma(hi - lo, n), 1)[k]


@nb.njit
def _trail(h, l, c, F, D, OUT, W):
    """Leave at the next open once a candle closes further than W from the best price since the entry."""
    out = OUT.copy(); n = len(c)
    for k in range(len(F)):
        if F[k] < 0: continue
        best = c[F[k]]
        for j in range(F[k], min(OUT[k], n) - 1):
            best = max(best, h[j]) if D[k] == 1 else min(best, l[j])
            if (c[j] - best) * D[k] < -W[k]: out[k] = j + 1; break
    return out


@nb.njit
def _one(I, F, X, WHY, LAST):
    """One order or trade at a time: which rows a person could have taken."""
    keep = np.zeros(len(I), np.bool_); free = -1
    for k in range(len(I)):
        if I[k] < free: continue
        keep[k] = True
        if X[k] == X[k]: free = int(X[k]) + (WHY[k] != 3)
        else: free = max(LAST[k], I[k]) + 1 if F[k] != F[k] else I[k] + 1
    return keep


def finish(b, ev, trail=None):
    """Adds the trailing exit, then keeps one trade at a time. Of two orders placed together the one that fills first counts."""
    ev = ev[(ev.i > 0) & (ev.i < len(b["c"])) & np.isfinite(ev.sl)].reset_index(drop=True); m = len(ev)
    if not m: return ev
    g = lambda c, d, t: ev[c].to_numpy(t) if c in ev else np.full(m, d, t)
    go = lambda out: M._run(b["o"], b["h"], b["l"], b["c"], g("i", 0, np.int64), g("dir", 1, np.int64), g("kind", 0, np.int64), g("px", np.nan, float), g("sl", np.nan, float), g("tp", np.nan, float), g("last", 0, np.int64), out)
    r = go(g("out", 0, np.int64))
    if trail is not None: ev["out"] = _trail(b["h"], b["l"], b["c"], np.where(np.isfinite(r[:, 0]), r[:, 0], -1).astype(np.int64), g("dir", 1, np.int64), g("out", 0, np.int64), trail * ev.u.to_numpy()); r = go(g("out", 0, np.int64))
    z = np.lexsort((np.where(np.isfinite(r[:, 0]), r[:, 0], 1e18), ev.i.to_numpy())); ev, r = ev.iloc[z].reset_index(drop=True), r[z]
    return ev[_one(ev.i.to_numpy(np.int64), r[:, 0], r[:, 1], r[:, 4], g("last", 0, np.int64))].reset_index(drop=True)


def market(b, k, d, u, hold, stop):
    """Market orders at the open after candle k, stop in normal days, out after `hold` hours."""
    ok = (k + 1 < len(b["c"])) & np.isfinite(u[k]) & (d != 0); k, d = k[ok], d[ok].astype(int)
    return finish(b, pd.DataFrame(dict(i=k + 1, dir=d, sl=b["c"][k] - d * stop * u[k], out=k + 1 + cn(b, hold), u=u[k])))


def without_rolls(us_oil, brent, least=.003):
    """The oil quotes switch to the next contract once a month without any adjustment: a jump that nobody earned or lost. This takes the jumps out.

    In: the candles of US oil and Brent from M.load, same part, 5 minutes (resample afterwards). Out: the two corrected dicts and a table of the switches (market, time, minute, percent).
    Older prices are scaled, so the newest price stays the quoted one. The dicts that go in are not changed.
    How a switch is recognised: within one candle one oil moves and the other does not follow, and half an hour to three hours later the gap is still there. Looked for
      US oil   at the first candle of the day or from 16:35 New York, on the 17th to 24th (the contract ends around the 20th)
      Brent    from 14:30 to 14:50 New York, on the 9th to 16th up to 2015, on the 25th to 31st since 2016 (the exchange moved the last trading day)
    with `least` as the smallest size there. At these hours, and at 14:30 to 14:50 for US oil too, jumps of 1% or more that the other oil does not share at all count on any day of the month.
    One per month and oil, the largest. Smaller switches stay in: they cannot be told from noise. It looks ahead three hours, so it is for cleaning old candles, not for a signal.
    Tested on 2011 to 2018: 60 switches of US oil and 65 of Brent (2 to 12 a year, median size 0.8 and 0.9%); of 95 planted ones 92 were found at the right candle, median error 0.03 points.
    On other years (not looked at here) read the table first, and April 2020 by eye: US oil fell alone then, so a real move could be taken for a switch."""
    if us_oil["step"] != 300_000 or brent["step"] != 300_000: raise ValueError("5-minute candles, please; resample afterwards")
    log = lambda v: np.log(np.where(v > 0, v, np.nan)); t = np.intersect1d(us_oil["t"], brent["t"]); T = pd.to_datetime(t, unit="ms"); out, rows = [], []
    own = {b["sym"]: np.searchsorted(b["t"], t) for b in (us_oil, brent)}; p = {b["sym"]: log(b["c"][own[b["sym"]]]) for b in (us_oil, brent)}; day, year, month, first = T.day.to_numpy(), T.year.to_numpy(), year_month(T), np.concatenate([[True], np.diff(t) > 3_600_000])
    minute = (t % M.DAY) // 60_000; settle, edge = (minute >= 1290) & (minute <= 1310), first | (minute == 60) | (minute >= 1415)
    for b, other, usual, hours in ((us_oil, brent, (day >= 17) & (day <= 24) & edge, edge | settle), (brent, us_oil, np.where(year <= 2015, (day >= 9) & (day <= 16), day >= 25) & settle, settle)):
        i, x = own[b["sym"]], p[b["sym"]] - p[other["sym"]]; step = lambda v: np.concatenate([[0], np.diff(v)]); gap, mine, his = step(x), step(p[b["sym"]]), step(p[other["sym"]]); f, best = np.zeros(len(b["c"])), {}
        with np.errstate(invalid="ignore"): k = np.flatnonzero((np.abs(mine) > np.abs(his)) & ((usual & (np.abs(gap) >= least)) | (hours & (np.abs(gap) >= .01) & (np.abs(his) < .25 * np.abs(mine)))))
        for z in k[(k >= 36) & (k < len(x) - 36)]:
            if (np.median(x[z + 6:z + 36]) - np.median(x[z - 36:z])) / gap[z] > .5 and abs(gap[z]) > abs(gap[best.get(month[z], z)]) * (month[z] in best): best[month[z]] = z
        q = {**b, **{c: b[c].copy() for c in "ohlc"}}; c = log(b["c"])
        for z in best.values():
            g, w = gap[z], np.arange(i[z - 1] + 1, i[z] + 1); w = w[np.nanargmax((c[w] - c[w - 1]) * np.sign(g))]                 # the candle of its own chart: the other oil may open two hours later
            if t[z] - b["t"][w] >= 3_600_000 and .5 < np.log(b["o"][w] / b["c"][w - 1]) / g < 2: g = np.log(b["o"][w] / b["c"][w - 1])           # the other oil was still closed: the opening jump is the better measure
            f[:w] += g
            if abs(np.log(b["o"][w] / b["c"][w - 1])) < abs(g) / 2: q["o"][w] *= np.exp(g); q["h"][w], q["l"][w] = max(q["o"][w], q["c"][w]), min(q["o"][w], q["c"][w])            # the jump came inside the candle
            rows.append(dict(market=b["sym"], time=pd.Timestamp(b["t"][w], unit="ms"), minute=int(b["t"][w] % M.DAY // 60_000), percent=100 * (np.exp(g) - 1)))
        for c in "ohlc": q[c] *= np.exp(f)
        out.append(q)
    return out[0], out[1], pd.DataFrame(rows, columns=["market", "time", "minute", "percent"])


def year_month(T): return (T.year * 100 + T.month).to_numpy()


# ------------------------------------------------------------------------------------------------ the ideas
def follow(b, look=4, x=.5, hold=24, stop=1., lo=0, hi=1440):
    """1: the price moved x normal days or more within `look` hours (first candle that says so): go with it."""
    u, n, c = unit(b), cn(b, look), b["c"]; m = np.full(len(c), np.nan); m[n:] = (c[n:] - c[:-n]) / u[n:]
    s = np.where(m >= x, 1, np.where(m <= -x, -1, 0)); k = np.flatnonzero((s != 0) & (s != np.concatenate([[0], s[:-1]]))); k = k[k + 1 < len(c)]
    k = k[(b["minute"][k + 1] >= lo) & (b["minute"][k + 1] < hi)]
    return market(b, k, s[k], u, hold, stop)


def every(b, look=24, hold=24, stop=1., x=0.):
    """1, without a trigger: every `hold` hours in the direction of the last `look` hours."""
    u, n, c = unit(b), cn(b, look), b["c"]; k = np.arange(n, len(c) - 1, cn(b, hold)); m = (c[k] - c[k - n]) / u[k]
    return market(b, k, np.where(np.abs(m) >= x, np.sign(m), 0), u, hold, stop)


def at(b, minute):
    """For every trading day the candle that opens at this minute, -1 if there is none."""
    _, _, f, k = days(b); out = np.full(len(f), -1); j = np.flatnonzero(b["minute"] == minute); out[k[j]] = j; return out


def clock(b, ref=None, sig=1020, go=1350, end=1380, x=0., stop=.25, back=1, settle=False, flip=1, normal=20):
    """2: sign of the move from minute `ref` of the day before (back=1; 16:00 New York if not given) to minute `sig`; in at `go`, out at `end`. settle: all four count from the settlement."""
    if settle: s = (SETTLE if settle is True else settle)[b["sym"]]; ref, sig, go, end = s + (ref or 0), s + sig, s + go, s + end
    ref = 1380 if ref is None else ref
    u = unit(b, normal); r, s, g, e = (at(b, m) for m in (ref, sig, go, end)); r = np.concatenate([np.full(back, -1), r[:-back]]) if back else r
    ok = (r > 0) & (s > 0) & (g > 0) & (e > 0); r, s, g, e = r[ok], s[ok], g[ok], e[ok]; m = (b["c"][s - 1] - b["c"][r - 1]) / u[g]; ok = np.abs(m) >= max(x, 1e-9); m, g, e = m[ok], g[ok], e[ok]; d = np.sign(m).astype(int) * flip         # known prices only: the close before the minute
    return finish(b, pd.DataFrame(dict(i=g, dir=d, sl=b["c"][g - 1] - d * stop * u[g], out=e, u=u[g])))


def since(b, start=60, x=1.4, before=60, stop=.25):
    """2, measured from an hour of the same trading day instead of yesterday's settlement."""
    s = SETTLE[b["sym"]]; return clock(b, ref=start, sig=s - before, go=s - before, end=s, x=x, stop=stop, back=0)


def breakout(b, look=24, hold=48, stop=.5, trail=None, tight=None, trend=None, late=0):
    """3 and 5: stop orders at the high and the low of the last `look` hours, renewed every candle. tight: only if that range is at most so many normal days.
    late: no order waits; a market order follows so many candles after the break, with the same distance to the stop."""
    n, u = cn(b, look), unit(b); up, dn = lab.shift(lab.highest(b["h"], n), 1), lab.shift(lab.lowest(b["l"], n), 1); ok = (up - dn) <= (tight or np.inf) * u
    q = [pd.DataFrame(dict(i=k, dir=d, kind=1, px=p[k], sl=p[k] - d * stop * u[k], last=k, out=k + cn(b, hold), u=u[k])) for d, p, k in ((1, up, np.flatnonzero(ok & (b["h"] >= up))), (-1, dn, np.flatnonzero(ok & (b["l"] <= dn))))]
    ev = pd.concat(q)
    if trend is not None: w = lab.shift(trending(b, trend).astype(float), 1); ev = ev[w[ev.i.to_numpy()] == ev.dir]
    if late: ev["i"] += late; ev = ev[ev.i < len(b["c"])]; ev["kind"], ev["sl"], ev["out"] = 0, b["c"][ev.i.to_numpy() - 1] - ev.dir * stop * ev.u, ev.out + late
    return finish(b, ev, trail)


LOOKS = (330, 600, 870, 1020, 1200)                                                             # 22:30, 03:00, 07:30, 10:00, 13:00 New York = about 08:30, 13:00, 17:30, 20:00, 23:00 in India


def by_hand(b, look=240, stop=.5, hold_days=2, tight=None, wait=None, looks=LOOKS, tp=None, late=0, normal=20, trend=None):
    """3 and 5 for a person: at each look both stop orders are placed at the high and low of the last `look` hours, with the stop loss attached, and stay until the next look.
    Whatever is still open at the same look `hold_days` trading days later (or after `wait` looks) is closed by hand. late: a market order follows so many candles after the break instead."""
    n, u = cn(b, look), unit(b, normal); up, dn = lab.shift(lab.highest(b["h"], n), 1), lab.shift(lab.lowest(b["l"], n), 1)
    q = np.column_stack([at(b, m) for m in looks]).ravel(); w = q[q >= 0]; end = np.concatenate([w[1:], [len(b["c"])]]) - 1; z = np.minimum(np.arange(len(w)) + (wait or hold_days * len(looks)), len(w) - 1); out = w[z]
    ok = np.isfinite(up[w]) & np.isfinite(u[w]) & (out > w)
    if tight: ok &= (up[w] - dn[w]) <= tight * u[w]
    w, end, out = w[ok], end[ok], out[ok]
    ev = pd.concat([pd.DataFrame(dict(i=w, dir=d, kind=1, px=p[w], sl=p[w] - d * stop * u[w], last=end, out=out, u=u[w])) for d, p in ((1, up), (-1, dn))])
    if trend: a = trending(b, trend); ev = ev[a[ev.i.to_numpy() - 1] == ev.dir]
    if tp: ev["tp"] = ev.px + ev.dir * tp * ev.u
    ev = finish(b, ev)
    if late: t = M.simulate(b, ev); i = t.fill_i.to_numpy(np.int64) + late; k = i < len(b["c"]); ev = pd.DataFrame(dict(i=i[k], dir=t.dir[k], sl=b["c"][i[k] - 1] - t.dir[k] * stop * t.u[k], out=t.out[k], u=t.u[k])); ev = finish(b, ev[ev.out > ev.i])
    return ev


def trending(b, tf="4h", fast=20, slow=50):
    """1 / -1 / 0 for every candle: the faster average above / below the slower one and the price on the same side, from closed candles of the higher chart."""
    a = lab.htf(b, tf); f, s = lab.ema(a["c"], fast), lab.ema(a["c"], slow); w = np.where((f > s) & (a["c"] > s), 1, np.where((f < s) & (a["c"] < s), -1, 0)).astype(float); w[:slow] = 0
    return np.nan_to_num(lab.up(w, a["map"])).astype(int)


def pullback(b, chart="1h", n=20, trend="4h", rest=6, hold=24, stop=.5):
    """4: in a trend of the higher chart, a limit order waits at the average of the last n candles of `chart`; the price must have stayed clear of it for `rest` hours."""
    a, u = lab.htf(b, chart), unit(b); e = lab.up(lab.ema(a["c"], n), a["map"]); w = trending(b, trend); q = []
    for d in (1, -1):
        gap = (b["l"] - e) if d == 1 else (e - b["h"]); clear = lab.lowest(gap, cn(b, rest)) > 0; k = np.flatnonzero(clear & (w == d)) + 1; k = k[k < len(e)]
        k = k[(b["l"][k] <= e[k - 1]) if d == 1 else (b["h"][k] >= e[k - 1])]; p = e[k - 1]                      # only orders that are reached matter
        q.append(pd.DataFrame(dict(i=k, dir=d, kind=2, px=p, sl=p - d * stop * u[k], last=k, out=k + cn(b, hold), u=u[k])))
    return finish(b, pd.concat(q))


def narrow_day(b, n=7, hold=24, stop=.5, inside=False):
    """5: yesterday's range was the smallest of n days: stop orders at its high and low, valid all day."""
    hi, lo, f, _ = days(b); r, u = hi - lo, unit(b); y = np.arange(n, len(f) - 1); ok = r[y] <= pd.Series(r).rolling(n).min().to_numpy()[y]
    if inside: ok &= (hi[y] <= hi[y - 1]) & (lo[y] >= lo[y - 1])
    y = y[ok]; i, last = f[y + 1], np.concatenate([f[1:], [len(b["c"])]])[y + 1] - 1
    return finish(b, pd.concat([pd.DataFrame(dict(i=i, dir=d, kind=1, px=p[y], sl=p[y] - d * stop * u[i], last=last, out=last + cn(b, hold), u=u[i])) for d, p in ((1, hi), (-1, lo))]))


def partner(b, look=.25, x=.15, gap=.1, hold=1, stop=.25):
    """6: the partner moved x normal days or more within `look` hours and this market at least `gap` less: go in the partner's direction."""
    t0 = b["t"][b["lo"]]; part = next(p for p, (a, z) in M.PARTS.items() if pd.Timestamp(a).timestamp() * 1000 <= t0 < pd.Timestamp(z).timestamp() * 1000)
    a = M.load(PARTNER[b["sym"]], b["tf"], part); n = cn(b, look); f = lambda q: np.concatenate([np.full(n, np.nan), (q["c"][n:] - q["c"][:-n]) / unit(q)[n:]])
    j = np.searchsorted(a["t"], b["t"]); j = np.minimum(j, len(a["t"]) - 1); lead = np.where(a["t"][j] == b["t"], f(a)[j], np.nan); own = f(b); d = np.sign(lead)
    s = (np.abs(lead) >= x) & ((lead - own) * d >= gap); s &= ~np.concatenate([[False], s[:-1]]); k = np.flatnonzero(s)
    return market(b, k, d[k], unit(b), hold, stop)


# ------------------------------------------------------------------------------------------------ looking
def look(name, fn, tf="5m", markets=M.MARKETS, **kw):
    """One counted variant, and what is free after that: results before costs per market and half."""
    t = M.run(fn, markets=markets, name=f"{TAG} {tf} {name}", tf=tf, **kw)
    if len(t) >= 5:
        h = np.where(pd.to_datetime(t.t, unit="ms").dt.year <= 2013, 1, 2)
        print("      before costs, 2009-13 / 2014-18: " + "   ".join(f"{s[:3]} {x[h[x.index] == 1].gross.mean():+.3f} / {x[h[x.index] == 2].gross.mean():+.3f}" for s, x in t.groupby("sym")) + f"   costs {(t.gross - t.net).mean():.3f}", flush=True)
    return t


def coarse(part):
    if part == "1":
        for L in (1, 4, 24, 72):
            for H in (4, 24): look(f"every {H} h with the last {L} h", every, look=L, hold=H)
        for L, x in ((1, .3), (1, .5), (4, .5), (4, 1.), (24, 1.), (24, 1.5)):
            for H in (4, 24): look(f"go on {L} h {x} hold {H}", follow, look=L, x=x, hold=H)
    if part == "2":
        look("first half hour, last half hour (16:00)", clock)
        look("day until 15:30, last half hour (16:00)", clock, sig=1350)
        look("day until settlement - 30 min, last half hour", clock, settle=True, sig=-30, go=-30, end=0)
        look("the same, moves of half a normal day", clock, settle=True, sig=-30, go=-30, end=0, x=.5)
        for m in (900, 960, 1020, 1080, 1140, 1200): look(f"day until {m // 60 - 7:02d}:00, to 16:00, moves of 0.3", clock, sig=m, go=m, end=1380, x=.3, stop=.5)
    if part == "3":
        for L in (4, 12, 24, 72):
            for s in (.5, 1.): look(f"breakout {L} h stop {s} hold 48", breakout, look=L, stop=s, hold=48)
            look(f"breakout {L} h stop 0.5 trail 1 hold 120", breakout, look=L, stop=.5, trail=1., hold=120)
    if part == "4":
        for q, n, w in (("15m", 50, "4h"), ("1h", 20, "4h"), ("1h", 50, "4h"), ("1h", 20, "1d"), ("1h", 50, "1d")):
            for H in (8, 24): look(f"pullback {q} {n} in {w} hold {H}", pullback, chart=q, n=n, trend=w, hold=H)
    if part == "5":
        for L, q in ((4, .15), (8, .25), (24, .6)):
            for H in (8, 24): look(f"quiet {L} h range {q} hold {H}", breakout, look=L, tight=q, stop=.5, hold=H)
        for n, ins in ((7, False), (4, True)): look(f"narrowest day of {n}{' inside' if ins else ''}", narrow_day, n=n, inside=ins)
    if part == "6":
        for L, x, g in ((.25, .15, .1), (.25, .3, .15), (1, .3, .2)):
            for H in (.5, 2): look(f"partner {L} h {x} gap {g} hold {H}", partner, look=L, x=x, gap=g, hold=H)


def follow_up(part):
    """After the coarse look only breakouts of longer ranges and breakouts from narrow ranges had more than twice the costs in both halves and on most markets."""
    if part == "7":                                                                                # does it grow with the length of the range? with and without the 4-hour trend
        for L in (24, 48, 72, 96, 120, 240):
            if L not in (24, 72): look(f"breakout {L} h stop 0.5 hold 48", breakout, look=L, stop=.5, hold=48)
            look(f"breakout {L} h with the 4h trend, stop 0.5 hold 48", breakout, look=L, stop=.5, hold=48, trend="4h")
    if part == "8":                                                                                # narrow ranges: the same share of a normal range for each length
        for L, qs in ((24, (.5, .7, .8)), (48, (.7, .85, 1.)), (72, (.9, 1.1, 1.3))):
            for q in qs: look(f"quiet {L} h range {q} hold 48", breakout, look=L, tight=q, stop=.5, hold=48)
            look(f"quiet {L} h range {qs[1]} hold 48 with the 4h trend", breakout, look=L, tight=qs[1], stop=.5, hold=48, trend="4h")
    if part == "9":                                                                                # neighbours of the 240-hour (10-day) breakout, one setting at a time
        for L in (168, 192, 300, 360, 480): look(f"breakout {L} h stop 0.5 hold 48", breakout, look=L, stop=.5, hold=48)
        for H in (4, 8, 12, 24, 36, 72, 96): look(f"breakout 240 h stop 0.5 hold {H}", breakout, look=240, stop=.5, hold=H)
        for q in (.25, .35, .75, 1., 1.5): look(f"breakout 240 h stop {q} hold 48", breakout, look=240, stop=q, hold=48)
    if part == "10":                                                                               # neighbours of the breakout from a narrow 72-hour (3-day) range
        for q in (1.2, 1.5, 1.7): look(f"quiet 72 h range {q} hold 48", breakout, look=72, tight=q, stop=.5, hold=48)
        for L, q in ((60, 1.1), (96, 1.4), (120, 1.5), (240, 2.2)): look(f"quiet {L} h range {q} hold 48", breakout, look=L, tight=q, stop=.5, hold=48)
        for H in (12, 24, 36, 72): look(f"quiet 72 h range 1.2 hold {H}", breakout, look=72, tight=1.2, stop=.5, hold=H)
        for q in (.3, .75, 1.): look(f"quiet 72 h range 1.2 stop {q} hold 48", breakout, look=72, tight=1.2, stop=q, hold=48)
    if part == "11":                                                                               # can a person trade it? orders placed at five looks a day; market orders that come late; 15m candles
        look("by hand 240 h stop 0.5, 2 days", by_hand)
        for q in (1, 3, 6, 12, 48): look(f"breakout 240 h stop 0.5 hold 48, {5 * q} minutes late", breakout, look=240, late=q)
        look("breakout 240 h stop 0.5 hold 48", breakout, tf="15m", look=240)
        look("by hand 240 h stop 0.5, 2 days", by_hand, tf="15m")
    if part == "12":                                                                               # narrow ranges for several lengths: 0.65, 0.8 and 0.95 times the square root of the days
        for L, qs in ((120, (1.8, 2.1)), (168, (1.7, 2.1, 2.5)), (240, (2., 2.5, 3., 3.5)), (360, (2.5, 3.1, 3.7))):
            for q in qs: look(f"quiet {L} h range {q} hold 48", breakout, look=L, tight=q)
        look("by hand 240 h stop 0.5, 2 days, range 2.5", by_hand, tight=2.5); look("by hand 240 h stop 0.5, 2 days, range 3", by_hand, tight=3.)
    if part == "13":                                                                               # every neighbour of: by hand, 240 h, range 2.5, stop 0.5, 2 days
        z = dict(tight=2.5)
        for L in (192, 216, 264, 288, 336): look(f"by hand box 2.5, look {L}", by_hand, look=L, **z)
        for q in (2., 2.2, 2.8, 3.5): look(f"by hand box {q}", by_hand, tight=q)
        for q in (.3, .4, .6, .75, 1.): look(f"by hand box 2.5, stop {q}", by_hand, stop=q, **z)
        for q in (1, 3, 4): look(f"by hand box 2.5, {q} days", by_hand, hold_days=q, **z)
        for n, q in (("3 looks", (330, 870, 1200)), ("5 looks, an hour later", (390, 660, 930, 1080, 1260)), ("2 looks", (600, 1200))): look(f"by hand box 2.5, {n}", by_hand, looks=q, **z)
        for q in (10, 40): look(f"by hand box 2.5, normal day of {q} days", by_hand, normal=q, **z)
        for q in (1, 3, 6, 12): look(f"by hand box 2.5, {5 * q} minutes late", by_hand, late=q, **z)
        look("by hand box 2.5", by_hand, tf="15m", **z)
    if part == "14":                                                                               # a faster relative (3-day box, with the 4-hour trend), targets, and the partner idea with longer holds
        for L, qs in ((72, (1.1, 1.3, 1.5, 2., None)), (120, (1.5, 1.8, 2.1)), (240, (2.5,))):
            for q in qs: look(f"by hand box {q}, look {L}, with the 4h trend", by_hand, look=L, tight=q, trend="4h")
        for L, q in ((72, 1.3), (72, 1.5), (120, 1.8)): look(f"by hand box {q}, look {L}", by_hand, look=L, tight=q)
        for q in (1., 1.5, 2.): look(f"by hand box 2.5, target {q}", by_hand, tight=2.5, tp=q)
        for H in (4, 8, 24): look(f"partner 0.25 h 0.3 gap 0.15 hold {H} stop 0.5", partner, markets=["XAUUSD", "XAGUSD"], look=.25, x=.3, gap=.15, hold=H, stop=.5)
        look("the settlement half hour, moves of a normal day", clock, settle=True, sig=-30, go=-30, end=0, x=1.)
        look("the hour before the settlement, moves of a normal day", clock, settle=True, sig=-60, go=-60, end=0, x=1.)
    if part == "15":                                                                               # the settlement: after a big day the last minutes before it go on in the day's direction. Large enough?
        z = dict(settle=True, end=0)
        for x in (1., 1.5):
            for g in (-120, -90, -60, -45, -30, -15):
                if (x, g) not in ((1., -60), (1., -30)): look(f"settlement: {-g} minutes before, moves of {x}", clock, sig=g, go=g, x=x, **z)
        for q in (.15, .5): look(f"settlement: 60 minutes before, moves of 1.0, stop {q}", clock, sig=-60, go=-60, x=1., stop=q, **z)
        look("settlement: 60 minutes before, moves of 0.5", clock, sig=-60, go=-60, x=.5, **z)
        look("settlement: against the day, for 15 minutes after it, moves of 1.0", clock, sig=0, go=0, x=1., settle=True, end=15, flip=-1)
    if part == "16":                                                                               # neighbours of the settlement trade
        z = dict(settle=True, end=0)
        for x in (1.2, 1.3, 1.4, 1.6, 1.75, 2.):
            for g in (-60, -45): look(f"settlement: {-g} minutes before, moves of {x}", clock, sig=g, go=g, x=x, **z)
        for q in (.15, .2, .3, .4, .5): look(f"settlement: 60 minutes before, moves of 1.4, stop {q}", clock, sig=-60, go=-60, x=1.4, stop=q, **z)
        for e in (-10, -5, 5, 15, 30): look(f"settlement: 60 minutes before, moves of 1.4, out at {e:+d}", clock, sig=-60, go=-60, x=1.4, settle=True, end=e)
        for g in (-55, -45, -30): look(f"settlement: seen 60, in {-g} minutes before, moves of 1.4", clock, sig=-60, go=g, x=1.4, **z)
        for q in (10, 40): look(f"settlement: 60 minutes before, moves of 1.4, normal day of {q}", clock, sig=-60, go=-60, x=1.4, normal=q, **z)
    if part == "17":                                                                               # the same trade at other hours, where nobody has to trade: should be nothing
        for g in (-360, -300, -240, -180, -120, 60, 120): look(f"other hours: in {g:+d}, out {g + 60:+d} minutes from the settlement, moves of 1.4", clock, settle=True, sig=g, go=g, end=g + 60, x=1.4)
    if part == "18":                                                                               # box: how many looks to hold; settlement: other yardsticks for "the day has moved", one time for both metals
        for q in (2, 3, 4, 5, 6, 7, 8, 12): look(f"by hand box 2.5, out after {q} looks", by_hand, tight=2.5, wait=q)
        z = dict(sig=-60, go=-60, end=0)
        for x in (1.25, 1.4, 1.5): look(f"settlement: 60 minutes before, moves of {x}, prices known", clock, settle=True, x=x, **z)
        look("settlement: 60 minutes before, 24-hour move of 1.4", clock, settle=True, ref=-60, x=1.4, **z)
        look("settlement: 60 minutes before, moves of 1.4, silver at 13:30 too", clock, settle={**SETTLE, "XAGUSD": 1230}, x=1.4, **z)
        for m, n in ((60, "18:00"), (600, "03:00")): look(f"settlement: 60 minutes before, moves of 1.4 since {n}", since, start=m, x=1.4)
    if part == "19":                                                                               # the box again with every neighbour of the one-day version
        z = dict(tight=2.5, hold_days=1)
        for L in (168, 192, 216, 264, 288, 336): look(f"box 2.5, 1 day, look {L}", by_hand, look=L, **z)
        for q in (2., 2.2, 2.8, 3., 3.5, None): look(f"box {q}, 1 day", by_hand, tight=q, hold_days=1)
        for q in (.25, .3, .4, .6, .75, 1.): look(f"box 2.5, 1 day, stop {q}", by_hand, stop=q, **z)
        for n, q in (("2 looks", (600, 1200)), ("3 looks", (330, 870, 1200)), ("5 looks, an hour later", (390, 660, 930, 1080, 1260))): look(f"box 2.5, 1 day, {n}", by_hand, looks=q, **z)
        for q in (10, 40): look(f"box 2.5, 1 day, normal day of {q} days", by_hand, normal=q, **z)
        for q in (1, 3, 6, 12): look(f"box 2.5, 1 day, {5 * q} minutes late", by_hand, late=q, **z)
        for q in (.5, 1., 1.5): look(f"box 2.5, 1 day, target {q}", by_hand, tp=q, **z)
        look("box 2.5, 1 day", by_hand, tf="15m", **z)
    if part == "20":                                                                               # strong moves again, only at certain hours of the day
        for n, a, z in (("Asia", 60, 600), ("London morning", 600, 920), ("New York morning", 920, 1140), ("New York afternoon", 1140, 1380)):
            for L, x in ((1, .5), (4, 1.)): look(f"go on {L} h {x} hold 4, {n}", follow, look=L, x=x, hold=4, stop=.5, lo=a, hi=z)
    if part == "21":                                                                               # who can take the settlement trade? India is awake from 08:00 to 24:00: metals all year, oil only in US summer time (settlement at 24:00 there, 01:00 in winter)
        look("settlement finalist, gold and silver only", settlement, markets=["XAUUSD", "XAGUSD"]); look("settlement finalist, oil only", settlement, markets=list(OILS)); look("settlement finalist, only when India is awake", settlement, awake=True)


def us_summer(t):
    """True on days with summer time in New York (second Sunday of March to first Sunday of November)."""
    T = pd.to_datetime(t, unit="ms"); sunday = lambda y, m, k: pd.Timestamp(y, m, 1) + pd.Timedelta(days=(6 - pd.Timestamp(y, m, 1).dayofweek) % 7 + 7 * (k - 1)); return np.array([sunday(x.year, 3, 2) <= x < sunday(x.year, 11, 1) for x in T], bool)


def settlement(b, moved=1.4, before=60, stop=.25, awake=False):
    """Finalist: `before` minutes before the settlement, if the price has moved `moved` normal days or more since yesterday's settlement, go with it; out at the settlement.
    awake: leave out the oils in US winter time, when they settle at 01:00 in India."""
    ev = clock(b, settle=True, sig=-before, go=-before, end=0, x=moved, stop=stop); return ev[us_summer(b["t"][ev.i.to_numpy()])] if awake and b["sym"] in OILS else ev


FINALISTS = {"box": dict(fn=by_hand, kw=dict(look=240, tight=2.5, stop=.5, hold_days=1), markets=M.MARKETS, tf="5m"),
             "settlement": dict(fn=settlement, kw=dict(moved=1.4, before=60, stop=.25), markets=M.MARKETS, tf="5m")}


def load(sym, tf="5m", part="discovery", raw=M.load):
    """Like M.load, with the contract switches of the two oils taken out."""
    if sym not in OILS: return raw(sym, tf, part)
    b = without_rolls(*(raw(x, "5m", part) for x in OILS))[OILS.index(sym)]
    if tf == "5m": return b
    q = lab.resample({k: b[k] for k in ("t", "o", "h", "l", "c", "v", "qv", "n", "tb")}, lab.STEP[tf]); q.update(sym=sym, tf=tf, step=lab.STEP[tf], day=q["t"] // M.DAY, minute=(q["t"] % M.DAY) // 60_000); q["dow"] = (q["day"] + 3) % 7
    q["lo"] = int(np.searchsorted(q["t"], b["t"][b["lo"]])); return q


if __name__ == "__main__":
    TAG = "momentum" if "raw" in sys.argv else "momentum, no switches,"
    M.load = functools.lru_cache(None)(M.load if "raw" in sys.argv else load)
    for p in sys.argv[1:]: coarse(p); follow_up(p)
