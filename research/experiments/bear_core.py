"""Bear family: scalps for falling and sideways markets. Shared readings, signal rules, exits and the run loop.

Fixed before any result was looked at
  regimes  from the last closed daily candle: up = close > EMA50, close > EMA200, EMA20 > EMA50; down = all three reversed; mixed = rest
  units    U = ATR14 of the 1h chart, D = ATR14 of the daily chart, both from the last candle closed before this chart candle opened
  exits    X4  = stop 1.5 U, out after 4 hours;  X12 = stop 2.5 U, 12 hours;  X24 = stop 1.0 D, 24 hours
  bar      week-clustered t >= 3.5, both halves positive, 7 of 10 coins, better than random entries with a 90% range above zero,
           neighbours positive
Every rule is read at the close of a chart candle and filled at the next open.
"""
import gc, os, sys, tempfile
from functools import partial
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import pandas as pd
import numba as nb
import lab
from candidates import daily_up, tr4

H = 3_600_000
OUT = os.environ.get("BEAR_OUT", os.path.join(tempfile.gettempdir(), "bear_out")); os.makedirs(OUT, exist_ok=True)
END = int(pd.Timestamp("2025-01-01", tz="UTC").timestamp() * 1000)
EXITS = {"X4": ("U", 1.5, 4), "X12": ("U", 2.5, 12), "X24": ("D", 1.0, 24)}               # unit of the stop, multiple, hours
REG = {"up": 1, "down": -1, "mixed": 0}
KEEP = ["sym", "tf", "i", "t", "dir", "entry", "gross", "net", "filled", "why", "fill_i", "exit_i", "hold_h", "riskpct", "mfe", "mae"]


class Ctx:
    """One coin on one chart: candles plus the readings the rules share."""
    def __init__(s, sym, tf):
        b = lab.bars(sym, tf); s.b = {k: b[k] for k in ("t", "o", "h", "l", "c", "v", "sym", "tf", "step")}
        s.sym, s.tf, s.step, s.c, s.h, s.l, s.o, s.t = sym, tf, b["step"], b["c"], b["h"], b["l"], b["o"], b["t"]
        s.x = {k: lab.htf_pine(s.b, k) for k in ("15m", "1h", "4h", "1d") if lab.STEP[k] > b["step"]}
        f = lambda x: lab.atr(x["h"], x["l"], x["c"])
        s.U, s.D, s.T = s.up("1h", f), s.up("1d", f), s.up("1d", daily_up)
        s.ok = np.isfinite(s.U) & np.isfinite(s.D) & np.isfinite(s.T) & (s.t >= lab.START) & (s.t < END) & (np.arange(len(s.c)) >= lab.WARMUP[tf])
        s.memo = {}

    def up(s, tf, what): return lab.up(what(s.x[tf]), s.x[tf]["map"])
    def n(s, hours): return max(int(round(hours * H / s.step)), 1)

    def ema(s, tf, k):
        """EMA of the last closed candle of tf; on a chart of that timeframe the chart's own EMA."""
        if (tf, k) not in s.memo:
            s.memo[tf, k] = lab.ema(s.c, k) if lab.STEP[tf] == s.step else s.up(tf, lambda x: lab.ema(x["c"], k))
        return s.memo[tf, k]

    def roll(s, what, hours):
        key = (what, hours)
        if key not in s.memo:
            s.memo[key] = lab.highest(s.h, s.n(hours)) if what == "hh" else lab.lowest(s.l, s.n(hours))
        return s.memo[key]

    def above200(s):
        """1 = the last closed daily close is above its EMA200, 0 = below, nan = not enough daily candles."""
        if "a200" not in s.memo:
            def f(x):
                r = (x["c"] > lab.ema(x["c"], 200)).astype(float); r[:200] = np.nan; return r
            s.memo["a200"] = s.up("1d", f)
        return s.memo["a200"]

    def btc_regime(s):
        if "btc" not in s.memo:
            b = lab.bars("BTCUSDT", "1h"); d = lab.resample({k: b[k] for k in ("t", "o", "h", "l", "c", "v")}, lab.STEP["1d"])
            j = np.searchsorted(d["t"], s.t, side="right") - 2; s.memo["btc"] = lab.up(daily_up(d), j)          # same timing as htf_pine
        return s.memo["btc"]

    def move(s, look): return s.c - lab.shift(s.c, s.n(look))


