"""Shared parts of the session and day-structure tests (5m and 15m charts).

Units, all known before the current UTC day or hour began (lab.htf_pine timing)
  U  = ATR(14) of the last closed 1-hour candle      D  = ATR(14) of the last closed daily candle (about 5.6 U)
  T1 = daily trend (candidates.daily_up)             T4 = 4-hour trend (candidates.tr4), both +1 / 0 / -1
Signals are read at the close of candle i and filled at the next open. Session ends are exits at the open of the first
candle after the session. The yardstick enters the same coin on OTHER days within 90 days, at the same time of the session,
weekday for weekday and weekend for weekend, in the same direction and the same daily and 4-hour trend state, with the same
stop and exits.
"""
import os, sys, gc
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import pandas as pd
import lab, candidates as C

MIN, HOUR, DAY = 60_000, 3_600_000, 86_400_000
KEEP = ["sym", "tf", "i", "t", "dir", "gross", "net", "filled", "why", "fill_i", "exit_i", "hold_h", "riskpct", "T1", "T4"]
# name: (time zone, open in minutes after local midnight, length in minutes or None = until 00:00 UTC)
SESSIONS = {"day": ("UTC", 0, 1440), "asia": ("UTC", 0, 480), "london": ("Europe/London", 480, 510), "london>day": ("Europe/London", 480, None),
            "ny": ("America/New_York", 570, 390), "ny>day": ("America/New_York", 570, None)}


def load(sym, tf):
    """Candles plus the readings every idea needs."""
    b = lab.bars(sym, tf)
    t, o, h, l, c, v = (b[k] for k in "tohlcv")
    b["U"], b["D"] = C.atr1h(b), C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"]))
    b["T1"], b["T4"] = C.ind(b, "1d", C.daily_up), C.ind(b, "4h", C.tr4)
    b["day"] = t // DAY
    first = np.flatnonzero(np.concatenate([[True], b["day"][1:] != b["day"][:-1]]))
    b["d0"] = np.repeat(first, np.diff(np.append(first, len(t))))             # index of the first candle of the UTC day
    b["open_d"] = o[b["d0"]]
    p = (h + l + c) / 3
    pv, vv = np.cumsum(p * v), np.cumsum(v)
    pv0, vv0 = (pv - p * v)[b["d0"]], (vv - v)[b["d0"]]
    with np.errstate(all="ignore"):
        b["vwap"] = np.where(vv - vv0 > 0, (pv - pv0) / (vv - vv0), p)        # average price since 00:00 UTC, this candle included
    b["ok"] = (t >= lab.START) & (np.arange(len(t)) >= lab.WARMUP[tf]) & np.isfinite(b["T1"]) & np.isfinite(b["T4"]) & np.isfinite(b["U"]) & np.isfinite(b["D"])
    b["weekend"] = (b["day"] + 3) % 7 >= 5                                     # Saturday and Sunday, UTC (day 0 was a Thursday)
    b["_s"] = {}
    return b


def session(b, name):
    """sid (one number per session), mins since its open, inside, last (its final candle)."""
    if name not in b["_s"]:
        tz, start, length = SESSIONS[name]
        loc = pd.DatetimeIndex(pd.to_datetime(b["t"], unit="ms", utc=True)).tz_convert(tz).tz_localize(None).values.astype("datetime64[ms]").astype(np.int64)
        x = loc - start * MIN
        sid, mins = x // DAY, (x % DAY) // MIN
        inside = mins < length if length else (b["t"] - mins * MIN) // DAY == b["day"]
        nxt = np.append(sid[1:] == sid[:-1], False) & np.append(inside[1:], False)
        left = (length - mins) if length else 1440 - (b["t"] % DAY) // MIN     # minutes from this candle's open to the session end
        b["_s"][name] = dict(sid=sid, mins=mins, inside=inside, last=inside & ~nxt, left=left)
    return b["_s"][name]


def by(key, x, how): return pd.Series(x).groupby(key).transform(how).to_numpy()


