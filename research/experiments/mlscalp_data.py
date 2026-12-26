"""Readings and outcomes for the selective scalp study.

One row per 5m candle. Every reading is known at that candle's close and is defined in clock time, so one model and one score
can be read on a 5m and on a 15m chart alike. Higher-timeframe values come from the last 1h / 4h / 1d candle that had closed
before the chart candle opened (lab.htf_pine, the timing of a TradingView request that does not repaint).

Units: D = ATR(14) of daily candles, U = ATR(14) of 1h candles. Moves and distances are in D, + = up.
    mv_*   close minus the close that long ago             dd_* / up_*   close minus the highest high / lowest low of that time
    e20_1h close minus EMA(20) of 1h candles, and so on    tr_*          trend: average of 3 signs (close-EMA50, EMA20-EMA50, close-EMA200)
    vol_*  volume of that time against the 7-day average   rel_*         the coin's move minus Bitcoin's, each in its own D
Outcomes: y = move from the next open over 1, 2, 4, 8 hours / (U x square root of hours), and R = result of a real trade
(stop 1.5 U, out after that time, 0.14% cost) for a buy and a sell at every candle.
"""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import pandas as pd
import lab
from candidates import ind, daily_up

TMP = os.environ.get("MLSCALP_TMP", tempfile.gettempdir())
HOUR = 3_600_000
HOLD = [1, 2, 4, 8]                                     # hours
STOP = 1.5                                              # in U
MOVES = {"15m": .25, "30m": .5, "1h": 1, "2h": 2, "4h": 4, "8h": 8, "12h": 12, "24h": 24, "3d": 72, "7d": 168}


def bars_in(b, hours): return max(int(round(hours * HOUR / b["step"])), 1)


def tr3(x):
    c = x["c"]; r = (np.sign(c - lab.ema(c, 50)) + np.sign(lab.ema(c, 20) - lab.ema(c, 50)) + np.sign(c - lab.ema(c, 200))) / 3
    r[:200] = np.nan
    return r


def atr14(x): return lab.atr(x["h"], x["l"], x["c"])


def units(b): return ind(b, "1d", atr14), ind(b, "1h", atr14), ind(b, "1d", daily_up)


def readings(b, btc):
    """dict of float32 arrays, one value per candle of b. btc = Bitcoin's candles on the same chart."""
    c, h, l, v = b["c"], b["h"], b["l"], b["v"]; n = lambda q: bars_in(b, q)
    D, U, _ = units(b); X = {}
    with np.errstate(all="ignore"):
        for k, q in MOVES.items(): X["mv_" + k] = (c - lab.shift(c, n(q))) / D
        for k, q in (("4h", 4), ("24h", 24)):
            X["dd_" + k], X["up_" + k] = (c - lab.highest(h, n(q))) / D, (c - lab.lowest(l, n(q))) / D
        X["dd_20d"], X["up_20d"] = (c - ind(b, "1d", lambda x: lab.highest(x["h"], 20))) / D, (c - ind(b, "1d", lambda x: lab.lowest(x["l"], 20))) / D
        hh, ll = lab.highest(h, n(1)), lab.lowest(l, n(1)); X["pos_1h"] = (c - ll) / (hh - ll)
        for tf in ("1h", "4h", "1d"):
            for k in (20, 50, 200):
                def e(x, k=k):
                    y = lab.ema(x["c"], k).copy(); y[:k] = np.nan; return y
                X[f"e{k}_{tf}"] = (c - ind(b, tf, e)) / D
            X["tr_" + tf], X["rsi_" + tf] = ind(b, tf, tr3), ind(b, tf, lambda x: lab.rsi(x["c"]))
        X["slope_1d"] = ind(b, "1d", lambda x: lab.ema(x["c"], 50) - lab.shift(lab.ema(x["c"], 50), 5)) / D
        X["u_d"], X["d_pct"] = U / D, 100 * D / c
        X["d_rel"] = ind(b, "1d", lambda x: (atr14(x) / x["c"]) / lab.sma(atr14(x) / x["c"], 90))
        X["rv_4h"] = (lab.highest(h, n(4)) - lab.lowest(l, n(4))) / D
        week = lab.sma(v, n(168))
        for k, q in (("15m", .25), ("1h", 1), ("4h", 4)): X["vol_" + k] = lab.sma(v, n(q)) / week
        j = np.clip(np.searchsorted(btc["t"], b["t"]), 0, len(btc["t"]) - 1); ok = btc["t"][j] == b["t"]
        BD = ind(btc, "1d", atr14)
        for k in ("1h", "4h", "24h"): X["btc_" + k] = np.where(ok, ((btc["c"] - lab.shift(btc["c"], n(MOVES[k]))) / BD)[j], np.nan)
        for tf in ("4h", "1d"): X["btc_tr_" + tf] = np.where(ok, ind(btc, tf, tr3)[j], np.nan)
        for k in ("4h", "24h"): X["rel_" + k] = X["mv_" + k] - X["btc_" + k]
        T = b["t"] + b["step"]; X["hour"], X["dow"] = (T // HOUR) % 24, (T // 86_400_000 + 4) % 7                # 0 = Sunday
    return {k: np.where(np.isfinite(x), x, np.nan).astype("float32") for k, x in X.items()}


def outcomes(b, U):
    """(rows, 4) normalised moves from the next open; the exit candle is the one a time stop of lab.simulate uses."""
    c, o, N = b["c"], b["o"], len(b["c"]); out = np.full((N, len(HOLD)), np.nan, "float32")
    for j, q in enumerate(HOLD):
        k = bars_in(b, q) + 1
        out[:-k, j] = np.clip((c[k:] - o[1:N - k + 1]) / (U[:-k] * np.sqrt(q)), -6, 6)
    return out


def exits(b, hold): return lab.Exits(tp1R=0, f1=0, tp2R=0, max_bars=bars_in(b, hold))


def every(b, U, hold, side, stop=STOP):
    """net result in R of entering at EVERY candle (each on its own): the raw material for a matched yardstick."""
    i = np.arange(len(U)); ok = np.isfinite(U)
    r = lab.simulate(b, pd.DataFrame(dict(i=i, dir=side, sl=b["c"] - side * stop * np.where(ok, U, 1e-9))), exits(b, hold), atr_series=U)
    return np.where(ok & r.filled.to_numpy() & (r.why != "END").to_numpy(), r.net.to_numpy(), np.nan).astype("float32")


def valid(b):
    ok = np.zeros(len(b["t"]), bool); ok[lab.WARMUP[b["tf"]]:-2] = True
    return ok


def build(sym):
    b, btc = lab.bars(sym, "5m"), lab.bars("BTCUSDT", "5m")
    X = readings(b, btc); names = list(X); D, U, T = units(b)
    np.savez(os.path.join(TMP, f"mls_{sym}.npz"), t=b["t"], X=np.stack([X[k] for k in names], 1), names=np.array(names), Y=outcomes(b, U),
             T=T.astype("float32"), **{f"R{'L' if s == 1 else 'S'}{q}": every(b, U, q, s) for q in HOLD for s in (1, -1)})
    return sym, len(b["t"]), len(names)


def load(sym, *keys):
    z = np.load(os.path.join(TMP, f"mls_{sym}.npz"), allow_pickle=False)
    return {k: (list(z[k]) if k == "names" else z[k]) for k in (keys or z.files)}


def year_start(y): return int(pd.Timestamp(f"{y}-01-01", tz="UTC").timestamp() * 1000)


if __name__ == "__main__":
    for r in lab.pmap(build, lab.MAJORS, 2): print(*r, flush=True)
