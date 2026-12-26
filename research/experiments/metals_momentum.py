"""Round 4, trades that follow a move on gold, silver, US oil and Brent (5m and 15m candles, half an hour to two days). Discovery part only.

Ideas, written down before the first run
 1 go on      a move of half a normal day or more within 1, 4 or 24 hours goes on for the next hours (late buyers, stops, slow news)
 2 half hours the move of the day so far predicts the last half hour before the settlement or the close of US stocks (hedgers and funds must trade then)
 3 breakouts  stop orders at the high and low of the last 4 to 72 hours, stop and trailing stop in parts of a normal day
 4 pullbacks  inside a 4-hour or daily trend, buy orders waiting at an average of the 15m or 1h chart
 5 quiet      a narrow range (last hours, or the narrowest day of seven) is followed by a real move, so breakouts from it should be better than others
 6 partner    gold moves first and silver follows, US oil first and Brent follows (both directions tested)
What speaks against them: the same ideas failed on coins, and the costs are 3 to 5% of a normal day, so half an hour or an hour is hardly long enough.

Unit: a normal day = average high-low range of the last 20 finished days, known at the start of the day. Hours are trading hours (closed hours are not in the data).
One trade at a time per market. A trailing stop is judged at the close of a candle and leaves at the next open, so that the plain test bench can repeat it.
    python metals_momentum.py coarse | ..."""
import functools, os, sys
import numba as nb, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, metals_lab as M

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


@nb.njit(cache=True)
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


@nb.njit(cache=True)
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


def market(b, k, d, u, hold, stop, trail=None, delay=0, tp=None):
    """Market orders at the open after candle k (or `delay` candles later), stop and target in normal days, out after `hold` hours."""
    ok = (k + 1 + delay < len(b["c"])) & np.isfinite(u[np.minimum(k, len(u) - 1)]) & (d != 0); k, d = k[ok], d[ok].astype(int); i = k + 1 + delay; ref, w = b["c"][i - 1], u[k]
    ev = pd.DataFrame(dict(i=i, dir=d, sl=ref - d * stop * w, out=i + cn(b, hold), u=w))
    if tp: ev["tp"] = ref + d * tp * w
    return finish(b, ev, trail)


# ------------------------------------------------------------------------------------------------ the ideas
def follow(b, look=4, x=.5, hold=24, stop=1., trail=None, lo=0, hi=1440, delay=0, side=0):
    """1: the price moved x normal days or more within `look` hours (first candle that says so): go with it."""
    u, n, c = unit(b), cn(b, look), b["c"]; m = np.full(len(c), np.nan); m[n:] = (c[n:] - c[:-n]) / u[n:]
    s = np.where(m >= x, 1, np.where(m <= -x, -1, 0)); k = np.flatnonzero((s != 0) & (s != np.concatenate([[0], s[:-1]]))); k = k[k + 1 < len(c)]
    k = k[(b["minute"][k + 1] >= lo) & (b["minute"][k + 1] < hi) & ((side == 0) | (s[k] == side))]
    return market(b, k, s[k], u, hold, stop, trail, delay)


def every(b, look=24, hold=24, stop=1., x=0.):
    """1, without a trigger: every `hold` hours in the direction of the last `look` hours."""
    u, n, c = unit(b), cn(b, look), b["c"]; k = np.arange(n, len(c) - 1, cn(b, hold)); m = (c[k] - c[k - n]) / u[k]
    return market(b, k, np.where(np.abs(m) >= x, np.sign(m), 0), u, hold, stop)


def at(b, minute):
    """For every trading day the candle that opens at this minute, -1 if there is none."""
    _, _, f, k = days(b); out = np.full(len(f), -1); j = np.flatnonzero(b["minute"] == minute); out[k[j]] = j; return out