# --------------------------------------------------------------------------- rules: each returns the candles of its signals
def fall(x, look, k, reg): return np.flatnonzero((x.T == REG[reg]) & (x.move(look) <= -k * x.D))          # fell k daily ATRs in look hours
def rise(x, look, k, reg): return np.flatnonzero((x.T == REG[reg]) & (x.move(look) >= k * x.D))           # rose, sold at once


@nb.njit(cache=True)
def _rebound(fell, T, h, l, c, top0, low0, frac, wait, live):
    """After a fall: signal once the close has won back `frac` of it (or, with wait > 0, that many candles after its first candle)."""
    out = np.zeros(len(c), np.bool_)
    on, top, low, last, first = False, 0.0, 0.0, 0, 0
    for i in range(len(c)):
        if fell[i]:
            if not on:
                on, top, low, first = True, top0[i], low0[i], i
            last = i
        if not on:
            continue
        low = min(low, l[i])
        if wait > 0:
            if i - first >= wait:
                if T[i] == -1: out[i] = True
                on = False
        elif c[i] > top or i - last > live:
            on = False
        elif i > first and c[i] >= low + frac * (top - low):
            if T[i] == -1: out[i] = True
            on = False
    return np.flatnonzero(out)


def rebound(x, look=4, k=1.0, frac=0.0, wait=0, live=24):
    """Fall of k D within look hours in a daily downtrend, sold after the rebound (frac) or after `wait` hours."""
    fell = (x.T == -1) & (x.move(look) <= -k * x.D)
    return _rebound(fell, x.T, x.h, x.l, x.c, x.roll("hh", look), x.roll("ll", look), frac, x.n(wait) if wait else 0, x.n(live))


@nb.njit(cache=True)
def _stall(rose, T, c, e, live):
    """After a rise: the first close below the average, at most `live` candles after the last candle on which the rise was large enough."""
    out, armed = np.zeros(len(c), np.bool_), -1
    for i in range(1, len(c)):
        if rose[i]: armed = i
        if armed >= 0 and c[i] < e[i] and c[i - 1] >= e[i - 1]:
            if i - armed <= live and T[i] == -1: out[i] = True
            armed = -1
    return np.flatnonzero(out)


def stall(x, look, k, tf, ema=20, live=12):
    return _stall((x.T == -1) & (x.move(look) >= k * x.D), x.T, x.c, x.ema(tf, ema), x.n(live))


@nb.njit(cache=True)
def _failed(T, h, c, e, quiet, live):
    """First touch of the average from below after `quiet` candles without one, then the first close below it within `live` candles."""
    out, touch, on = np.zeros(len(c), np.bool_), -10**9, -1
    for i in range(len(c)):
        if not np.isfinite(e[i]): continue
        if h[i] >= e[i]:
            if i - touch > quiet: on = i
            touch = i
        if on >= 0:
            if i - on > live: on = -1
            elif c[i] < e[i]:
                if T[i] == -1: out[i] = True
                on = -1
    return np.flatnonzero(out)


def failed(x, tf, ema, quiet=12, live=4): return _failed(x.T, x.h, x.c, x.ema(tf, ema), x.n(quiet), x.n(live))


def breakdown(x, hours, tight):
    """Close below the low of the last `hours`, when that range is at most `tight` daily ATRs high."""
    hh, ll = lab.shift(x.roll("hh", hours), 1), lab.shift(x.roll("ll", hours), 1)
    return np.flatnonzero((x.T == -1) & (hh - ll <= tight * x.D) & (x.c < ll))


def random(x, reg, per_day=3.0, seed=5):
    """Yardstick: random candles in the regime."""
    rng = np.random.default_rng(seed + sum(map(ord, x.sym)))
    return np.flatnonzero((rng.random(len(x.c)) < per_day * x.step / 86_400_000) & (x.T == REG[reg]))


def fall_first(x, look, k, reg, gap=12):
    """Like fall, but only the first candle of a fall: no candle in the `gap` hours before it met the condition."""
    m = (x.T == REG[reg]) & (x.move(look) <= -k * x.D); n = x.n(gap)
    seen = lab.shift(pd.Series(m.astype(float)).rolling(n, min_periods=1).max().values, 1)
    return np.flatnonzero(m & ~(seen > 0))


def fall_btc(x, look, k, reg, btc):
    """fall, split by Bitcoin's own daily regime at that moment: btc = 'up' or 'notup'."""
    q = x.btc_regime(); return np.flatnonzero((x.T == REG[reg]) & (x.move(look) <= -k * x.D) & ((q == 1) if btc == "up" else (q != 1)))


