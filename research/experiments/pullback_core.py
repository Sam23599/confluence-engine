"""Pullback family: buy dips in an uptrend, sell rallies in a downtrend. Shared code for the pullback_*.py scripts.

A variant is a dict:
    trig    entry trigger on the chart (see `triggers`)
    trend   higher-timeframe filter (see `trend_ok`)
    stop    stop distance in ATRs of `unit`
    unit    "atr_1h" (default), "atr" (the chart's own) or "atr_4h": used for the stop AND the trailing distance
    ex      lab.Exits settings; `hours` in the variant is the time stop in hours (0 = none)
    depth   (lo, hi): how STRETCHED the trend is, not how deep the dip is: distance of the last 4h close beyond the 4h
            EMA50 in 4h ATRs, in trade direction
    side    1 or -1: longs only or shorts only
    lim     limit order this many `unit` ATRs below the close (0 = market at the next open); lives `lim_h` hours

Everything is written once, for longs. Shorts use the same code on mirrored prices (price -> -price, RSI -> 100 - RSI).
Only discovery data is read.
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, feats

COLS = ["t", "atr", "atr_1h", "atr_4h", "ema21", "ema50", "ema200", "rsi2", "rsi14", "prev_hh_20", "prev_ll_20", "tr_1h", "tr_4h", "tr_1d",
        "btc_tr_4h", "btc_tr_1d", "adx_4h", "d50_4h", "d50_1d", "slope50_4h", "atr_rank", "rsi_1h", "rsi_4h"]
KEEP = ["sym", "tf", "i", "t", "dir", "fill_i", "exit_i", "gross", "net", "why", "mfe", "mae", "riskpct", "hold_h", "filled"]


def pine_readings(b, D):
    """Higher-timeframe readings with the timing a non-repainting TradingView script sees (lab.htf_pine). Used for the final
    numbers; the screening steps used lab.htf, which knows a finished 4h candle one chart candle earlier."""
    if b["tf"] != "1h":                                           # on the 1h chart ATR and EMA200 are the chart's own
        x = lab.htf_pine(b, "1h")
        D["atr_1h"], D["ema200_1h"] = lab.up(lab.atr(x["h"], x["l"], x["c"]), x["map"]), lab.up(lab.ema(x["c"], 200), x["map"])
    for nm in ("4h", "1d"):
        x = lab.htf_pine(b, nm); m, c = x["map"], x["c"]
        e20, e50, e200 = (lab.ema(c, k) for k in (20, 50, 200))
        D["tr_" + nm] = lab.up((np.sign(c - e50) + np.sign(e20 - e50) + np.sign(c - e200)) / 3, m)
        D["d50_" + nm] = lab.up((c - e50) / lab.atr(x["h"], x["l"], c), m)
    return D


def load(sym, tf, pine=False):
    d = feats.load(sym, tf, columns=COLS)
    D = {k: d[k].to_numpy(np.int64 if k == "t" else float) for k in COLS}
    b = lab.bars(sym, tf)
    assert len(D["t"]) == len(b["t"]) and D["t"][-1] == b["t"][-1]
    D["macd"] = lab.ema(b["c"], 12) - lab.ema(b["c"], 26)
    D["hist"] = D["macd"] - lab.ema(D["macd"], 9)
    x = lab.htf(b, "1h")
    D["ema200_1h"] = lab.up(lab.ema(x["c"], 200), x["map"])       # 1h EMA200, last closed 1h candle
    return b, pine_readings(b, D) if pine else D


def prev(x, k=1): return lab.shift(np.asarray(x, float), k)


def side(b, D, d):
    """The chart as a long trader sees it (d=1), or turned upside down for shorts (d=-1)."""
    S = dict(O=d * b["o"], C=d * b["c"], H=b["h"] if d == 1 else -b["l"], L=b["l"] if d == 1 else -b["h"],
             LL20=D["prev_ll_20"] if d == 1 else -D["prev_hh_20"], HH20=D["prev_hh_20"] if d == 1 else -D["prev_ll_20"],
             macd=d * D["macd"], hist=d * D["hist"])
    for k in ("ema21", "ema50", "ema200", "ema200_1h"):
        S[k] = d * D[k]
    for k in ("rsi2", "rsi14", "rsi_1h", "rsi_4h"):
        S[k] = D[k] if d == 1 else 100 - D[k]
    return S


def triggers(S, name, b):
    O, H, L, C = S["O"], S["H"], S["L"], S["C"]
    if name == "every_hour":                                       # yardstick: no trigger, every full hour
        return (b["t"] + b["step"]) % 3_600_000 == 0
    if name in ("ema21", "ema50", "ema200", "ema200_1h"):                       # candle dips to the average and closes back above it, up candle
        return (L <= S[name]) & (C > S[name]) & (C > O)
    if name.startswith("ema"):                                     # other lengths, for the plateau check
        e = lab.ema(C, int(name[3:])); return (L <= e) & (C > e) & (C > O)
    if name.startswith("rsi2_"):                                   # RSI(2) turns back up through the level
        x = float(name.split("_")[1]); return (prev(S["rsi2"]) < x) & (S["rsi2"] >= x)
    if name.startswith("rsi14_"):
        x = float(name.split("_")[1]); return (prev(S["rsi14"]) < x) & (S["rsi14"] >= x)
    if name == "macd":                                             # MACD crosses its signal line below zero, price above EMA200
        return (S["hist"] > 0) & (prev(S["hist"]) <= 0) & (S["macd"] < 0) & (C > S["ema200"])
    if name.startswith("down"):                                    # N lower closes in a row, then a close above the previous high
        n = int(name[4:]); r = C > prev(H)
        for k in range(1, n + 1):
            r &= prev(C, k) < prev(C, k + 1)
        return r
    if name.startswith("sweep"):                                   # takes out the low of the N candles before it and closes back above
        ll = prev(lab.lowest(L, int(name[5:]))); return (L < ll) & (C > ll)
    if name.startswith("reclaim"):                                 # first close back above the average: reclaim200, reclaim200_1h
        k = name[7:]
        e = S["ema" + k] if "ema" + k in S else lab.ema(C, int(k))
        return (C > e) & (prev(C) <= prev(e))
    if name.startswith("dipbreak"):                                # RSI(14) was under 40 in the last 24 candles, now a close above the 20-candle high
        lo = lab.lowest(S["rsi14"], 24)
        return (lo < 40) & (C > S["HH20"]) & (prev(C) <= prev(S["HH20"]))
    if name == "breakout120":                                      # reference only (another family): first close above the 120-hour high
        hh = prev(lab.highest(H, hours(120, b)))
        return (C > hh) & (prev(C) <= prev(hh))
    raise KeyError(name)


def hours(h, b): return max(int(round(h * 3_600_000 / b["step"])), 1)


def fresh(S, b, win=120, last=48):
    """The high of the last `win` hours was made within the last `last` hours: the market broke out recently."""
    return lab.highest(S["H"], hours(last, b)) >= lab.highest(S["H"], hours(win, b))


def trend_ok(D, d, name, S, b):
    t4, td, b4, bd = d * D["tr_4h"] > .9, d * D["tr_1d"] > .9, d * D["btc_tr_4h"] > .9, d * D["btc_tr_1d"] > .9
    if name.startswith("4h+fresh"):                                 # "4h+fresh" or "4h+fresh_<window>_<last>" in hours
        w = [int(x) for x in name.split("_")[1:]] or [120, 48]
        return t4 & fresh(S, b, *w)
    return {"none": np.ones(len(t4), bool), "4h": t4, "1d": td, "4h+1d": t4 & td, "4h+btc4h": t4 & b4, "4h+btc1d": t4 & bd,
            "against4h": d * D["tr_4h"] < -.9, "1d, 4h against": td & (d * D["tr_4h"] < -.3)}[name]


def signals(b, D, v):
    a = D[v.get("unit", "atr_1h")]
    lo = max(lab.WARMUP[b["tf"]], int(np.searchsorted(b["t"], lab.START)))
    rows = []
    for d in (1, -1):
        S = side(b, D, d)
        ok = triggers(S, v["trig"], b) & trend_ok(D, d, v["trend"], S, b) & np.isfinite(a) & (a > 0)
        if v.get("depth"):                                          # how far the last 4h close is beyond the 4h EMA50, in 4h ATRs
            ok &= (d * D["d50_4h"] >= v["depth"][0]) & (d * D["d50_4h"] < v["depth"][1])
        if v.get("side", d) != d:                                   # one side only (drift check)
            ok[:] = False
        ok[:lo] = False
        i = np.flatnonzero(ok)
        rows.append(pd.DataFrame(dict(i=i, dir=d)))
    ev = pd.concat(rows, ignore_index=True).sort_values("i", kind="stable").reset_index(drop=True)
    i, d = ev["i"].to_numpy(), ev["dir"].to_numpy()
    ref = b["c"][i] - d * v.get("lim", 0) * a[i]
    if v.get("lim", 0):
        ev["px"], ev["exp"] = ref, int(v.get("lim_h", 24) * 3_600_000 / b["step"])
    ev["sl"] = ref - d * v.get("stop", 3) * a[i]
    ok = np.isfinite(ev["sl"]) & (ev["sl"] > 0)
    return ev[ok].reset_index(drop=True), a


def exits(v, step):
    x = dict(tp1R=0., f1=.5, tp2R=0., trailR=-1.)
    x.update(v.get("ex", {}))
    return lab.Exits(max_bars=int(v.get("hours", 0) * 3_600_000 / step), **x)


TRAIL5 = dict(trailR=0., trail_atr=5.)


def run(b, D, v, solo=False):
    """Trades of one variant on one coin. solo=True keeps every signal, otherwise one position at a time."""
    ev, a = signals(b, D, v)
    tr = lab.simulate(b, ev, exits(v, b["step"]), atr_series=a)
    return (tr if solo else lab.one_at_a_time(tr))[KEEP]


def _coin(job):
    sym, tf, V, pine = job
    b, D = load(sym, tf, pine)
    return {n: run(b, D, v, v.get("solo", False)) for n, v in V.items()}


def grid(tf, V, coins=lab.MAJORS, workers=2, pine=False):
    """{variant name: trades of all coins}. V: {name: variant}."""
    jobs = [(s, tf, V, pine) for s in coins]
    out = lab.pmap(_coin, jobs, workers) if workers > 1 else [_coin(j) for j in jobs]
    return {n: pd.concat([o[n] for o in out], ignore_index=True) for n in V}


H1, H2 = int(pd.Timestamp("2023-01-01", tz="UTC").timestamp() * 1000), int(pd.Timestamp("2025-01-01", tz="UTC").timestamp() * 1000)


def parts(tr):
    """Net R per trade in both halves and by side, plus net R per coin-year."""
    f = tr[tr["filled"] & (tr["why"] != "END")]
    m = lambda q: round(float(q["net"].mean()), 3) if len(q) else np.nan
    return dict(h1=m(f[f["t"] < H1]), h2=m(f[f["t"] >= H1]), long=m(f[f["dir"] == 1]), short=m(f[f["dir"] == -1]))
