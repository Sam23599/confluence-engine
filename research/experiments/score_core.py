"""Shared parts of the "score" family: which readings rank trade outcomes, and with what weights.

Decided before the first result was seen
- Exits judged: V1 (v1's own stop, half at 2R, rest at the liquidity target, 96 candles) and WIDE (market entry at the
  next open, stop 3 x the 1-hour ATR, trailing 5 x the 1-hour ATR, no target, no time stop). WIDE uses the 1-hour ATR on
  every chart, so costs in R are the same on 5m, 15m and 1h.
- Readings are signed by trade direction (for a short, "price above its average" counts as negative). Readings that have
  no direction (volatility, volume, trend strength) stay as they are.
- Walk-forward: fit on 2020..Y-1, judge on Y, for Y = 2021..2024. Scaling, choice of readings and bucket limits come from
  the fit years only. Rows whose outcome window touches the judged year are left out of the fit (5 days).
- One ridge strength, fixed: penalty = number of rows on scaled readings. Never tuned.
- Target of the fits: gross R cut to [-2, 6]. Costs are only 0.14% / stop distance, so they are added when judging.
- Compact score: at most 8 readings, picked in the fit years by week-clustered t-value, skipping any that correlate more
  than 0.7 with one already picked, and only if the sign agrees in both halves of the fit years.
Tables built by score_data.py go to a temporary folder (or to $SCORE_TMP); every other script reads them from there.
Planned grid (about 100 variants; 124 were run in the end)
  events 1h: 6 models x 2 exits, top fifth only, then 5 buckets of the compact one; events 15m: 4 models x 2 exits + 5
  every candle 1h: 2-day target, 3 thresholds, neighbours 1 and 3 days, full and compact; 15m the compact one; 5m apply only
  final score: thresholds, stop/trail neighbours, leave one reading out, as a filter on v1 setups and on 120-candle breakouts
"""
import os, sys, tempfile
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import lab, feats

TMP = os.environ.get("SCORE_TMP", os.path.join(tempfile.gettempdir(), "score_tables"))
os.makedirs(TMP, exist_ok=True)
FAM = "score"
DAY = 86_400_000
V1X = lab.Exits()
WIDE = lab.Exits(tp1R=0, tp2R=0, max_bars=0, trailR=0, trail_atr=5.0)
STOP = 3.0
YEARS = (2021, 2022, 2023, 2024)

PTR = ["bias4h", "bias1h", "dbias", "sweep", "zone", "gp", "pd", "macd", "rvgi", "ema", "pvt", "vol", "dpo", "rsi", "bb", "po3", "orb", "kz"]
# reading -> value that means "neutral"; multiplied by the trade direction
ODD = dict(mom_1h=0, mom_4h=0, mom_1d=0, mom_3d=0, mom_7d=0, mom_30d=0, tr_1h=0, tr_4h=0, tr_1d=0, d50_1h=0, d50_4h=0, d50_1d=0,
           slope50_1h=0, slope50_4h=0, slope50_1d=0, macdh_1h=0, macdh_4h=0, macdh_1d=0, rsi_1h=50, rsi_4h=50, rsi_1d=50,
           rngpos_20=.5, rngpos_55=.5, rngpos_1d=.5, rngpos_7d=.5, rngpos_30d=.5, d_ema21=0, d_ema50=0, d_ema200=0,
           slope_ema21=0, slope_ema50=0, slope_ema200=0, rsi14=50, rsi2=50, bbp=0, macd_h=0, body=0,
           btc_mom_1h=0, btc_mom_4h=0, btc_mom_1d=0, btc_mom_7d=0, btc_tr_1h=0, btc_tr_4h=0, btc_tr_1d=0)
EVEN = ["atr_pct", "atr_rank", "atr_fast_slow", "bbw_rank", "adx", "adx_1h", "adx_4h", "adx_1d", "eff", "range_atr", "vol_ratio",
        "vol_ratio_1d", "btc_atr_rank"]
COLS = ["t"] + list(ODD) + EVEN + ["wick_up", "wick_dn", "atr_1h"]


