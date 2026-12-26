"""Does price come back after it has run too far? Trading against a stretched move on gold, silver, US oil and Brent, for 15 minutes to 12 hours.
Written on 26 December 2026; discovery part only (2009 to 2018), with the clock repaired that morning.

    python -m experiments.metals_reversion            all settings again, half a minute, 274 lines in the registry

WHAT CAME OUT: nothing passed. 270 different settings of 17 ideas (four of them ran twice under another name). None with 300 trades or more earns +0.08 R after
costs or reaches a t of 2; the marks are +0.08 R and 3. On gold and silver alone the best of them makes +0.035 R with t 1.5.
R here is one normal day's range, because the stop is that far away; costs are about 0.03 of it. All settings with 300 trades or more, average per trade:
                                                                          before costs           after costs
     1  far from the 12-hour or 5-day average                             -0.02 to +0.02         -0.05 to -0.01
     2  far from the day's mean price                                     -0.03 to  0.00         -0.06 to -0.03
     3  far from yesterday's close                                        -0.05 to -0.01         -0.08 to -0.03
     4  fast move in 5 minutes to a day, any trend (also 14)              -0.04 to  0.00         -0.07 to -0.03
     5  back inside yesterday's range, up to half a day outside            0.00 to +0.03         -0.03 to  0.00
     6  back inside the Asian range                                       -0.01 to  0.00         -0.04 to -0.03
     7  quiet hours                                                        0.00 to +0.02         -0.03 to -0.01
     8  Monday gap (only gaps of 0.2 and more show +0.03, 275 trades)     -0.02 to +0.02         -0.05 to -0.01
     9  08:30 New York; 10 pit; London open                               -0.03 to +0.02         -0.06 to -0.01
    11  one market ahead of its partner                                   -0.01 to +0.02         -0.04 to -0.01
    12  pullback in the daily trend (the trend alone: +0.01 and -0.02)    -0.01 to +0.06         -0.04 to +0.03
    13  sessions; the Asian move in oil only: up to +0.07 and +0.04       -0.03 to  0.00         -0.06 to -0.03
    15  oil report, gold fix, settlement                                  -0.07 to +0.03         -0.09 to  0.00
    17  resting orders against the move, stop half a day away             -0.09 to -0.03         -0.15 to -0.09
So after a stretch these markets are as likely to go on as to come back. Orders waiting further out lose even before costs.

THE STRONGEST HINT, not a finalist. Price was far outside yesterday's range today and now closes back inside: go with the return, stop one normal day away,
out after 12 hours.
    0.65 normal days outside     294 trades, +0.07 R, t 1.9, 7 of 10 years positive, without the 5 best weeks +0.02 R
    0.8 normal days outside      137 trades, +0.15 R, t 2.5, 8 of 10 years positive, without the 5 best weeks +0.05 R
    the same trades in a random direction: -0.02 to -0.06 R
For it:     long and short alike, both halves positive, the same with the range of the last 2 or 5 days, and also when one bad tick cannot make the signal.
Against it: too few trades. Mostly oil; gold and silver alone make +0.05 and +0.08 R with t 1.2. Half an hour of delay, and the metals lose. Nothing with the Asian
            range, nothing measured from yesterday's close, a third or less when the 24 hours before take the place of yesterday. With six looks a day t is about 1.
And luck:   if none of the settings with 100 trades or more earned anything, the best of them would still show t 2.6 in half of all cases, and 2.8, the best one here,
            or more in 38% (chance() resamples the weeks of all settings together).

TWO TRAPS ON THE WAY. The stop was first measured from the signal's close: after a jump before the delayed entry one silver trade had almost no risk and "earned"
31 R. It is now measured from the last close before the entry. And the oil candles go over to the next contract without adjustment: oil trades near such a jump
(49 in US oil, 82 in Brent, 0.3% or more) are left out by changes() and clean(). Smaller ones are still in; gold and silver have none.

THE IDEAS, written down before the first run
     1  average      price is far from its 12-hour average, and comes back
     2  day mean     price is far from the mean price of the day so far, and comes back
     3  close        price is far from yesterday's close, and comes back
     4  fast move    a fast fall (or rise) in 1 or 4 hours is partly given back; a fall in a healthy daily trend more so than others
     5  failed day   price leaves yesterday's range, does not get far and closes back inside: it goes on to the other side
     6  failed Asia  the same with the range of the Asian hours, after the London open
     7  quiet        between the New York close and the London open price only swings around its average
     8  gap          the gap between Friday's close and Sunday night is filled
     9  news         the first 15 minutes after 08:30 New York go too far
    10  pit          the first 15 minutes after the pit opens (08:20 metals, 09:00 oil) go too far
    11  pair         gold runs away from silver, or US oil from Brent, and the two meet again
What would count: the marks in metals_lab.py. Before that, a coarse look with the same yardstick for all: enter against the move, one candle later than
possible, stop one normal day's range away, out after 1, 4 or 12 hours. An idea is followed up only if it shows before costs on both metals or both oils
and in both halves (2009 to 2013, 2014 to 2018). A normal day's range is the average of high minus low over the 20 days before.

SECOND LIST, written after the first look (77 settings, nothing above its costs in all markets) and before running it: what the first list left out
    12  with trend   idea 4 only with the daily trend (50-day average), and falls or rises over 1 and 2 days as well
    13  sessions     yesterday's move faded from 08:00 in India, the Asian move from the London open, the London move from 08:30 New York, the US move overnight
    14  one candle   a jump of a fifth of a normal day in 5 or 15 minutes is given back
    15  events       the first 15 minutes after the oil stock report (Wednesday 10:30), the half hour before the 10:00 gold fix and before the settlement
    16  deeper       ideas 5 and 8 with larger distances: does the effect grow with the distance?
    17  resting      buy and sell orders placed at 08:00 India or at the London open, some way from the price or beyond yesterday's range, stop and target attached
Followed up after that: 12 (a day's pullback in the trend), 13 (oil) and 16 (failed breaks), with the neighbours of every setting.
"""
import os, sys
from functools import lru_cache
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numba as nb, numpy as np, pandas as pd
import lab, metals_lab as M

