"""Readings and outcomes for the "how much edge is there at all" study.

matrix(sym, tf) gives one row per candle with scale-free readings known at that candle's close. They come in two kinds:
  directional - change sign when the chart is turned upside down (momentum, distance to an average, ...)
  neutral     - do not (volatility, volume, hour, trend strength)
Turning the chart upside down lets a model learn long and short together, so it cannot just learn "crypto went up".
Outcome = move over the next 4 hours, 1 day or 3 days divided by (ATR x square root of the number of candles).
"""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import pandas as pd
import lab, feats

TMP = os.environ.get("CEILING_TMP", tempfile.gettempdir())
HOUR = 3_600_000
HORIZONS = {"4h": 4 * HOUR, "1d": 24 * HOUR, "3d": 72 * HOUR}
STRIDE = {"1h": 5, "15m": 7}                               # training rows: every 5th / 7th candle, so every hour of the day is covered

PLAIN = ["mom_1h", "mom_4h", "mom_1d", "mom_3d", "mom_7d", "mom_30d", "d_ema21", "d_ema50", "d_ema200", "slope_ema21",
         "slope_ema50", "slope_ema200", "bbp", "macd_h", "body", "tr_1h", "tr_4h", "tr_1d", "d50_1h", "d50_4h", "d50_1d",
         "slope50_1h", "slope50_4h", "slope50_1d", "macdh_1h", "macdh_4h", "macdh_1d", "bias4", "bias1", "dbias",
         "btc_tr_1h", "btc_tr_4h", "btc_tr_1d", "btc_mom_1h", "btc_mom_4h", "btc_mom_1d", "btc_mom_7d"]
AROUND50 = ["rsi14", "rsi2", "rsi_1h", "rsi_4h", "rsi_1d"]
RANGEPOS = ["rngpos_20", "rngpos_55", "rngpos_1d", "rngpos_7d", "rngpos_30d"]
LEVELS = [("pd", "pdh", "pdl"), ("asia", "asiah", "asial"), ("lon", "lonh", "lonl"), ("sw1h", "ph1h", "pl1h"), ("sw15", "ph15", "pl15")]
NEUTRAL = ["atr_pct", "atr_rank", "atr_fast_slow", "bbw_rank", "adx", "eff", "range_atr", "vol_ratio", "vol_ratio_1d",
           "adx_1h", "adx_4h", "adx_1d", "btc_atr_rank", "hour_utc", "dow"]
NAMES = (PLAIN + AROUND50 + RANGEPOS + ["wick", "d_open4h", "rs_4h", "rs_1d", "rs_7d"] + ["mid_" + k for k, _, _ in LEVELS]
         + NEUTRAL + ["width_" + k for k, _, _ in LEVELS])
N_DIR = len(NAMES) - len(NEUTRAL) - len(LEVELS)
FLIP = np.array([-1.0] * N_DIR + [1.0] * (len(NAMES) - N_DIR), "float32")     # multiply a row by this = same chart upside down


def matrix(sym, tf):
    cols = (["t", "atr"] + PLAIN + AROUND50 + RANGEPOS + NEUTRAL + ["wick_up", "wick_dn", "open4h"]
            + [x for _, a, b in LEVELS for x in (a, b)])
    d = feats.load(sym, tf, columns=list(dict.fromkeys(cols)))
    b = lab.bars(sym, tf)
    c, a = b["c"], d["atr"].to_numpy(float)
    X = np.empty((len(d), len(NAMES)), "float32")
    get = lambda k: d[k].to_numpy(float)
    for j, k in enumerate(NAMES):
        if k in AROUND50:
            x = (get(k) - 50) / 50
        elif k in RANGEPOS:
            x = 2 * get(k) - 1
        elif k == "wick":
            x = get("wick_dn") - get("wick_up")
        elif k == "d_open4h":
            x = np.clip((c - get("open4h")) / a, -10, 10)
        elif k.startswith("rs_"):
            x = get("mom_" + k[3:]) - get("btc_mom_" + k[3:])
        elif k.startswith("mid_"):
            _, hi, lo = next(q for q in LEVELS if q[0] == k[4:])
            x = np.clip((c - (get(hi) + get(lo)) / 2) / a, -30, 30)
        elif k.startswith("width_"):
            _, hi, lo = next(q for q in LEVELS if q[0] == k[6:])
            x = np.clip((get(hi) - get(lo)) / a, 0, 60)
        else:
            x = get(k)
        X[:, j] = np.where(np.isfinite(x), x, np.nan)
    return b, a, X


def outcomes(b, a):
    """Normalised forward moves, one column per horizon, NaN where the outcome is not known yet. Clipped at 6."""
    c, out = b["c"], np.full((len(b["c"]), len(HORIZONS)), np.nan, "float32")
    for j, ms in enumerate(HORIZONS.values()):
        p = ms // b["step"]
        out[:-p, j] = np.clip((c[p:] - c[:-p]) / (a[:-p] * np.sqrt(p)), -6, 6)
    return out


def year_start(y): return int(pd.Timestamp(f"{y}-01-01", tz="UTC").timestamp() * 1000)


def rank_corr(p, y, t, block=lab.WEEK):
    """Rank correlation with an error that treats each calendar week as one observation."""
    k = np.isfinite(p) & np.isfinite(y)
    p, y, t = p[k], y[k], t[k]
    if len(p) < 200:
        return np.nan, np.nan
    z = lambda x: (lambda r: (r - r.mean()) / r.std())(pd.Series(x).rank().to_numpy())
    q = z(p) * z(y); ic = q.mean()
    _, inv = np.unique(t // block, return_inverse=True)
    e = np.bincount(inv, q - ic)
    return ic, ic / (np.sqrt((e ** 2).sum()) / len(q))