def fall200(x, look, k, side, reg=None):
    """fall, split by the last closed daily close against its EMA200: side = 'above' or 'below'. reg: daily regime(s), None = any."""
    r = np.ones(len(x.c), bool) if reg is None else np.isin(x.T, [REG[q] for q in np.atleast_1d(reg)])
    return np.flatnonzero(r & (x.above200() == (side == "above")) & (x.move(look) <= -k * x.D))


def breakdown4(x, hours, tight):
    """breakdown, with the 4h trend down as well (4h close < EMA50, EMA20 < EMA50, close < EMA200)."""
    q = x.up("4h", tr4); i = breakdown(x, hours, tight); return i[q[i] == -1]


def random200(x, side, reg=None, per_day=3.0, seed=5):
    rng = np.random.default_rng(seed + sum(map(ord, x.sym)))
    r = np.ones(len(x.c), bool) if reg is None else np.isin(x.T, [REG[q] for q in np.atleast_1d(reg)])
    return np.flatnonzero((rng.random(len(x.c)) < per_day * x.step / 86_400_000) & r & (x.above200() == (side == "above")))


RULES = dict(fall200=fall200, breakdown4=breakdown4, random200=random200, fall=fall, fall_first=fall_first, fall_btc=fall_btc, rise=rise, rebound=rebound, stall=stall, failed=failed, breakdown=breakdown, random=random)


# --------------------------------------------------------------------------- one variant on one coin
def trade(x, i, d, ex, cost=lab.COST, late=0):
    """Simulate signals at candles i in direction d. ex: a name in EXITS or (unit, multiple, hours[, target in R])."""
    unit, mult, hold, *tp = EXITS[ex] if isinstance(ex, str) else ex
    i = np.asarray(i); i = i[x.ok[i]] + late; i = i[i < len(x.c) - 2]
    A = x.U if unit == "U" else x.D
    ev = pd.DataFrame(dict(i=i, dir=d, sl=x.c[i] - d * mult * A[i]))
    if not len(ev): return pd.DataFrame(columns=KEEP)
    tr = lab.simulate(x.b, ev, lab.Exits(tp1R=0, f1=0, tp2R=tp[0] if tp else 0, max_bars=x.n(hold), cost=cost), atr_series=x.U)
    return lab.one_at_a_time(tr)[KEEP]


def _job(sym, tf, variants):
    x = Ctx(sym, tf); out = {}
    for v in variants:
        i = RULES[v["rule"]](x, **v.get("p", {}))
        out[v["name"]] = trade(x, i, v["dir"], v["ex"], late=v.get("late", 0))
    del x; gc.collect()
    return out


def collect(tf, variants, workers=2):
    parts = lab.pmap(partial(_job, tf=tf, variants=variants), lab.MAJORS, workers)
    return {v["name"]: pd.concat([p[v["name"]] for p in parts if len(p[v["name"]])], ignore_index=True) for v in variants}


# --------------------------------------------------------------------------- printing
def live(tr): return tr[tr.filled.astype(bool) & (tr.why != "END")]


def without_best(t, n=5):
    wk = t.t // lab.WEEK; z = t.groupby(wk).net.sum().sort_values(ascending=False)
    return t[~wk.isin(z.index[:n])].net.mean()


def extra(tr):
    t = live(tr); y = pd.to_datetime(t.t, unit="ms").dt.year
    f = lambda m: f"{t[m].net.mean():+.2f}({int(m.sum())})" if m.sum() else "-"
    return f"20-22 {f(y <= 2022)} 23-24 {f(y >= 2023)} | " + " ".join(f"{q}:{f(y == q)}" for q in range(2020, 2025)) + f" | w/o best 5 weeks {without_best(t):+.3f}"


def run(tag, tf, variants, family="bear", yard=None, show=True):
    """Trades of all variants, logged one by one. yard: {variant name: trades} to compare with, by regime+side+exit."""
    R = collect(tf, variants)
    for v in variants:
        tr = R[v["name"]]; q = {k: z for k, z in v.items() if k != "name"}
        s = lab.trial(family, f"{tf} {tag} {v['name']}", tr, q)
        if show and s.get("n", 0) >= 5:
            g = ""
            if yard is not None and v.get("yard") in yard:
                d = lab.diff(tr, yard[v["yard"]]); g = f" | vs random {d['diff']:+.3f} [{d['lo']:+.3f},{d['hi']:+.3f}]"
            print("        ", extra(tr) + g, flush=True)
    pd.to_pickle(R, f"{OUT}/{tag}_{tf}.pkl")
    return R
