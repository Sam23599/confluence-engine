"""Candidate rules, written from their description and with TradingView's higher-timeframe timing (lab.htf_pine).
Each function gets the coin's candles and Bitcoin's candles and returns (signals, exits, atr series for trailing)."""
from __future__ import annotations
import numpy as np
import pandas as pd
import lab

H = 3_600_000


def ind(b, tf, what):
    """A reading from the last higher-timeframe candle that closed before this chart candle opened."""
    x = lab.htf_pine(b, tf)
    return lab.up(what(x), x["map"])


def daily_up(x):
    e20, e50, e200 = lab.ema(x["c"], 20), lab.ema(x["c"], 50), lab.ema(x["c"], 200)
    r = ((x["c"] > e50) & (x["c"] > e200) & (e20 > e50)).astype(float) - ((x["c"] < e50) & (x["c"] < e200) & (e20 < e50))
    r[:200] = np.nan                                       # not enough daily candles for the 200 average yet
    return r


def fast_fall(b, btc, k=1.0, stop=1.5, hold_h=4, look_h=4, side="long"):
    """In a daily uptrend, buy after price has fallen at least k daily ATRs within look_h hours. Close after hold_h hours."""
    c, n, m = b["c"], int(look_h * H / b["step"]), int(hold_h * H / b["step"])
    D = ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"]))
    U = ind(b, "1h", lambda x: lab.atr(x["h"], x["l"], x["c"]))
    T = ind(b, "1d", daily_up)
    mv = c - lab.shift(c, n)
    long, short = (T == 1) & (mv <= -k * D), (T == -1) & (mv >= k * D)
    sig = {"long": long, "short": short, "both": long | short}[side]
    i = np.flatnonzero(sig & np.isfinite(U))
    d = np.where(long[i], 1, -1)
    return pd.DataFrame(dict(i=i, dir=d, sl=c[i] - d * stop * U[i])), lab.Exits(tp1R=0, f1=0, tp2R=0, max_bars=m), U


def tr4(x):
    """4h trend: +1 when close > EMA50, EMA20 > EMA50 and close > EMA200; -1 when all three are reversed; else 0."""
    e20, e50, e200 = lab.ema(x["c"], 20), lab.ema(x["c"], 50), lab.ema(x["c"], 200)
    s = np.sign(x["c"] - e50) + np.sign(e20 - e50) + np.sign(x["c"] - e200)
    r = np.where(s > 2.5, 1.0, np.where(s < -2.5, -1.0, 0.0)); r[:200] = np.nan
    return r


def hour_close(b):
    """True on chart candles that close together with an hour (always true on 1h)."""
    return (b["t"] + b["step"]) % H == 0


def atr1h(b): return ind(b, "1h", lambda x: lab.atr(x["h"], x["l"], x["c"]))


def frame(i, d, c, stop):
    return pd.DataFrame(dict(i=i, dir=d, sl=c[i] - d * stop[i]))


def breakout(b, btc, days=20, stop=3.0, trail=8.0, trend=False, side="both", tp1R=0.0, f1=0.0, tp2R=0.0, own=False):
    """Close of the hour beyond the highest high / lowest low of the last `days` days (1h candles closed before this hour).
    Stop and trail in 1-hour ATRs. Runs the same on 5m, 15m and 1h charts."""
    c, A = b["c"], atr1h(b)
    if own:                                                 # on a 1h chart use the ATR of the candle that just closed
        x = _own(b, "1h"); A = lab.up(lab.atr(x["h"], x["l"], x["c"]), x["map"])
    hh, ll = ind(b, "1h", lambda x: lab.highest(x["h"], days * 24)), ind(b, "1h", lambda x: lab.lowest(x["l"], days * 24))
    up, dn = hour_close(b) & (c > hh), hour_close(b) & (c < ll)
    if trend:
        T = ind(b, "4h", tr4); up &= T == 1; dn &= T == -1
    if side != "both":
        up, dn = up & (side == "long"), dn & (side == "short")
    i = np.flatnonzero((up | dn) & np.isfinite(A)); d = np.where(up[i], 1, -1)
    return frame(i, d, c, stop * A), lab.Exits(tp1R=tp1R, f1=f1, tp2R=tp2R, max_bars=0, trailR=0, trail_atr=trail), A