def clock(b, ref=1380, sig=1020, go=1350, end=1380, x=0., stop=.25, back=1, settle=False, flip=1, normal=20, most=1e9):
    """2: sign of the move from minute `ref` of the day before (back=1) to minute `sig`; in at `go`, out at `end`."""
    if settle: s = SETTLE[b["sym"]]; ref, sig, go, end = s, s + sig, s + go, s + end
    u = unit(b, normal); r, s, g, e = (at(b, m) for m in (ref, sig, go, end)); r = np.concatenate([np.full(back, -1), r[:-back]]) if back else r
    ok = (r > 0) & (s > 0) & (g > 0) & (e > 0); r, s, g, e = r[ok], s[ok], g[ok], e[ok]; m = (b["o"][s] - b["o"][r]) / u[g]; ok = (np.abs(m) >= max(x, 1e-9)) & (np.abs(m) < most); m, g, e = m[ok], g[ok], e[ok]; d = np.sign(m).astype(int) * flip
    # the price at minute `sig` is the close of the candle before it
    return finish(b, pd.DataFrame(dict(i=g, dir=d, sl=b["c"][g - 1] - d * stop * u[g], out=e, u=u[g])))


def breakout(b, look=24, hold=48, stop=.5, trail=None, tight=None, trend=None, lo=0, hi=1440, tp=None, late=0):
    """3 and 5: stop orders at the high and the low of the last `look` hours, renewed every candle. tight: only if that range is at most so many normal days.
    late: no order waits; a market order follows so many candles after the break, with the same distance to the stop."""
    n, u = cn(b, look), unit(b); up, dn = lab.shift(lab.highest(b["h"], n), 1), lab.shift(lab.lowest(b["l"], n), 1); ok = (b["minute"] >= lo) & (b["minute"] < hi)
    if tight: ok &= (up - dn) <= tight * u
    q = [pd.DataFrame(dict(i=k, dir=d, kind=1, px=p[k], sl=p[k] - d * stop * u[k], last=k, out=k + cn(b, hold), u=u[k])) for d, p, k in ((1, up, np.flatnonzero(ok & (b["h"] >= up))), (-1, dn, np.flatnonzero(ok & (b["l"] <= dn))))]
    ev = pd.concat(q)
    if trend is not None: w = lab.shift(trending(b, trend).astype(float), 1); ev = ev[w[ev.i.to_numpy()] == ev.dir]
    if tp: ev["tp"] = ev.px + ev.dir * tp * ev.u
    if late: ev["i"] += late; ev = ev[ev.i < len(b["c"])]; ev["kind"], ev["sl"], ev["out"] = 0, b["c"][ev.i.to_numpy() - 1] - ev.dir * stop * ev.u, ev.out + late
    return finish(b, ev, trail)


LOOKS = (330, 600, 870, 1020, 1200)                                                             # 22:30, 03:00, 07:30, 10:00, 13:00 New York = about 08:30, 13:00, 17:30, 20:00, 23:00 in India


def by_hand(b, look=240, stop=.5, days_=2, tight=None, looks=LOOKS, tp=None, late=0, normal=20, side=0, trend=None):
    """3 and 5 for a person: at each look both stop orders are placed at the high and low of the last `look` hours, with the stop loss attached, and stay until the next look.
    Whatever is still open at the same look `days_` trading days later is closed by hand. late: a market order follows so many candles after the break instead."""
    n, u = cn(b, look), unit(b, normal); up, dn = lab.shift(lab.highest(b["h"], n), 1), lab.shift(lab.lowest(b["l"], n), 1)
    q = np.column_stack([at(b, m) for m in looks]).ravel(); w = q[q >= 0]; end = np.concatenate([w[1:], [len(b["c"])]]) - 1; z = np.minimum(np.arange(len(w)) + days_ * len(looks), len(w) - 1); out = w[z]
    ok = np.isfinite(up[w]) & np.isfinite(u[w]) & (out > w)
    if tight: ok &= (up[w] - dn[w]) <= tight * u[w]
    w, end, out = w[ok], end[ok], out[ok]
    ev = pd.concat([pd.DataFrame(dict(i=w, dir=d, kind=1, px=p[w], sl=p[w] - d * stop * u[w], last=end, out=out, u=u[w])) for d, p in ((1, up), (-1, dn)) if side in (0, d)])
    if trend: a = trending(b, trend); ev = ev[a[ev.i.to_numpy() - 1] == ev.dir]
    if tp: ev["tp"] = ev.px + ev.dir * tp * ev.u
    ev = finish(b, ev)
    if late: t = M.simulate(b, ev); i = t.fill_i.to_numpy(np.int64) + late; k = i < len(b["c"]); ev = pd.DataFrame(dict(i=i[k], dir=t.dir[k], sl=b["c"][i[k] - 1] - t.dir[k] * stop * t.u[k], out=t.out[k], u=t.u[k])); ev = finish(b, ev[ev.out > ev.i])
    return ev