MATE = {"XAUUSD": "XAGUSD", "XAGUSD": "XAUUSD", "WTIUSD": "BCOUSD", "BCOUSD": "WTIUSD"}
PIT = {"XAUUSD": 920, "XAGUSD": 920, "WTIUSD": 960, "BCOUSD": 960}


# ------------------------------------------------------------------------------------------------ what is known at the close of a candle
def base(b):
    """Daily values brought down to the candles. k = row of the trading day, A = normal day's range, pc/ph/pl = yesterday's close, high and low."""
    if "rev" in b: return b["rev"]
    u, first, k = np.unique(b["day"], return_index=True, return_inverse=True); n = len(b["t"]); last = np.r_[first[1:], n] - 1
    H, L, C = np.maximum.reduceat(b["h"], first), np.minimum.reduceat(b["l"], first), b["c"][last]; y = lambda x: lab.shift(np.asarray(x, float), 1)[k]
    sma = lab.sma(C, 50); trend = np.where(np.isfinite(sma), np.where((C > sma) & (sma > lab.shift(sma, 5)), 1., np.where((C < sma) & (sma < lab.shift(sma, 5)), -1., 0.)), np.nan)
    w = (b["day"] + 3) // 7; we = np.r_[np.flatnonzero(np.diff(w)), n - 1]                                                       # last candle of each week
    b["rev"] = dict(k=k, first=first, last=last, A=y(lab.sma(H - L, 20)), pc=y(C), ph=y(H), pl=y(L), trend=y(trend), end=we[np.searchsorted(we, np.arange(n))], live=b["h"] > b["l"], start=first[k]); return b["rev"]


@nb.njit(cache=True)
def _free(i, out):
    keep, free = np.zeros(len(i), np.bool_), -1
    for k in range(len(i)):
        if i[k] >= free: keep[k] = True; free = out[k]
    return keep


@nb.njit(cache=True)
def _day_max(x, start):
    r = x.copy()
    for i in range(1, len(x)):
        if start[i] == start[i - 1]: r[i] = max(r[i - 1], x[i])
    return r


def orders(b, sig, hold, stop=1., late=1, target=None, trend=0):
    """sig: one number per candle, +1 buy, -1 sell, known at its close. Market order at the open `late` candles later than possible, one trade at a time.
    stop, target: distance in normal day's ranges from the last close before the entry (measured from the signal's close, a jump in between can leave
    almost no risk and blow up the result in R). trend: 1 = only with the daily trend, -1 = only against it. No entry on stale prices or in the closed hour, no trade over a weekend."""
    x = base(b); sig = sig if not trend else np.where(np.sign(sig) == trend * x["trend"], sig, 0.); s = np.flatnonzero((np.nan_to_num(sig) != 0) & np.isfinite(x["A"]) & x["live"]); i = s + 1 + late; q = i < len(b["t"]) - 2; s, i = s[q], i[q]
    q = x["live"][i - 1] & (b["minute"][i] >= 60) & (x["end"][s] == x["end"][i]); s, i = s[q], i[q]; out = np.minimum(i + hold, x["end"][i]); q = out > i; s, i, out = s[q], i[q], out[q]
    q = _free(i, out); s, i, out = s[q], i[q], out[q]; d = np.sign(sig[s]).astype(int); e = b["c"][i - 1]; ev = dict(i=i, dir=d, sl=e - d * stop * x["A"][s], out=out, trend=x["trend"][s], s=s)
    if target: ev["tp"] = e + d * target * x["A"][s]
    return pd.DataFrame(ev)