def place30(b, days=30):
    """Where the close sits in the range of the last `days` finished UTC days plus today so far: 0 = low, 1 = high."""
    x = lab.htf_pine(b, "1d")
    hh, ll = lab.up(lab.highest(x["h"], days), x["map"]), lab.up(lab.lowest(x["l"], days), x["map"])
    day = pd.Series(b["t"] // 86_400_000)
    hi = pd.Series(b["h"]).groupby(day).cummax().values; lo = pd.Series(b["l"]).groupby(day).cummin().values
    hh, ll = np.maximum(hh, hi), np.minimum(ll, lo)
    return (b["c"] - ll) / (hh - ll)


def range_edge(b, btc, place=0.9, look=120, stop=3.0, trail=5.0, unit="chart", trend=True):
    """First close beyond the last `look` candles' high/low while price is in the outer part of its 30-day range and the 4h
    trend agrees. unit: ATR of the chart or of the 1h candles for stop and trail."""
    c, P = b["c"], place30(b)
    A = lab.atr(b["h"], b["l"], c) if unit == "chart" else atr1h(b)
    hh, ll = lab.shift(lab.highest(b["h"], look), 1), lab.shift(lab.lowest(b["l"], look), 1)
    up = (c > hh) & (lab.shift(c, 1) <= lab.shift(hh, 1)) & (P > place)
    dn = (c < ll) & (lab.shift(c, 1) >= lab.shift(ll, 1)) & (P < 1 - place)
    if trend:
        T = ind(b, "4h", tr4); up &= T == 1; dn &= T == -1
    i = np.flatnonzero((up | dn) & np.isfinite(A)); d = np.where(up[i], 1, -1)
    return frame(i, d, c, stop * A), lab.Exits(0, 0, 0, 0, trailR=0, trail_atr=trail), A


def random_trend(b, btc, stop=3.0, trail=8.0, unit="1h", per_day=3.0, side="both", seed=5, tp1R=0.0, f1=0.0, tp2R=0.0, place=None):
    """Yardstick: a random candle, traded in the direction of the 4h trend, with the exits of the rule it is compared with."""
    c = b["c"]; A = lab.atr(b["h"], b["l"], c) if unit == "chart" else atr1h(b)
    T = ind(b, "4h", tr4); P = place30(b) if place else None
    rng = np.random.default_rng(seed + sum(map(ord, b["sym"])))
    m = (rng.random(len(c)) < per_day * b["step"] / 86_400_000) & np.isfinite(A) & np.isfinite(T) & (T != 0)
    if place: m &= np.where(T == 1, P > place, P < 1 - place)
    if side != "both": m &= T == (1 if side == "long" else -1)
    i = np.flatnonzero(m)
    return frame(i, T[i].astype(int), c, stop * A), lab.Exits(tp1R=tp1R, f1=f1, tp2R=tp2R, max_bars=0, trailR=0, trail_atr=trail), A


def random_fall(b, btc, stop=1.5, hold_h=4, per_day=6.0, seed=5):
    """Yardstick for the fast-fall buy: random buys in a daily uptrend with the same stop and time exit."""
    T, U = ind(b, "1d", daily_up), atr1h(b); c = b["c"]
    rng = np.random.default_rng(seed + sum(map(ord, b["sym"])))
    i = np.flatnonzero((rng.random(len(c)) < per_day * b["step"] / 86_400_000) & (T == 1) & np.isfinite(U))
    return frame(i, np.ones(len(i), int), c, stop * U), lab.Exits(0, 0, 0, max_bars=int(hold_h * H / b["step"])), U


def _own(b, tf):
    """The coin's own candles of timeframe tf, readable at each chart candle: on a chart of the same timeframe the current
    closed candle, on a faster chart the last one that had closed before the candle opened (TradingView timing)."""
    if lab.STEP[tf] == b["step"]:
        x = {k: b[k] for k in "tohlcv"}; x["map"] = np.arange(len(b["c"])); return x
    return lab.htf_pine(b, tf)


def score8(b, btc):
    """Average of eight trend readings, each clipped to -1..+1, times 100. Closed candles only."""
    clip = lambda x: np.nan_to_num(np.clip(x, -1, 1))
    h1, h4, d1 = _own(b, "1h"), lab.htf_pine(b, "4h"), lab.htf_pine(b, "1d")
    B = _own(btc, "1h"); j = np.clip(np.searchsorted(btc["t"], b["t"], side="right") - 1, 0, len(btc["t"]) - 1)
    at = lambda x, a: lab.atr(x["h"], x["l"], x["c"], a)
    with np.errstate(all="ignore"):
        A1, A4, AD = at(h1, 14), at(h4, 14), at(d1, 14)
        pos = lambda x, n: 2 * (x["c"] - lab.lowest(x["l"], n)) / (lab.highest(x["h"], n) - lab.lowest(x["l"], n)) - 1
        r = [lab.up(clip((h1["c"] - lab.shift(h1["c"], 4)) / (4 * A1)), h1["map"]),
             lab.up(clip(lab.macd_hist(h4["c"]) / A4 / .5), h4["map"]),
             lab.up(clip(lab.macd_hist(d1["c"]) / AD / .5), d1["map"]),
             lab.up(clip((lab.rsi(h4["c"]) - 50) / 25), h4["map"]),
             lab.up(clip((B["c"] - lab.shift(B["c"], 24)) / (2 * np.sqrt(24) * at(B, 14))), B["map"])[j],
             lab.up((np.sign(B["c"] - lab.ema(B["c"], 50)) + np.sign(lab.ema(B["c"], 20) - lab.ema(B["c"], 50)) + np.sign(B["c"] - lab.ema(B["c"], 200))) / 3, B["map"])[j],
             lab.up(clip(pos(h1, 24)), h1["map"]), lab.up(clip(pos(h1, 720)), h1["map"])]
    return 100 * np.mean([np.nan_to_num(x) for x in r], axis=0)


def _flip(b, S, enter, leave, stop, side="both"):
    """Long at S >= enter, short at S <= -enter; out at the fixed stop or once S reaches the opposite `leave` level."""
    A = lab.up(lab.atr(*(_own(b, "1h")[k] for k in "hlc")), _own(b, "1h")["map"])
    on = hour_close(b) if b["step"] == H else (b["t"] % H == 0)            # faster charts see the new hour on its first candle
    up, dn = on & (S >= enter), on & (S <= -enter)
    out = np.zeros(len(S), np.int8); out[on & (S < -leave)] = 1; out[on & (S > leave)] = -1
    if side != "both": up, dn = up & (side == "long"), dn & (side == "short")
    i = np.flatnonzero((up | dn) & np.isfinite(A)); d = np.where(up[i], 1, -1)
    return frame(i, d, b["c"], stop * A), lab.Exits(0, 0, 0, 0), A, out


def score_flip(b, btc, enter=30, leave=30, stop=5.0, side="both"):
    return _flip(b, score8(b, btc), enter, leave, stop, side)


def pos7_flip(b, btc, zone=0.65, stop=5.0, side="both"):
    """7-day range position alone: long in the top part, short in the bottom part, out when it reaches the other side."""
    x = _own(b, "1h"); p = lab.up((x["c"] - lab.lowest(x["l"], 168)) / (lab.highest(x["h"], 168) - lab.lowest(x["l"], 168)), x["map"])
    k = 200 * (zone - .5)
    return _flip(b, 200 * (np.nan_to_num(p, nan=.5) - .5), k, k, stop, side)


def deep_pullback(b, btc, stop=3.0, trail=8.0, side="both"):
    """Daily trend up, 4h trend at least 2 of 3 down, first close back above the 1h EMA200. Mirror for shorts."""
    f3 = lambda x: (np.sign(x["c"] - lab.ema(x["c"], 50)) + np.sign(lab.ema(x["c"], 20) - lab.ema(x["c"], 50)) + np.sign(x["c"] - lab.ema(x["c"], 200))) / 3
    x = _own(b, "1h"); E, A = lab.up(lab.ema(x["c"], 200), x["map"]), lab.up(lab.atr(x["h"], x["l"], x["c"]), x["map"])
    D, Q, c = ind(b, "1d", f3), ind(b, "4h", f3), b["c"]
    up = (D > .9) & (Q < -.3) & (c > E) & (lab.shift(c, 1) <= lab.shift(E, 1)); dn = (D < -.9) & (Q > .3) & (c < E) & (lab.shift(c, 1) >= lab.shift(E, 1))
    if side != "both": up, dn = up & (side == "long"), dn & (side == "short")
    i = np.flatnonzero((up | dn) & np.isfinite(A)); d = np.where(up[i], 1, -1)
    return frame(i, d, c, stop * A), lab.Exits(0, 0, 0, 0, trailR=0, trail_atr=trail), A


def breakout120(b, btc, stop=4.0, trail=10.0, tp1R=0.0, f1=0.0, tp2R=0.0, side="both"):
    """First close beyond the last 120 chart candles' high/low with the 4h trend; stop and trail in 1h ATRs."""
    c, A, T = b["c"], lab.up(lab.atr(*(_own(b, "1h")[k] for k in "hlc")), _own(b, "1h")["map"]), ind(b, "4h", tr4)
    hh, ll = lab.shift(lab.highest(b["h"], 120), 1), lab.shift(lab.lowest(b["l"], 120), 1)
    up = (c > hh) & (lab.shift(c, 1) <= lab.shift(hh, 1)) & (T == 1); dn = (c < ll) & (lab.shift(c, 1) >= lab.shift(ll, 1)) & (T == -1)
    if side != "both": up, dn = up & (side == "long"), dn & (side == "short")
    i = np.flatnonzero((up | dn) & np.isfinite(A)); d = np.where(up[i], 1, -1)
    return frame(i, d, c, stop * A), lab.Exits(tp1R=tp1R, f1=f1, tp2R=tp2R, max_bars=0, trailR=0, trail_atr=trail), A


# --------------------------------------------------------------------------- round two
def above200(x):
    r = np.where(x["c"] > lab.ema(x["c"], 200), 1.0, -1.0); r[:200] = np.nan
    return r


def _dates(b):
    t = pd.to_datetime(b["t"], unit="ms"); return t.dayofweek.to_numpy(), pd.to_datetime(b["t"] + b["step"], unit="ms")


def scalp(b, btc, parts="F", k=1.0, k_week=0.5, k_mixed=1.25, trend="strict", target=0.0, tp1=0.0, stop=1.5, hold_h=4, only=None):
    """The scalp family. parts: F fast fall | W smaller size at weekends (UTC) | M bigger size in a mixed daily market |
    E evening buy on strong weekdays | H hot-market fall. target / tp1: take-profits as a share of the fall (0 = none; with
    tp1 half is closed there and the stop moves to entry)."""
    c, st = b["c"], b["step"]; n, m = 4 * H // st, int(hold_h * H / st)
    D = ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])); U = atr1h(b); S = ind(b, "1d", daily_up); A2 = ind(b, "1d", above200)
    up = (S == 1) if trend == "strict" else (A2 == 1)
    fall = lab.shift(c, n) - c
    wd, close = _dates(b); rows = []
    with np.errstate(invalid="ignore"):
        need = np.full(len(c), np.inf)
        if "F" in parts: need = np.where(up, k, need)
        if "W" in parts: need = np.where((S == 1) & (wd >= 5), np.minimum(k_week, need), need)
        if "M" in parts: need = np.where(S == 0, np.minimum(k_mixed, need), need)
        sig = fall >= need * D
        s_ = np.where(sig, stop, np.nan); kind = np.where(sig, "F", "")
        if "E" in parts:
            day = pd.Series(b["t"] // 86_400_000); do = pd.Series(b["o"]).groupby(day).transform("first").to_numpy()
            cw = close.dayofweek.to_numpy(); ev = (close.hour.to_numpy() == 21) & (close.minute.to_numpy() == 0) & (cw < 5) & (c >= do + .5 * D)
            kind = np.where(ev & ~sig, "E", kind); s_ = np.where(ev & ~sig, 2.0, s_); sig |= ev
        if "H" in parts:
            x = lab.htf_pine(b, "1h"); ref = lab.up(x["c"], x["map"]); hot = (U / c >= .03) & (ref - c >= U)
            hr = b["t"] // H; first = hot & ~pd.Series(hot).groupby(hr).shift(1, fill_value=False).groupby(hr).cummax().to_numpy()
            kind = np.where(first & ~sig, "H", kind); s_ = np.where(first & ~sig, 1.5, s_); sig |= first
    if only: sig &= kind == only
    i = np.flatnonzero(sig & np.isfinite(U)); risk = s_[i] * U[i]
    ev = pd.DataFrame(dict(i=i, dir=1, sl=c[i] - risk, kind=kind[i], fallD=fall[i] / D[i]))
    F_ = (ev.kind == "F").to_numpy()
    if target: ev["tp2R"] = np.where(F_, target * fall[i] / risk, 0.0)
    if tp1: ev["tp1R"] = np.where(F_, tp1 * fall[i] / risk, 0.0)
    return ev, lab.Exits(tp1R=0, f1=.5 if tp1 else 0, tp2R=0, max_bars=m, be1=bool(tp1)), U


def main_rule(b, btc, setups="BP", exit_="trail", stop=3.0, trail=8.0, tp1R=0.0, short_rules=False, side="both"):
    """20-day breakout (B) and deep pullback (P). exit_: 'trail' or 'score' (out when the trend score passes the opposite 30).
    short_rules: no shorts in a full daily uptrend, and cover once price has fallen 1.5 daily ATR within 4 hours."""
    x = _own(b, "1h"); A = lab.up(lab.atr(x["h"], x["l"], x["c"]), x["map"]); c = b["c"]
    d = np.zeros(len(c), int); kind = np.full(len(c), "", object)
    for nm, fn in (("B", breakout), ("P", deep_pullback)):
        if nm in setups:
            e = fn(b, btc)[0]; m = d[e.i] == 0; d[e.i[m]] = e.dir[m]; kind[e.i[m]] = nm
    leave = np.zeros(len(c), np.int8)
    if exit_ == "score":
        S = score8(b, btc); leave[S < -30] = 1; leave[S > 30] = -1
    if short_rules:
        D = ind(b, "1d", lambda q: lab.atr(q["h"], q["l"], q["c"])); n = 4 * H // b["step"]
        d[(d == -1) & (ind(b, "1d", daily_up) == 1)] = 0
        cover = lab.shift(c, n) - c >= 1.5 * D
        leave = np.where(cover & (leave == 0), -1, np.where(cover & (leave == 1), 2, leave)).astype(np.int8)
    if side != "both": d[d == (-1 if side == "long" else 1)] = 0
    i = np.flatnonzero((d != 0) & np.isfinite(A)); ev = frame(i, d[i], c, stop * A); ev["kind"] = kind[i]
    ex = lab.Exits(tp1R=tp1R, f1=.5 if tp1R else 0, tp2R=0, max_bars=0, trailR=0 if exit_ == "trail" else -1, trail_atr=trail)
    return ev, ex, A, leave


def random_score_exit(b, btc, stop=5.0, per_day=.35, seed=5):
    """Yardstick for the score exit: random candles in the direction of the 4h trend."""
    ev, _, A = random_trend(b, btc, stop=stop, per_day=per_day, seed=seed)
    S = score8(b, btc); leave = np.zeros(len(S), np.int8); leave[S < -30] = 1; leave[S > 30] = -1
    return ev, lab.Exits(0, 0, 0, 0), A, leave