def firsts(sid, m):
    """Only the first True of each session."""
    i = np.flatnonzero(m); keep = np.concatenate([[True], sid[i][1:] != sid[i][:-1]]) if len(i) else np.zeros(0, bool)
    out = np.zeros(len(m), bool); out[i[keep]] = True
    return out


def noise(b, days=14):
    """Average absolute distance from the day's open (fraction of price) at this time of day over the last `days` days."""
    if ("noise", days) not in b["_s"]:
        s = (b["t"] % DAY) // b["step"]; d = b["day"] - b["day"][0]
        g = np.full((d[-1] + 1, DAY // b["step"]), np.nan); g[d, s] = np.abs(b["c"] / b["open_d"] - 1)
        g = pd.DataFrame(g).rolling(days, min_periods=days - 2).mean().shift(1).to_numpy()
        b["_s"][("noise", days)] = g[d, s]
    return b["_s"][("noise", days)]


# ---------------------------------------------------------------------------------------------- one trade set and its yardstick
def table(b, i, d, stop, unit):
    dist = stop * b[unit][i]
    return pd.DataFrame(dict(i=i, dir=d, sl=b["c"][i] - d * dist, T1=b["T1"][i], T4=b["T4"][i]))


def trade(b, up, dn, stop=0.5, unit="D", leave=None, hold=0.0, clock=None, pool=None, yard=4, seed=11, trailU=None, tp=0.0, end_gap=60, session_name="day", delay=0):
    """up / dn: signal masks. leave: exit array. hold: time stop in hours. pool: (long mask, short mask) of candles the yardstick
    may use. delay: enter that many minutes late. Returns (trades one at a time, yardstick trades)."""
    if delay:
        q = int(delay * MIN // b["step"]); late = lambda x: np.concatenate([np.zeros(q, bool), x[:-q]]); up, dn = late(up), late(dn)
    S = session(b, session_name)
    can = b["ok"] & S["inside"] & (S["left"] >= end_gap + b["step"] // MIN)
    up, dn = up & can & ~dn, dn & can & ~up
    x = lab.Exits(tp1R=0, f1=0, tp2R=tp, max_bars=int(hold * HOUR / b["step"]), trailR=-1 if trailU is None else 0, trail_atr=trailU or 0)
    i = np.flatnonzero(up | dn); d = np.where(up[i], 1, -1)
    if not len(i):
        return pd.DataFrame(), pd.DataFrame()
    tr = lab.one_at_a_time(lab.simulate(b, table(b, i, d, stop, unit), x, b["U"], leave))
    if not yard:
        return tr[KEEP], pd.DataFrame()
    pl, ps = pool if pool is not None else (can, can)
    j, dj = twins(b, S, tr.i.to_numpy(), tr.dir.to_numpy(), pl & can, ps & can, yard, seed)
    yd = lab.simulate(b, table(b, j, dj, stop, unit), x, b["U"], leave) if len(j) else pd.DataFrame(columns=KEEP)
    return tr[KEEP], yd[KEEP]


def twins(b, S, i, d, pl, ps, r, seed, window=90 * DAY):
    """r other candles for each signal: same coin, time since the session open, side and trend state, within the window."""
    rng = np.random.default_rng(seed + sum(map(ord, b["sym"])))
    key = S["mins"] * 18 + 9 * b["weekend"] + (np.nan_to_num(b["T1"]) + 1) * 3 + (np.nan_to_num(b["T4"]) + 1)
    big = int(b["t"][-1] + 10 * window)
    J, Dj = [], []
    for side, pool in ((1, pl), (-1, ps)):
        q = np.flatnonzero(pool); k = np.sort(key[q].astype(np.int64) * big + b["t"][q]); a = i[d == side]
        if not len(q) or not len(a): continue
        base = key[a].astype(np.int64) * big + b["t"][a]
        lo, hi = np.searchsorted(k, base - window), np.searchsorted(k, base + window, side="right")
        for _ in range(r):
            pick = lo + (rng.random(len(a)) * (hi - lo)).astype(int)
            good = hi > lo
            tt = k[np.minimum(pick, len(k) - 1)] % big
            good &= np.abs(tt - b["t"][a]) >= DAY // 2                        # not the same day's signal itself
            J.append(np.searchsorted(b["t"], tt[good])); Dj.append(np.full(good.sum(), side))
    if not J: return np.zeros(0, int), np.zeros(0, int)
    J, Dj = np.concatenate(J), np.concatenate(Dj); o = np.argsort(J, kind="stable")
    return J[o], Dj[o]


# ---------------------------------------------------------------------------------------------- ideas
def orb(b, name="day", L=60, **k):
    """First close beyond the high / low of the first L minutes of a session, held to the session end. One trade a session."""
    S = session(b, name); r = S["inside"] & (S["mins"] < L)
    hi, lo = by(S["sid"], np.where(r, b["h"], np.nan), "max"), by(S["sid"], np.where(r, b["l"], np.nan), "min")
    a = S["inside"] & (S["mins"] >= L); up, dn = a & (b["c"] > hi), a & (b["c"] < lo)
    f = firsts(S["sid"], up | dn)
    return trade(b, up & f, dn & f, leave=np.where(S["last"], 2, 0), session_name=name, **k)


def noise_area(b, mult=1.5, back=True, start=60, days=14, **k):
    """Follow price while it is outside the noise area. back: also leave once a candle closes on the wrong side of the day's
    average price. Several trades a day are possible."""
    S, w = session(b, "day"), mult * noise(b, days); c = b["c"]
    a = (S["mins"] >= start) & np.isfinite(w)
    up, dn = a & (c > b["open_d"] * (1 + w)) & (c > b["vwap"]), a & (c < b["open_d"] * (1 - w)) & (c < b["vwap"])
    lv = np.where(c < b["vwap"], 1, np.where(c > b["vwap"], -1, 0)) if back else np.zeros(len(c), int)
    if not back:                                                              # without the average-price exit: one trade a day
        f = firsts(S["sid"], up | dn); up, dn = up & f, dn & f
    return trade(b, up, dn, leave=np.where(S["last"], 2, lv), pool=(a & (c > b["vwap"]), a & (c < b["vwap"])), **k)


def day_break(b, k=0.75, trend=None, hours=(0, 24), side=0, **kw):
    """First close of the day (within `hours`, UTC) at least k daily ATRs away from the day's open, held to the day end."""
    S = session(b, "day"); mv = (b["c"] - b["open_d"]) / b["D"]; h = ((b["t"] + b["step"] - 1) % DAY + 1) / HOUR
    L, H = side_ok(b, trend); w = (h >= hours[0]) & (h <= hours[1])
    up, dn = w & (mv >= k) & L & (side >= 0), w & (mv <= -k) & H & (side <= 0); f = firsts(S["sid"], up | dn)
    if "leave" not in kw: kw["leave"] = np.where(S["last"], 2, 0)
    return trade(b, up & f, dn & f, **kw)


def run_below(x):
    """For each candle: how many candles in a row x has been True, up to the one before it."""
    n = np.zeros(len(x), int); k = np.flatnonzero(~x); last = np.zeros(len(x), int); last[k] = k
    last = np.maximum.accumulate(last); n[1:] = (np.arange(len(x)) - last)[:-1]
    return n


def vwap_cross(b, kind="reclaim", trend=1, away=60, start=60, once=True, leave_day=True, **k):
    """In the direction of the 4h trend (trend=1; -1 = against it). reclaim: price closes back over the day's average price after
    at least `away` minutes on the other side. bounce: after `away` minutes on the right side it dips to the average and closes
    back in our favour."""
    S, c, w = session(b, "day"), b["c"], b["vwap"]; q = max(away * MIN // b["step"], 1); T = b["T4"] * trend
    a = S["mins"] >= start
    new = np.maximum(b["d0"], 0); inday = np.arange(len(c)) - new                # candles since the day's open
    below, above = np.minimum(run_below(c < w), inday), np.minimum(run_below(c > w), inday)
    if kind == "reclaim":
        up, dn = (c > w) & (below >= q), (c < w) & (above >= q)
    else:
        up, dn = (b["l"] <= w) & (c > w) & (c > b["o"]) & (above >= q), (b["h"] >= w) & (c < w) & (c < b["o"]) & (below >= q)
    up, dn = a & up & (T == 1), a & dn & (T == -1)
    if once:
        f = firsts(S["sid"], up | dn); up, dn = up & f, dn & f
    return trade(b, up, dn, leave=np.where(S["last"], 2, 0) if leave_day else None, **k)


def quiet_asia(b, q=0.3, until=1200, end=480, days=None, trend=None, **k):
    """The range from 00:00 UTC to `end` minutes later is at most q daily ATRs wide; first close beyond it before `until`."""
    S = session(b, "day"); r = S["mins"] < end
    hi, lo = by(S["sid"], np.where(r, b["h"], np.nan), "max"), by(S["sid"], np.where(r, b["l"], np.nan), "min")
    a = (S["mins"] >= end) & (S["mins"] < until); up, dn = a & (b["c"] > hi), a & (b["c"] < lo)
    f = firsts(S["sid"], up | dn) & (hi - lo <= q * b["D"])
    if days: f &= b["weekend"] if days == "weekend" else ~b["weekend"]
    L, H = side_ok(b, trend)
    return trade(b, up & f & L, dn & f & H, leave=np.where(S["last"], 2, 0), **k)


def daily_prev(b):
    """Yesterday's finished UTC day, readable during today: body in daily ATRs (known before that day) and close location."""
    if "prev" not in b["_s"]:
        x = lab.htf_pine(b, "1d"); A = lab.shift(lab.atr(x["h"], x["l"], x["c"]), 1)
        with np.errstate(all="ignore"):
            b["_s"]["prev"] = (lab.up((x["c"] - x["o"]) / A, x["map"]), lab.up((x["c"] - x["l"]) / (x["h"] - x["l"]), x["map"]))
    return b["_s"]["prev"]


def after_trend_day(b, body=0.75, dip=0.25, how="dip", **k):
    """Yesterday was a trend day (body at least `body` daily ATRs, close in the outer quarter). Today, first pullback of `dip` daily
    ATRs from the open: enter in the trend day's direction at once (dip), or once price is back over the day's average (reclaim)."""
    S = session(b, "day"); B, P = daily_prev(b); c = b["c"]
    L, H = (B >= body) & (P >= .75), (B <= -body) & (P <= .25); mv = (c - b["open_d"]) / b["D"]
    down, upm = L & (mv <= -dip), H & (mv >= dip)
    if how == "reclaim":
        seen_d, seen_u = by(S["sid"], down.astype(float), "cummax") > 0, by(S["sid"], upm.astype(float), "cummax") > 0
        down, upm = L & seen_d & (c > b["vwap"]), H & seen_u & (c < b["vwap"])
    f = firsts(S["sid"], down | upm)
    return trade(b, down & f, upm & f, leave=np.where(S["last"], 2, 0), **k)


def side_ok(b, trend):
    """(long allowed, short allowed). trend: None, "D" = with the daily trend, "4" = with the 4h trend, "-D" / "-4" = against."""
    if not trend: return True, True
    if trend == "notup": return b["T1"] != 1, b["T1"] != -1
    T = (b["T1"] if trend[-1] == "D" else b["T4"]) * (-1 if trend[0] == "-" else 1)
    return T == 1, T == -1


def late_day(b, k=0.5, at=20, trend="D", kmax=99, side=0, days=None, ny=False, **kw):
    """At one fixed time (`at` o'clock UTC, read on the candle that closes then): price at least k daily ATRs above the day's open is
    bought, at least k below is sold. Held to the end of the UTC day unless told otherwise. ny: `at` is New York time."""
    S = session(b, "day"); x = (b["c"] - b["open_d"]) / b["D"]; now = (b["t"] + b["step"]) % DAY == int(at * HOUR)
    if ny: now = session(b, "ny>day")["mins"] + b["step"] // MIN == int(at * 60) - 570
    L, H = side_ok(b, trend); up, dn = now & (x >= k) & (x < kmax) & L & (side >= 0), now & (x <= -k) & (x > -kmax) & H & (side <= 0)
    if days: w = b["weekend"] if days == "weekend" else ~b["weekend"]; up, dn = up & w, dn & w
    if "leave" not in kw: kw["leave"] = np.where(S["last"], 2, 0)
    return trade(b, up, dn, **kw)


def stretch(b, k=0.5, trend="D", hold=4, no_fall=None, side=1, **kw):
    """Price at least k daily ATRs below the day's average price: buy (above: sell), out after `hold` hours. no_fall: skip signals that
    also qualify as the known fast-fall buy (4-hour fall of at least that many daily ATRs)."""
    x = (b["c"] - b["vwap"]) / b["D"]; L, H = side_ok(b, trend)
    up, dn = (x <= -k) & L & (side >= 0), (x >= k) & H & (side <= 0)
    if no_fall:
        mv = (b["c"] - lab.shift(b["c"], 4 * HOUR // b["step"])) / b["D"]; up, dn = up & ~(mv <= -no_fall), dn & ~(mv >= no_fall)
    return trade(b, up, dn, hold=hold, **{**dict(stop=1.5, unit="U", end_gap=-1440), **kw})


def fall(b, k=1.0, hold=4, hours=None, days=None, trend="D", spike=False, k_weekend=None, **kw):
    """The known fast-fall buy (4-hour fall of k daily ATRs in a daily uptrend), here only at some hours (UTC, of the entry) or days.
    spike: the mirror image, a 4-hour rise sold in a daily downtrend. k_weekend: a different size on Saturdays and Sundays (UTC)."""
    mv = (b["c"] - lab.shift(b["c"], 4 * HOUR // b["step"])) / b["D"]; e = b["t"] + b["step"]; h = (e % DAY) / HOUR
    if k_weekend: k = np.where(b["weekend"], k_weekend, k)
    m = (mv >= k) & side_ok(b, trend)[1] if spike else (mv <= -k) & side_ok(b, trend)[0]
    if hours: m &= (h >= hours[0]) & (h < hours[1])
    if days in ("weekend", "week"): m &= b["weekend"] if days == "weekend" else ~b["weekend"]
    elif days:                                                               # (from, to) in hours after Monday 00:00 UTC, of the entry
        q = ((e - 4 * DAY) % (7 * DAY)) / HOUR; m &= (q >= days[0]) & (q < days[1])
    no = np.zeros(len(m), bool)
    return trade(b, no if spike else m, m if spike else no, hold=hold, **{**dict(stop=1.5, unit="U", end_gap=-1440), **kw})


def calm_fall(b, k=5.0, by_clock=False, hold=4, days=None, **kw):
    """Fast fall measured against how lively the market was BEFORE it: the 4-hour fall is at least k times the 1-hour ATR of four
    hours ago, or (by_clock) k times the average absolute 4-hour move at this time of day over the last 14 days."""
    q = 4 * HOUR // b["step"]; mv = b["c"] - lab.shift(b["c"], q)
    if by_clock:
        s = (b["t"] % DAY) // b["step"]; d = b["day"] - b["day"][0]; g = np.full((d[-1] + 1, DAY // b["step"]), np.nan); g[d, s] = np.abs(mv) / b["c"]
        w = pd.DataFrame(g).rolling(14, min_periods=12).mean().shift(1).to_numpy()[d, s] * b["c"]
    else:
        w = lab.shift(b["U"], q)
    m = (mv <= -k * w) & (b["T1"] == 1)
    if days: m &= b["weekend"] if days == "weekend" else ~b["weekend"]
    return trade(b, m, np.zeros(len(m), bool), hold=hold, **{**dict(stop=1.5, unit="U", end_gap=-1440), **kw})


def weekend_gap(b, k=0.25, fade=True, at=23, hold=24, **kw):
    """Sunday `at` o'clock UTC: distance from Friday's 21:00 UTC close in daily ATRs. fade: trade back towards Friday's close."""
    e = b["t"] + b["step"]; dow = ((e - 1) // DAY + 3) % 7                    # Monday = 0, of the candle that just closed
    fri = pd.Series(np.where((dow == 4) & (e % DAY == 21 * HOUR), b["c"], np.nan)).ffill().to_numpy()
    x = (b["c"] - fri) / b["D"]; now = (dow == 6) & (e % DAY == at * HOUR); up, dn = now & (x <= -k), now & (x >= k)
    return trade(b, up if fade else dn, dn if fade else up, hold=hold, end_gap=-1440, **kw)


# ---------------------------------------------------------------------------------------------- running and reporting
FUN = dict(orb=orb, noise=noise_area, day=day_break, vwap=vwap_cross, asia=quiet_asia, after=after_trend_day, late=late_day, stretch=stretch, fall=fall, gap=weekend_gap, calm=calm_fall)


def _coin(j):
    sym, tf, variants = j
    b = load(sym, tf); out = []
    for name, fn, kw in variants:
        out.append(FUN[fn](b, **kw))
    del b; gc.collect()
    return out


def collect(tf, variants, coins=lab.MAJORS, workers=2):
    """{name: (trades, yardstick trades)} over all coins."""
    parts = lab.pmap(_coin, [(s, tf, variants) for s in coins], workers)
    cat = lambda k, w: pd.concat([p[k][w] for p in parts if len(p[k][w])] or [pd.DataFrame(columns=KEEP)], ignore_index=True)
    return {v[0]: (cat(k, 0), cat(k, 1)) for k, v in enumerate(variants)}


def done(t): return t[t.filled.astype(bool) & (t.why != "END")]


def bp(t): t = done(t); return 1e4 * (t.gross * t.riskpct).mean()


def m(t, f):
    t = done(t); q = t[f(t)]
    return f"{q.net.mean():+.3f}({len(q)})" if len(q) >= 5 else f"-({len(q)})"


YEAR = lambda t: pd.to_datetime(t.t, unit="ms").dt.year
WKND = lambda t: (t.t // DAY + 3) % 7 >= 5


def report(tf, name, tr, yd, params, extra=True):
    """Log the variant and its yardstick, print one or two lines."""
    s = lab.trial("intraday", f"{tf} {name}", tr, params, quiet=True)
    if s["n"] < 5:
        print(f"{tf} {name:34s} n={s['n']}"); return s
    y = lab.trial("intraday-yardstick", f"{tf} {name}", yd, params, quiet=True) if len(yd) else {}
    g = lab.diff(tr, yd) if len(yd) > 5 else dict(diff=np.nan, lo=np.nan, hi=np.nan, p_better=np.nan)
    print(f"{tf} {name:34s} n={s['n']:5d} {s['per_year']:4.0f}/y win={s['win']:4.1f} gross={s['gross']:+.3f} net={s['net']:+.3f} [{s['lo']:+.3f},{s['hi']:+.3f}] t={s['t']:+.1f} PF={s['pf']:.2f} "
          f"{bp(tr):+5.0f}bp hold={s['hold_h']:4.1f}h c+={s['coins_pos']}/{s['coins']} | yard {y.get('net', np.nan):+.3f} gap {g['diff']:+.3f} [{g['lo']:+.3f},{g['hi']:+.3f}]", flush=True)
    if extra:
        print(f"{'':38s} long {m(tr, lambda t: t.dir == 1)} short {m(tr, lambda t: t.dir == -1)} | with4h {m(tr, lambda t: t.T4 * t.dir == 1)} against4h {m(tr, lambda t: t.T4 * t.dir == -1)} | "
              f"withD {m(tr, lambda t: t.T1 * t.dir == 1)} againstD {m(tr, lambda t: t.T1 * t.dir == -1)} | week {m(tr, lambda t: ~WKND(t))} wkend {m(tr, WKND)} | 20-22 {m(tr, lambda t: YEAR(t) <= 2022)} 23-24 {m(tr, lambda t: YEAR(t) > 2022)}", flush=True)
    return s
