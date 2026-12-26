"""Shared parts of the "fade the extreme" experiments: loading, event definitions, stops and the run loop.

Units
  U   = ATR(14) of the last closed 1-hour candle, as known one chart candle BEFORE the signal candle, so the shock itself
        does not widen the stop. Using the 1-hour unit on every chart keeps the stop wide and the cost small on 5m.
  dir = the direction of the trade: +1 buys a fall, -1 sells a spike.
Every signal is read at the close of candle i and filled at the next open.
"""
import os, sys, gc, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import pandas as pd
import lab, feats

COLS = ["t", "atr", "range_atr", "body", "wick_up", "wick_dn", "vol_ratio", "vol_ratio_1d", "d_ema50", "d_ema200", "ema21",
        "ema50", "ema200", "bbp", "rsi14", "rsi2", "atr_1h", "atr_1d", "tr_4h", "tr_1d", "pdh", "pdl", "prev_hh_7d", "prev_ll_7d",
        "atr_rank", "adx", "btc_mom_4h", "btc_tr_4h", "btc_tr_1d", "hour_utc", "dow"]
KEEP = ["sym", "tf", "i", "t", "dir", "gross", "net", "filled", "why", "fill_i", "exit_i", "hold_h", "riskpct", "mfe", "mae"]
CTX = ["tr_4h", "tr_1d", "btc_tr_4h", "btc_tr_1d", "atr_rank", "btc_mom_4h", "hour_utc"]
OUT = os.environ.get("REVERSAL_OUT", os.path.join(tempfile.gettempdir(), "reversal_out"))     # trades of each round, for later slicing
os.makedirs(OUT, exist_ok=True)


def load(sym, tf):
    """Readings plus a few extra columns: U, the fast move over 1h / 4h in daily ATRs, and the tradable range."""
    d, b = feats.load(sym, tf, columns=COLS), lab.bars(sym, tf)
    c, st = b["c"], b["step"]
    d["U"] = lab.shift(d["atr_1h"].to_numpy(float), 1)
    D1 = lab.shift(d["atr_1d"].to_numpy(float), 1)
    for nm, ms in (("mv1", 3_600_000), ("mv4", 14_400_000), ("mv24", 86_400_000)):
        d[nm] = (c - lab.shift(c, max(ms // st, 1))) / D1
    d["pc"] = lab.shift(c, 1)
    ok = np.zeros(len(c), bool); ok[max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START))):-2] = True
    return d, b, ok & np.isfinite(d["U"].to_numpy(float)) & np.isfinite(D1)


def sides(d, b, name, k):
    """(buy, sell) masks for one event at strength k."""
    c, o, h, l = b["c"], b["o"], b["h"], b["l"]
    g = lambda x: d[x].to_numpy(float)
    with np.errstate(invalid="ignore"):
        if name == "climax":        # big candle on heavy volume, closed against us
            m = (g("range_atr") >= k) & (g("vol_ratio_1d") >= 3); return m & (c < o), m & (c > o)
        if name == "wick":          # big candle on heavy volume that already rejected: wick at least 40% of the range
            m = (g("range_atr") >= k) & (g("vol_ratio_1d") >= 3)
            return m & (g("wick_dn") >= .4) & (g("wick_dn") > g("wick_up")), m & (g("wick_up") >= .4) & (g("wick_up") > g("wick_dn"))
        if name == "stretch":       # distance from EMA 50 in chart ATRs
            x = g("d_ema50"); return x <= -k, x >= k
        if name == "bb":            # Bollinger position, 1 = at the band
            x = g("bbp"); return x <= -k, x >= k
        if name == "rsi":           # RSI 14 at k or below / 100-k or above
            x = g("rsi14"); return x <= k, x >= 100 - k
        if name in ("mv1", "mv4", "mv24"):   # move over 1 / 4 / 24 hours in daily ATRs
            x = g(name); return x <= -k, x >= k
        if name in ("pd", "wk"):    # sweep of yesterday's / the 7-day low or high that closes back inside
            lo, hi = (g("pdl"), g("pdh")) if name == "pd" else (g("prev_ll_7d"), g("prev_hh_7d"))
            pc = g("pc"); v = g("vol_ratio_1d") >= k
            return (l < lo) & (c > lo) & (pc > lo) & v, (h > hi) & (c < hi) & (pc < hi) & v
    raise KeyError(name)


def events(d, b, ok, name, k, stop=2.5, ext=None, ctx=None, side=0, delay=0, extra=None):
    """Signals as a table. stop: distance in U from the close. ext: if given, the stop is at least ext*U beyond the candle's
    extreme. ctx: 'with' / 'against' the 4h trend. side: +1 buys only, -1 sells only. delay: enter that many candles later."""
    L, S = sides(d, b, name, k)
    if ctx:
        q = d["tr_4h"].to_numpy(float); lim = .9
        L, S = (L & (q > lim), S & (q < -lim)) if ctx == "with" else (L & (q < -lim), S & (q > lim))
    if extra is not None:
        eL, eS = extra(d, b); L, S = L & eL, S & eS
    L, S = L & ok & (side >= 0), S & ok & (side <= 0)
    i = np.flatnonzero(L ^ S); dr = np.where(L[i], 1, -1)
    U, c = d["U"].to_numpy(float)[i], b["c"]
    sl = c[i] - dr * stop * U
    if ext is not None:
        x = np.where(dr == 1, b["l"][i] - ext * U, b["h"][i] + ext * U)
        sl = np.where(dr == 1, np.minimum(sl, x), np.maximum(sl, x))
    ev = pd.DataFrame(dict(i=i + delay, dir=dr, sl=sl, sig=i))
    for q in CTX:
        ev[q] = d[q].to_numpy(float)[i]
    return ev


def hours(tf, h): return int(round(h * 3_600_000 / lab.STEP[tf]))


def slim(tr): return tr[KEEP + [c for c in CTX if c in tr] + (["tag"] if "tag" in tr else [])]


def collect(job, syms=lab.MAJORS, workers=2):
    """job(sym) -> {name: trades}. Two worker processes, one coin each."""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(workers) as ex:
        parts = list(ex.map(job, syms))
    return {k: pd.concat([p[k] for p in parts if k in p], ignore_index=True) for k in parts[0]}


def split(tr, col="net"):
    """Halves and sides of a set of trades, as short text."""
    t = tr[tr.filled & (tr.why != "END")]; y = pd.to_datetime(t.t, unit="ms").dt.year
    f = lambda m: f"{t[m][col].mean():+.3f}({int(m.sum())})" if m.sum() else "-"
    return f"20-22 {f(y <= 2022)}  23-24 {f(y >= 2023)} | long {f(t.dir == 1)}  short {f(t.dir == -1)}"