def against(z, k): return np.where(z >= k, -1., np.where(z <= -k, 1., 0.))
def first_of(q): return q & ~np.r_[False, q[:-1]]


# ------------------------------------------------------------------------------------------------ the eleven ideas
def average(b, k, hold, n=144, **o): x = base(b); return orders(b, against((b["c"] - lab.sma(b["c"], n)) / x["A"], k), hold, **o)


def day_mean(b, k, hold, since=600, **o):
    x = base(b); p = (b["h"] + b["l"] + b["c"]) / 3; s = np.cumsum(p); a = x["start"]; m = (s - s[a] + p[a]) / (np.arange(len(p)) - a + 1)
    return orders(b, against((b["c"] - m) / x["A"], k) * (b["minute"] >= since), hold, **o)


def trend_of(b, days):
    """+1 / -1: yesterday's close above / below its average over so many days, and that average rising / falling over 5 days."""
    x = base(b); C = b["c"][x["last"]]; m = lab.sma(C, days); p = lab.shift(m, 5); return lab.shift(np.where(np.isfinite(p), np.where((C > m) & (m > p), 1., np.where((C < m) & (m < p), -1., 0.)), np.nan), 1)[x["k"]]


def pullback(b, k, hold=144, n=288, days=50, at=None, **o):
    """Price moved k normal days or more against the daily trend within n candles: enter with the trend. at = only at these minutes (the looks of the day)."""
    x = base(b); z = against((b["c"] - lab.shift(b["c"], n)) / x["A"], k); t = np.nan_to_num(trend_of(b, days)); q = (z * t > 0) & (np.isin(b["minute"], np.array(at) - 5) if at is not None else True); return orders(b, np.where(q, t, 0.), hold, **o)


def only_trend(b, hold=144, days=50, **o): return orders(b, np.nan_to_num(trend_of(b, days)), hold, **o)                      # the yardstick: the trend without the pullback


def close(b, k, hold, **o): x = base(b); return orders(b, against((b["c"] - x["pc"]) / x["A"], k), hold, **o)


def fast(b, n, k, hold, **o): x = base(b); return orders(b, against((b["c"] - lab.shift(b["c"], n)) / x["A"], k), hold, **o)


def failed_day(b, beyond, hold, days=1, seen="wick", **o):
    """Outside the range of the last `days` days by at least `beyond` normal days at some time today, now the first close back inside. seen = "close": the
    far point must have been a closing price, so that a single bad tick cannot make a signal."""
    x = base(b); H, L = (np.maximum.reduceat(b["h"], x["first"]), np.minimum.reduceat(b["l"], x["first"])); H, L = (lab.shift(f(np.asarray(v, float), days), 1)[x["k"]] for f, v in ((lab.highest, H), (lab.lowest, L)))
    up, dn = (_day_max(b["h"], x["start"]), -_day_max(-b["l"], x["start"])) if seen == "wick" else (_day_max(b["c"], x["start"]), -_day_max(-b["c"], x["start"])); a = (up >= H + beyond * x["A"]) & (b["c"] < H); z = (dn <= L - beyond * x["A"]) & (b["c"] > L)
    return orders(b, np.where(first_of(a), -1., np.where(first_of(z), 1., 0.)), hold, **o)


def failed_roll(b, beyond, hold, n=288, back=144, **o):
    """The same without calendar days: the range is that of the n candles that ended `back` candles ago, the far point one of the last `back` candles."""
    x = base(b); H, L = lab.shift(lab.highest(b["h"], n), back), lab.shift(lab.lowest(b["l"], n), back); a = (lab.highest(b["h"], back) >= H + beyond * x["A"]) & (b["c"] < H); z = (lab.lowest(b["l"], back) <= L - beyond * x["A"]) & (b["c"] > L)
    return orders(b, np.where(first_of(a), -1., np.where(first_of(z), 1., 0.)), hold, **o)


