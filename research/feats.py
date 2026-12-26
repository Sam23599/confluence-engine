"""One row per candle with the readings an idea may need, all known at that candle's close.

    import feats;  d = feats.load("BTCUSDT", "15m")        cached DataFrame, row k = candle k of lab.bars(...)
    python feats.py [discovery|open]                        builds the cache

Units: distances and moves are in ATRs of the chart unless the name ends in _pct. Signs: + = up. No column uses a
higher-timeframe candle that had not closed yet, except open4h (the running 4-hour candle's open, known at once).
"""
import os, sys
import numpy as np
import pandas as pd
import lab
import engine as E

NY = "America/New_York"


def build(sym, tf, where="discovery", btc=None):
    b = lab.bars(sym, tf, where)
    o, h, l, c, v = (b[k] for k in "ohlcv")
    n, step = len(c), b["step"]
    a = lab.atr(h, l, c)
    D = dict(t=b["t"], atr=a, atr_pct=100 * a / c)
    per = lambda ms_: max(int(round(ms_ / step)), 1)
    H, DAY = 3_600_000, 86_400_000
    with np.errstate(all="ignore"):
        # volatility regime
        D["atr_rank"] = lab.prank(a / c, per(30 * DAY))                       # 0-1, against the last 30 days
        D["atr_fast_slow"] = a / lab.sma(a, per(3 * DAY))
        w = 4 * lab.std(c, 20) / lab.sma(c, 20)
        D["bbw_rank"] = lab.prank(w, 200)
        # moves over fixed clock times, in units of the typical move for that time
        for nm, k in (("1h", H), ("4h", 4 * H), ("1d", DAY), ("3d", 3 * DAY), ("7d", 7 * DAY), ("30d", 30 * DAY)):
            if k >= step:
                p = per(k)
                D["mom_" + nm] = (c - lab.shift(c, p)) / (a * np.sqrt(p))
        # where price sits in its recent range: 0 = at the low, 1 = at the high; and bars since the extreme was made
        for nm, k in (("20", 20), ("55", 55), ("1d", per(DAY)), ("7d", per(7 * DAY)), ("30d", per(30 * DAY))):
            hh, ll = lab.highest(h, k), lab.lowest(l, k)
            D["rngpos_" + nm] = (c - ll) / (hh - ll)
            D["prev_hh_" + nm], D["prev_ll_" + nm] = lab.shift(hh, 1), lab.shift(ll, 1)      # highest/lowest BEFORE this candle
        # chart-timeframe averages and oscillators
        for k in (21, 50, 200):
            e = lab.ema(c, k)
            D[f"ema{k}"] = e
            D[f"d_ema{k}"] = (c - e) / a
            D[f"slope_ema{k}"] = (e - lab.shift(e, max(k // 4, 3))) / a
        D["rsi14"], D["rsi2"] = lab.rsi(c, 14), lab.rsi(c, 2)
        D["bbp"] = (c - lab.sma(c, 20)) / (2 * lab.std(c, 20))                 # -1 lower band, +1 upper band
        D["macd_h"] = lab.macd_hist(c) / a
        D["adx"] = lab.adx(h, l, c)
        k = 40; D["eff"] = np.abs(c - lab.shift(c, k)) / pd.Series(np.abs(np.diff(c, prepend=c[0]))).rolling(k).sum().values  # trend efficiency
        # candle shape and volume
        rng = np.maximum(h - l, 1e-12)
        D["range_atr"], D["body"] = (h - l) / lab.shift(a, 1), (c - o) / rng
        D["wick_up"], D["wick_dn"] = (h - np.maximum(o, c)) / rng, (np.minimum(o, c) - l) / rng
        D["vol_ratio"] = v / lab.shift(lab.sma(v, 20), 1)
        D["vol_ratio_1d"] = v / lab.shift(lab.sma(v, per(DAY)), 1)
        D["taker"] = 2 * b["tb"] / np.where(v > 0, v, np.nan) - 1                # +1 all buyers aggressive (not on TradingView)
        # higher timeframes: last closed candle
        for nm in ("1h", "4h", "1d"):
            if lab.STEP[nm] < step:
                continue
            x = lab.htf(b, nm); m, hc = x["map"], x["c"]; ha = lab.atr(x["h"], x["l"], hc)
            e20, e50, e200 = lab.ema(hc, 20), lab.ema(hc, 50), lab.ema(hc, 200)
            D[f"atr_{nm}"] = lab.up(ha, m)
            D[f"tr_{nm}"] = lab.up((np.sign(hc - e50) + np.sign(e20 - e50) + np.sign(hc - e200)) / 3, m)   # trend -1..+1
            D[f"d50_{nm}"] = lab.up((hc - e50) / ha, m)
            D[f"slope50_{nm}"] = lab.up((e50 - lab.shift(e50, 5)) / ha, m)
            D[f"adx_{nm}"], D[f"rsi_{nm}"] = lab.up(lab.adx(x["h"], x["l"], hc), m), lab.up(lab.rsi(hc), m)
            D[f"macdh_{nm}"] = lab.up(lab.macd_hist(hc) / ha, m)
        # v1 context and levels
        F = E.build_features(lab.frame(b))
        for k_ in ("bias4", "bias1", "dbias", "open4", "pdh", "pdl", "orh", "orl", "asiah", "asial", "lonh", "lonl", "ph1h", "pl1h",
                   "ph15", "pl15", "ema188"):
            D["open4h" if k_ == "open4" else k_] = F[k_]
        # clock
        T = pd.to_datetime(b["t"] + step, unit="ms", utc=True)                   # close time of the candle
        ny = T.tz_convert(NY)
        D["hour_utc"], D["dow"] = np.asarray(T.hour), np.asarray(T.day_of_week)
        D["ny_min"] = np.asarray(ny.hour * 60 + ny.minute)
        # what Bitcoin is doing (same candle close)
        if btc is not None and sym != "BTCUSDT":
            j = np.searchsorted(btc["t"].values, b["t"]); j = np.clip(j, 0, len(btc) - 1)
            ok = btc["t"].values[j] == b["t"]
            for k_ in ("tr_4h", "tr_1d", "tr_1h", "mom_1h", "mom_4h", "mom_1d", "mom_7d", "atr_rank"):
                if k_ in btc:
                    D["btc_" + k_] = np.where(ok, btc[k_].values[j], np.nan)
        else:
            for k_ in ("tr_4h", "tr_1d", "tr_1h", "mom_1h", "mom_4h", "mom_1d", "mom_7d", "atr_rank"):
                if k_ in D:
                    D["btc_" + k_] = D[k_]
    d = pd.DataFrame(D)
    return d.astype({k: "float32" for k in d.columns if k not in ("t",) and d[k].dtype == "float64" and not k.startswith(("prev_", "ema", "pd", "or", "asia", "lon", "ph", "pl", "open4h"))})


def path(sym, tf, where): return os.path.join(lab.CACHE, f"feat_{where}_{tf}_{sym}.parquet")


def load(sym, tf, where="discovery", columns=None) -> pd.DataFrame:
    return pd.read_parquet(path(sym, tf, where), columns=columns)


def _job(j):
    sym, tf, where = j
    btc = load("BTCUSDT", tf, where) if sym != "BTCUSDT" else None
    d = build(sym, tf, where, btc); d.to_parquet(path(sym, tf, where)); return sym, tf, len(d)


if __name__ == "__main__":
    where = sys.argv[1] if len(sys.argv) > 1 else "discovery"
    os.makedirs(lab.CACHE, exist_ok=True)
    syms = sorted(f.split("_")[0] for f in os.listdir(os.path.join(lab.ROOT, where)) if f.endswith("_5m.npz"))
    tfs = sys.argv[2].split(",") if len(sys.argv) > 2 else ["15m", "1h", "4h", "5m"]
    todo = [(s, tf, where) for tf in tfs for s in syms if not os.path.exists(path(s, tf, where))]
    first = [j for j in todo if j[0] == "BTCUSDT"]
    print(lab.pmap(_job, first, 4) if first else "", flush=True)
    rest = [j for j in todo if j[0] != "BTCUSDT"]
    for r in (lab.pmap(_job, rest, 5) if rest else []):
        print(*r, flush=True)