def signed(f: pd.DataFrame, d: np.ndarray) -> pd.DataFrame:
    """Readings seen from the trade's side."""
    X = {k: d * (f[k].to_numpy(float) - z) for k, z in ODD.items() if k in f}
    X["wick"] = d * (f["wick_dn"].to_numpy(float) - f["wick_up"].to_numpy(float))
    X.update({k: f[k].to_numpy(float) for k in EVEN if k in f})
    return pd.DataFrame(X).astype("float32")


def wide_trades(b, i, d, a1h, x=WIDE, stop=STOP):
    """Market entry at the next open, stop and trail measured in 1-hour ATRs."""
    ev = pd.DataFrame(dict(i=i, dir=d, sl=b["c"][i] - d * stop * a1h[i]))
    return lab.simulate(b, ev, x, atr_series=a1h)


def year(t): return pd.to_datetime(np.asarray(t), unit="ms").year.to_numpy()


# --------------------------------------------------------------------------- models
class Scaler:
    """Take off the average of the fit years, divide by the spread, cut at 3. With both sides of a candle in the table the
    average of a direction-signed reading is zero by construction, so no long or short bias can be learned from it."""
    def __init__(self, X):
        self.cols = list(X.columns); V = X.to_numpy(float)
        self.m, self.s = np.nanmean(V, axis=0), np.nanstd(V, axis=0); self.s[~(self.s > 0)] = 1.0

    def __call__(self, X):
        Z = (X[self.cols].to_numpy(float) - self.m) / self.s
        return np.clip(np.where(np.isfinite(Z), Z, 0.0), -3, 3)


def cluster_t(Z, y, wk):
    """t-value of the slope of y on each column of Z, errors clustered by calendar week."""
    Zc, yc = Z - Z.mean(0), y - y.mean()
    sxx = (Zc ** 2).sum(0); b = (Zc * yc[:, None]).sum(0) / np.where(sxx > 0, sxx, np.nan)
    _, inv = np.unique(wk, return_inverse=True)
    S = np.zeros((inv.max() + 1, Z.shape[1]))
    np.add.at(S, inv, Zc * (yc[:, None] - Zc * b))
    return b, b * sxx / np.sqrt((S ** 2).sum(0))


def ridge(Z, y, k=1.0):
    yc = y - y.mean(); n = len(y)
    return np.linalg.solve(Z.T @ Z + k * n * np.eye(Z.shape[1]), Z.T @ yc)


def pick(Z, y, wk, cols, m=8, rho=0.7):
    """At most m readings: strongest first, not repeating each other, same sign in both halves of the fit years."""
    _, t = cluster_t(Z, y, wk)
    h = wk <= np.median(wk)
    s1, s2 = np.sign(cluster_t(Z[h], y[h], wk[h])[0]), np.sign(cluster_t(Z[~h], y[~h], wk[~h])[0])
    C = np.corrcoef(Z.T); out = []
    for k in np.argsort(-np.abs(np.nan_to_num(t))):
        if len(out) == m: break
        if not np.isfinite(t[k]) or s1[k] != s2[k]: continue
        if all(abs(C[k, j]) <= rho for j in out): out.append(k)
    return out, t


def folds(t, years=YEARS, gap=5):
    y = year(t)
    for Y in years:
        cut = pd.Timestamp(f"{Y}-01-01", tz="UTC").value // 10 ** 6
        yield Y, (t >= lab.START) & (t < cut - gap * DAY), y == Y


def ic(s, y):
    return float(pd.Series(s).rank().corr(pd.Series(y).rank()))


def view(d, p):
    """The trades of table d under exit p ("v" or "w"), in the layout lab.summary expects. Same cost filter as v1."""
    r = d[["sym", "tf", "i", "t", "dir"]].copy()
    for k in ("gross", "net", "riskpct", "filled", "why", "exit_i", "hold_h"):
        r[k] = d[f"{p}_{k}"]
    return r[lab.COST / r["riskpct"] <= 0.35]