def back_inside(b, beyond, hold=144, stop=.75, looks=None, until=1430):
    """Idea 5 as orders placed in advance: once price is `beyond` normal days or more outside yesterday's range, a stop order waits at the broken low (buy) or high (sell)
    for the rest of the trading day. looks = minutes at which somebody looks at the chart: the order is placed at the first look at which price still is that far
    outside; without looks it is placed one candle after the far point. One trade at a time, the first signal of a day and side only."""
    x = base(b); m = b["minute"]; r = []; n = len(m); eod = x["last"][x["k"]]
    for d, px, far in ((1, x["pl"], (x["pl"] - (b["l"] if looks is None else b["c"])) / x["A"]), (-1, x["ph"], ((b["h"] if looks is None else b["c"]) - x["ph"]) / x["A"])):
        s = np.flatnonzero((far >= beyond) & x["live"] & ((b["c"] < px) if d == 1 else (b["c"] > px)) & (np.isin(m, np.array(looks) - 5) if looks is not None else True)); s = s[np.unique(x["k"][s], return_index=True)[1]]; i = s + 2 - (looks is not None)
        q = i < np.minimum(eod[s], n - 2); s, i = s[q], i[q]; last = eod[s] - (1435 - until) // 5; j = np.array([next((v for v in range(a, z + 1) if (b["h"][v] >= p if d == 1 else b["l"][v] <= p)), -1) for a, z, p in zip(i, last, px[s])], int).reshape(-1)
        q = j >= 0; s, j = s[q], j[q]; r.append(pd.DataFrame(dict(i=j, last=j, dir=d, kind=1, px=px[s], sl=px[s] - d * stop * x["A"][s], out=np.minimum(j + hold, x["end"][j]), trend=x["trend"][s], s=s)))
    e = pd.concat(r).sort_values("i"); e = e[e.out > e.i]; return e[_free(e.i.to_numpy(), e.out.to_numpy())].reset_index(drop=True)


def turn(b, depth, back=1., hold=144, **o):
    """Failed break measured from yesterday's close: today's low was `depth` normal days or more below it, and now the first close that has taken back the share
    `back` of that fall: buy. The mirror image for highs."""
    x = base(b); up, dn = _day_max(b["h"], x["start"]), -_day_max(-b["l"], x["start"]); a = ((up - x["pc"]) >= depth * x["A"]) & (b["c"] <= up - back * (up - x["pc"])); z = ((x["pc"] - dn) >= depth * x["A"]) & (b["c"] >= dn + back * (x["pc"] - dn))
    return orders(b, np.where(first_of(a), -1., np.where(first_of(z), 1., 0.)), hold, **o)


def asia(b, lo=60, hi=600):
    """High and low of the Asian hours, known from minute `hi` on."""
    x = base(b); q = (b["minute"] >= lo) & (b["minute"] < hi); m = len(x["first"]); H = np.full(m, -np.inf); L = np.full(m, np.inf); np.maximum.at(H, x["k"][q], b["h"][q]); np.minimum.at(L, x["k"][q], b["l"][q]); H[~np.isfinite(H)] = np.nan; L[~np.isfinite(L)] = np.nan
    return H[x["k"]], L[x["k"]]


def failed_asia(b, beyond, hold, until=1080, **o):
    x = base(b); H, L = asia(b); q = (b["minute"] >= 600) & (b["minute"] < until); up, dn = _day_max(np.where(q, b["h"], -np.inf), x["start"]), -_day_max(np.where(q, -b["l"], -np.inf), x["start"])
    a = q & (up >= H + beyond * x["A"]) & (b["c"] < H); z = q & (dn <= L - beyond * x["A"]) & (b["c"] > L); return orders(b, np.where(first_of(a), -1., np.where(first_of(z), 1., 0.)), hold, **o)


def quiet(b, k, hold, n=36, lo=90, hi=540, **o): x = base(b); return orders(b, against((b["c"] - lab.sma(b["c"], n)) / x["A"], k) * ((b["minute"] >= lo) & (b["minute"] < hi)), hold, **o)