def trending(b, tf="4h", fast=20, slow=50):
    """1 / -1 / 0 for every candle: the faster average above / below the slower one and the price on the same side, from closed candles of the higher chart."""
    a = lab.htf(b, tf); f, s = lab.ema(a["c"], fast), lab.ema(a["c"], slow); w = np.where((f > s) & (a["c"] > s), 1, np.where((f < s) & (a["c"] < s), -1, 0)).astype(float); w[:slow] = 0
    return np.nan_to_num(lab.up(w, a["map"])).astype(int)


def pullback(b, chart="1h", n=20, trend="4h", rest=6, hold=24, stop=.5, tp=None, trail=None):
    """4: in a trend of the higher chart, a limit order waits at the average of the last n candles of `chart`; the price must have stayed clear of it for `rest` hours."""
    a, u = lab.htf(b, chart), unit(b); e = lab.up(lab.ema(a["c"], n), a["map"]); w = trending(b, trend); q = []
    for d in (1, -1):
        gap = (b["l"] - e) if d == 1 else (e - b["h"]); clear = lab.lowest(gap, cn(b, rest)) > 0; k = np.flatnonzero(clear & (w == d)) + 1; k = k[k < len(e)]
        k = k[(b["l"][k] <= e[k - 1]) if d == 1 else (b["h"][k] >= e[k - 1])]; p = e[k - 1]                      # only orders that are reached matter
        q.append(pd.DataFrame(dict(i=k, dir=d, kind=2, px=p, sl=p - d * stop * u[k], last=k, out=k + cn(b, hold), u=u[k])))
    ev = pd.concat(q)
    if tp: ev["tp"] = ev.px + ev.dir * tp * ev.u
    return finish(b, ev, trail)


def narrow_day(b, n=7, hold=24, stop=.5, trail=None, inside=False):
    """5: yesterday's range was the smallest of n days: stop orders at its high and low, valid all day."""
    hi, lo, f, _ = days(b); r, u = hi - lo, unit(b); y = np.arange(n, len(f) - 1); ok = r[y] <= pd.Series(r).rolling(n).min().to_numpy()[y]
    if inside: ok &= (hi[y] <= hi[y - 1]) & (lo[y] >= lo[y - 1])
    y = y[ok]; i, last = f[y + 1], np.concatenate([f[1:], [len(b["c"])]])[y + 1] - 1
    return finish(b, pd.concat([pd.DataFrame(dict(i=i, dir=d, kind=1, px=p[y], sl=p[y] - d * stop * u[i], last=last, out=last + 1 if hold is None else last + cn(b, hold), u=u[i])) for d, p in ((1, hi), (-1, lo))]), trail)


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
    t = M.run(fn, markets=markets, name=f"momentum {tf} {name}", tf=tf, **kw)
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
        for q in (1, 3, 4): look(f"by hand box 2.5, {q} days", by_hand, days_=q, **z)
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


FINALISTS = {}

if __name__ == "__main__":
    M.load = functools.lru_cache(None)(M.load)
    for p in sys.argv[1:]: coarse(p); follow_up(p)