def gap(b, k, hold, at=None, **o):
    """Monday against Friday's close: at the first candle, or at the candle that closes at minute `at` if price is still away."""
    x = base(b); s = np.r_[False, np.diff((b["day"] + 3) // 7) > 0] if at is None else (b["dow"] == 0) & (b["minute"] == at - 5); return orders(b, against((b["c"] - x["pc"]) / x["A"], k) * s, hold, **o)


def spike(b, k, hold, at=930, wide=15, **o):
    x = base(b); at = PIT[b["sym"]] if at == "pit" else at; m = wide // 5; z = (b["c"] - lab.shift(b["o"], m - 1)) / x["A"]; return orders(b, against(z, k) * (b["minute"] == at + wide - 5), hold, **o)


def pair(b, n, k, hold, part="discovery", **o):
    """Trade this market back towards its partner after it ran ahead of it over n candles, both measured in their own normal day's ranges."""
    x, m = base(b), M.load(MATE[b["sym"]], b["tf"], part); y = base(m); j = np.searchsorted(m["t"], b["t"]); j = np.minimum(j, len(m["t"]) - 1); same = m["t"][j] == b["t"]
    f = lambda q, a: (q["c"] - lab.shift(q["c"], n)) / a["A"]; z = f(b, x) - np.where(same & y["live"][j], f(m, y)[j], np.nan); return orders(b, against(z, k), hold, **o).assign(pair=1)


def session(b, k, hold, frm, at, **o):
    """The move from the open of minute `frm` to the close of minute `at` - 5 (frm above `at`: from the day before), faded."""
    x = base(b); key = b["day"] * 1440 + b["minute"]; w = np.flatnonzero(b["minute"] == at - 5); want = (b["day"][w] - (frm >= at)) * 1440 + frm; j = np.searchsorted(key, want); ok = (j < len(key)) & (key[np.minimum(j, len(key) - 1)] - want < 60)
    z = np.zeros(len(key)); z[w[ok]] = (b["c"][w[ok]] - b["o"][j[ok]]) / x["A"][w[ok]]; return orders(b, against(np.nan_to_num(z), k), hold, **o)


def report(b, k, hold, wide=15, **o):                                      # Wednesday 10:30 New York, oil only
    x = base(b); z = (b["c"] - lab.shift(b["o"], wide // 5 - 1)) / x["A"]; return orders(b, against(z, k) * ((b["minute"] == 1050 + wide - 5) & (b["dow"] == 2)), hold, **o)


@nb.njit(cache=True)
def _touch(h, l, A, B, D, PX, by):
    r = np.full(len(A), -1)
    for k in range(len(A)):
        for j in range(A[k], B[k] + 1):
            if (l[j] <= PX[k] * (1 - by)) if D[k] == 1 else (h[j] >= PX[k] * (1 + by)): r[k] = j; break
    return r


def resting(b, away, at=330, until=1230, ref="price", stop=.5, target=.5, end=1430, by=.0002, side=0):
    """Two limit orders placed at minute `at`: buy `away` normal day's ranges below, sell the same above (below what: price now, yesterday's close, or yesterday's low and
    high). The first fill cancels the other. Filled only if price goes 0.02% through the order: the fill candle is looked up here and handed over as the only
    candle in which the order works. Orders end at minute `until`, trades at minute `end`."""
    x = base(b); w = np.flatnonzero((b["minute"] == at) & np.isfinite(x["A"])); w = w[w > 0]; A, now = x["A"][w], b["c"][w - 1]; lo, hi = {"price": (now, now), "close": (x["pc"][w], x["pc"][w]), "range": (x["pl"][w], x["ph"][w])}[ref]
    key = b["day"] * 1440 + b["minute"]; f = lambda m: np.searchsorted(key, b["day"][w] * 1440 + m); last, out = f(until) - 1, np.minimum(f(end), len(key) - 1); r = []
    for d, px in ((1, lo - away * A), (-1, hi + away * A)):
        if side and d != side: continue
        ok = (now - px) * d > 0; j = _touch(b["h"], b["l"], w, last, np.full(len(w), d), px, by); r.append(pd.DataFrame(dict(day=b["day"][w], i=j, last=j, dir=d, kind=2, px=px, sl=px - d * stop * A, tp=px + d * target * A, out=out, trend=x["trend"][w], s=w - 1))[ok & (j >= 0) & (out > j)])
    return pd.concat(r).sort_values(["i", "dir"]).drop_duplicates("day").sort_values("i").reset_index(drop=True)


FINALISTS = {}                                                             # nothing reached the marks


# ------------------------------------------------------------------------------------------------ the looks
COUNT, WEEKS = [0], []


@lru_cache(None)
def changes(part="discovery"):
    """The oil candles go over to the next contract month without adjustment: jumps that nobody could earn or fade. Returns their times, for jumps of 0.3% or more
    against the other oil that are still there later.
    US oil: from the last price of the day before to the first live candle after the closed hour, from the 15th to the 24th, still there after three hours.
    Brent: from one candle to the next between minutes 1280 and 1315, from the 8th to the 17th or from the 24th on, still there during the hour after."""
    w, z = M.load("WTIUSD", "5m", part), M.load("BCOUSD", "5m", part); at = lambda q, t: np.log(q["c"][np.searchsorted(q["t"], t, side="right") - 1]) * 100
    live = np.flatnonzero(w["h"] > w["l"]); d = w["day"][live]; o = live[w["minute"][live] >= 60]; o = o[np.unique(w["day"][o], return_index=True)[1]]; k = np.searchsorted(d, w["day"][o]); o, k = o[k > 0], k[k > 0]
    t0, t1 = w["t"][live[k - 1]], w["t"][o]; now = at(w, t1) - at(w, t0); stays = at(w, t1 + 10_800_000) - at(w, t0) - at(z, t1 + 10_800_000) + at(z, t0); dom = pd.to_datetime(t1, unit="ms").day.to_numpy()
    us = t1[(np.abs(now) >= .3) & (np.abs(stays) >= .3) & (now * stays > 0) & (dom >= 15) & (dom <= 24) & (t0 >= z["t"][0])]
    t = np.intersect1d(w["t"], z["t"]); a, b = at(w, t), at(z, t); L = pd.Series(a - b); stays = L[::-1].rolling(12).median()[::-1].to_numpy() - L.rolling(12).median().shift(1).to_numpy()
    v, ra, rb = (np.r_[0., np.diff(np.asarray(x))] for x in (L, a, b)); dom = pd.to_datetime(t, unit="ms").day.to_numpy(); m = (t % M.DAY) // 60_000
    return dict(WTIUSD=us, BCOUSD=t[(np.abs(v) >= .3) & (np.abs(stays) >= .3) & (v * stays > 0) & (np.abs(rb) > 2 * np.abs(ra)) & (m >= 1280) & (m <= 1315) & (((dom >= 8) & (dom <= 17)) | (dom >= 24))])


def clean(t, back=3, part="discovery"):
    """Leaves out oil trades with a contract change (for pairs: of either oil) between `back` days before the entry and three hours after the exit."""
    keep = np.ones(len(t), bool)
    for s in ("WTIUSD", "BCOUSD"):
        q = np.flatnonzero(t.sym == s); r = np.sort(np.concatenate(list(changes(part).values()))) if "pair" in t else changes(part)[s]; a = t.t.to_numpy()[q]
        keep[q] = np.searchsorted(r, a - back * M.DAY) == np.searchsorted(r, a + (t.exit_i - t.fill_i).to_numpy()[q] * 300_000 + 10_800_000)
    return t[keep]


def by_week(t): w, k = np.unique(t.t.to_numpy() // lab.WEEK, return_inverse=True); return w, np.bincount(k, t.net), np.bincount(k).astype(float)


def t_of(t):
    if len(t) < 5: return "too few"
    _, S, N = by_week(t); m = S.sum() / N.sum(); return f"n {len(t)} {m:+.3f} R t {m / (np.sqrt(((S - m * N) ** 2).sum()) / N.sum() * np.sqrt(len(S) / max(len(S) - 1, 1))):+.1f}"


def show(name, t, log=True):
    """One line of the bench. Below it: metals and oils apart, what is there before costs in % of the price per market (x = times the cost), and before costs in R for both halves."""
    COUNT[0] += log; r = M.summary("reversion " + name, t, log=log); WEEKS.append((name, r["t"], t)); y = pd.to_datetime(t.t, unit="ms").dt.year; g = t.gross * t.risk; metal = t.sym.isin(M.MARKETS[:2])
    print(f"      metals {t_of(t[metal])} | oils {t_of(t[~metal])} | before costs: " + "  ".join(f"{s[:3]} {v.mean():+.3f}% ({v.mean() / M.COST[s]:+.1f}x)" for s, v in g.groupby(t.sym)) + f" | 2009-13 {t.gross[y < 2014].mean():+.3f} R, 2014-18 {t.gross[y >= 2014].mean():+.3f} R | long {t.gross[t.dir == 1].mean():+.3f}, short {t.gross[t.dir == -1].mean():+.3f}", flush=True); return t


def look(fn, name=None, markets=M.MARKETS, **kw):
    t = clean(pd.concat([M.simulate(b, ev) for s in markets for b in [M.load(s)] for ev in [fn(b, **kw)] if len(ev)], ignore_index=True), 8 if kw.get("n", 0) >= 576 or kw.get("days", 1) in (2, 5) else 3); return show(name or fn.__name__ + " " + " ".join(f"{a}={v}" for a, v in kw.items()), t)


def coarse():
    H = (12, 48, 144)
    for k in (.5, .8): [look(average, k=k, hold=h) for h in H]
    for k in (.4, .7): [look(day_mean, k=k, hold=h) for h in H]
    for k in (.75, 1.25): [look(close, k=k, hold=h) for h in H]
    for n, k in ((12, .4), (12, .7), (48, .7), (48, 1.1)): [look(fast, n=n, k=k, hold=h) for h in H]
    for k in (.05, .15): [look(failed_day, beyond=k, hold=h) for h in H]
    for k in (.05, .15): [look(failed_asia, beyond=k, hold=h) for h in H]
    for k in (.08, .15): [look(quiet, k=k, hold=h) for h in (12, 36)]
    for k in (.08, .2): [look(gap, k=k, hold=h) for h in H]
    for k in (.08, .2): [look(gap, k=k, hold=h, at=330) for h in H[1:]]
    for k in (.15, .3): [look(spike, k=k, hold=h) for h in H]
    for k in (.15, .3): [look(spike, k=k, hold=h, at="pit") for h in H]
    for n, k in ((12, .25), (48, .4), (288, .6)): [look(pair, n=n, k=k, hold=h) for h in H]


def second():
    METALS, OILS = M.MARKETS[:2], M.MARKETS[2:]
    for n, k in ((12, .4), (12, .7), (48, .7), (48, 1.1), (288, 1.2), (576, 1.8)): [look(fast, n=n, k=k, hold=h, trend=1) for h in (48, 144)]
    for frm, at, holds in ((330, 330, (54, 120)), (60, 600, (66, 126)), (600, 930, (24, 60)), (930, 1230, (24, 108))): [look(session, k=k, frm=frm, at=at, hold=h) for k in (.4, .7) for h in holds]
    for n, k in ((1, .2), (1, .35), (3, .3), (3, .5)): [look(fast, n=n, k=k, hold=h) for h in (12, 48)]
    for k in (.15, .3): [look(report, k=k, hold=h, markets=OILS) for h in (12, 48)]
    for at, mk in ((990, METALS), (1200, METALS), (1260, OILS)): [look(spike, k=k, at=at, wide=30, hold=h, markets=mk) for k in (.15, .25) for h in (12, 48)]
    for k in (.3, .5): [look(failed_day, beyond=k, hold=h) for h in (48, 144)]
    for k in (.14, .3): look(gap, k=k, hold=48)
    look(average, n=1440, k=1.5, hold=144); look(average, n=1440, k=2.5, hold=144)
    for at in (330, 600): [look(resting, away=k, at=at) for k in (.5, .75, 1.)]
    for k in (0., .25, .5): look(resting, away=k, ref="range")


def follow():
    OILS = M.MARKETS[2:]
    print("-- A: pullback in the daily trend. First without the pullback, without the trend, against the trend"); look(only_trend); look(fast, n=288, k=1.2, hold=144); look(fast, n=288, k=1.2, hold=144, trend=-1)
    for n in (144, 288, 432, 576): [look(pullback, n=n, k=k) for k in (.8, 1., 1.2, 1.5, 1.8)]
    for d in (20, 100, 200): look(pullback, k=1.2, days=d)
    for h in (48, 96): look(pullback, k=1.2, hold=h)
    for x in (.35, .5, .75, 1.5): look(pullback, k=1.2, stop=x)
    for l in (0, 2, 3, 6): look(pullback, k=1.2, late=l)
    print("-- B: the Asian move in oil, faded at the London open")
    for k in (.2, .3, .4, .5): [look(session, k=k, frm=60, at=600, hold=h, markets=OILS) for h in (66, 126)]
    print("-- C: deep failed breaks of yesterday's range")
    for k in (.4, .5, .6, .8): [look(failed_day, beyond=k, hold=144, trend=t) for t in (0, 1)]
    for k in (2., 2.25, 3.): look(average, n=1440, k=k, hold=144)


def near():
    OILS = M.MARKETS[2:]
    print("-- C: neighbours of the deep failed break")
    for k in (.65, .7, .75, .9, 1., 1.2): look(failed_day, beyond=k, hold=144)
    for h in (24, 48, 96): look(failed_day, beyond=.8, hold=h)
    for x in (.5, .75): look(failed_day, beyond=.8, hold=144, stop=x)
    for l in (0, 2, 3, 6): look(failed_day, beyond=.8, hold=144, late=l)
    print("-- C again, measured from yesterday's close: more trades")
    for d in (.5, .75, 1., 1.25): look(turn, depth=d)
    for d in (1., 1.5): look(turn, depth=d, back=.5)
    print("-- B: neighbours of the Asian move in oil")
    for k in (.25, .35): look(session, k=k, frm=60, at=600, hold=126, markets=OILS)
    for a in (480, 540, 630, 660): look(session, k=.3, frm=60, at=a, hold=126, markets=OILS)
    for x in (.5, .75): look(session, k=.3, frm=60, at=600, hold=126, stop=x, markets=OILS)
    for h in (96, 144): look(session, k=.3, frm=60, at=600, hold=h, markets=OILS)


def other_ranges():
    print("-- C with ranges it was not found on: if it is real, it shows there too")
    for d in (2, 5): [look(failed_day, beyond=k, hold=144, days=d) for k in (.5, .8)]
    for k in (.5, .8): look(failed_asia, beyond=k, hold=144, until=1380)
    for k in (.5, .8): look(failed_roll, beyond=k, hold=144)
    for k in (.65, .8): look(failed_day, beyond=k, hold=144, seen="close")
    print("-- C: the settings with 300 trades or nearly, tighter stop")
    for k in (.65, .7): [look(failed_day, beyond=k, hold=h, stop=x) for h, x in ((144, .75), (96, .75), (144, .5))]


def last_checks():
    print("-- C without calendar days, other lengths")
    for k, m in ((.65, 144), (.8, 72), (.8, 96), (.8, 216), (.8, 288)): look(failed_roll, beyond=k, hold=144, back=m)
    print("-- C as stop orders placed in advance: watched all day, then with six looks a day (08:00, 12:30, 15:30, 18:00, 20:30, 23:00 in India, summer)")
    for k in (.65, .8): [look(back_inside, beyond=k, stop=x) for x in (.75, 1.)]
    for k in (.5, .65, .8): look(back_inside, beyond=k, looks=(330, 600, 780, 930, 1080, 1230))
    print("-- 11 again: larger distances between the partners")
    for n, k in ((12, .5), (48, .7), (288, 1.), (864, 1.5)): [look(pair, n=n, k=k, hold=h) for h in (48, 144)]


def rest():
    print("-- left over: the first half hour of London, and a wider distance in the quiet hours")
    for k in (.1, .2): [look(spike, k=k, at=600, wide=30, hold=h) for h in (12, 48)]
    for h in (12, 36): look(quiet, k=.25, hold=h)


def chance(markets=M.MARKETS, least=300, draws=4000):
    """How good would the best of all variants of this run look if none of them earned anything? The same resampled weeks for all of them, so that variants
    which share trades count as what they are. t is worked out anew in every draw."""
    v = [(a, *by_week(x)) for a, _, t in WEEKS for x in [t[t.sym.isin(markets)]] if len(x) >= least]; u = np.unique(np.concatenate([x[1] for x in v])); S, N = np.zeros((2, len(v), len(u)))
    for a, x in enumerate(v): j = np.searchsorted(u, x[1]); S[a, j], N[a, j] = x[2], x[3]
    f = lambda W, m0: (lambda n, q: (q - m0) / (np.sqrt(np.maximum(W @ (S ** 2).T - 2 * q * (W @ (S * N).T) + q ** 2 * (W @ (N ** 2).T), 1e-12)) / n))(np.maximum(W @ N.T, 1), (W @ S.T) / np.maximum(W @ N.T, 1)); own = f(np.ones((1, len(u))), 0)[0]; m = S.sum(1) / N.sum(1)
    best = f(np.random.default_rng(1).multinomial(len(u), np.full(len(u), 1 / len(u)), draws).astype(float), m).max(1); top = np.argsort(-own)[:3]
    print(f"\n{' '.join(x[:3] for x in markets)}: {len(v)} variants with {least} trades or more. Best three: " + "; ".join(f"{v[k][0]} ({m[k]:+.3f} R, t {own[k]:+.1f})" for k in top) + f". If none earned anything, the best would show t {np.median(best):.1f} in half of all cases and {np.percentile(best, 95):.1f} or more in one of twenty; {own[top[0]]:.1f} or more happens in {100 * (best >= own[top[0]]).mean():.0f}% of cases")


def everything():
    for f in (coarse, second, follow, near, other_ranges, last_checks, rest): print(f"\n== {f.__name__}"); f()
    for least in (300, 100): chance(least=least); chance(M.MARKETS[:2], least); chance(M.MARKETS[2:], least)


if __name__ == "__main__":
    M.load = lru_cache(None)(M.load)                                       # read every file once
    for step in sys.argv[1:] or ["everything"]: print(f"\n== {step}"); globals()[step]()
    print(f"\n{COUNT[0]} variants in this run")
