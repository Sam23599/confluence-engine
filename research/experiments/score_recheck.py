"""Independent check of the trend score: rebuilt in plain pandas from 5-minute candles, no shared indicator code, and traded as
a simple position (always long after +30, short after -30) in percent of price, no stop.   python score_recheck.py
Each reading is stamped with the time its candle CLOSED and looked up with merge_asof, so nothing can arrive early.
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab


def candles(sym):
    z = np.load(os.path.join(lab.ROOT, "discovery", f"{sym}_5m.npz"))
    return pd.DataFrame({k: z[k] for k in "ohlc"}, index=pd.to_datetime(z["t"], unit="ms"))


def ohlc(d, rule):
    x = d.resample(rule, label="right", closed="left").agg(dict(o="first", h="max", l="min", c="last")).dropna()      # stamped with the CLOSE time
    pc = x.c.shift(); tr = pd.concat([x.h - x.l, (x.h - pc).abs(), (x.l - pc).abs()], axis=1).max(axis=1)
    x["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean(); return x


def ema(s, n): return s.ewm(span=n, adjust=False).mean()
def macd(x): m = ema(x.c, 12) - ema(x.c, 26); return ((m - ema(m, 9)) / x.atr / 0.5).clip(-1, 1)


def rsi(c):
    d = c.diff(); u, w = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    return 100 - 100 / (1 + u / w)


def score(sym, btc1):
    d = candles(sym); h1, h4, d1 = ohlc(d, "1h"), ohlc(d, "4h"), ohlc(d, "1D"); X = pd.DataFrame(index=h1.index)
    look = lambda s: pd.merge_asof(pd.DataFrame(index=h1.index), s.rename("v").to_frame(), left_index=True, right_index=True)["v"]
    X["move4h"] = ((h1.c - h1.c.shift(4)) / (4 * h1.atr)).clip(-1, 1)
    X["macd4h"], X["macd1d"], X["rsi4h"] = look(macd(h4)), look(macd(d1)), look(((rsi(h4.c) - 50) / 25).clip(-1, 1))
    X["btc1d"] = ((btc1.c - btc1.c.shift(24)) / (2 * np.sqrt(24) * btc1.atr)).clip(-1, 1).reindex(X.index)
    e20, e50, e200 = ema(btc1.c, 20), ema(btc1.c, 50), ema(btc1.c, 200)
    X["btctr"] = ((np.sign(btc1.c - e50) + np.sign(e20 - e50) + np.sign(btc1.c - e200)) / 3).reindex(X.index)
    for nm, n in (("pos1d", 24), ("pos30d", 720)):
        hh, ll = h1.h.rolling(n).max(), h1.l.rolling(n).min(); X[nm] = 2 * (h1.c - ll) / (hh - ll) - 1
    return 100 * X.fillna(0).mean(axis=1), h1


if __name__ == "__main__":
    from score_final import hourly, score as score0
    btc1 = ohlc(candles("BTCUSDT"), "1h"); P, Q, W = {}, {}, {}; better = 0
    for sym in lab.MAJORS:
        s, h1 = score(sym, btc1); D = hourly(sym); s0 = pd.Series(score0(D), index=pd.to_datetime(D["t"], unit="ms") + pd.Timedelta("1h"))
        gap = (s - s0.reindex(s.index)).abs().iloc[2000:].max()
        pos = pd.Series(np.where(s >= 30, 1.0, np.where(s <= -30, -1.0, np.nan)), index=s.index).ffill().fillna(0)
        nxt = h1.o.shift(-1); ret = nxt.shift(-1) / nxt - 1                                    # next open to the open after it
        r = (pos * ret - pos.diff().abs().fillna(0) * lab.COST / 2)[lambda x: x.index >= "2020-01-01"].iloc[1008 if sym in ("SOLUSDT", "AVAXUSDT") else 0:].dropna()
        hold = ret.reindex(r.index); P[sym] = r; y = 24 * 365.25; q = pos.reindex(r.index); ratio = lambda x: x.mean() / x.std() * np.sqrt(y); fall = lambda x: 1 - ((1 + x).cumprod() / (1 + x).cumprod().cummax()).min()
        lp = pos.clip(lower=0); lf = (lp * ret - lp.diff().abs().fillna(0) * lab.COST / 2).reindex(r.index); Q[sym], W[sym] = lf, hold; better += ratio(lf) > ratio(hold)
        eq = (1 + r).cumprod(); print(f"{sym:9s} scores differ by at most {gap:.4f} | mean a year {r.mean() * y:+.0%}, volatility {r.std() * np.sqrt(y):.0%}, ratio {r.mean() / r.std() * np.sqrt(y):.2f}, worst fall {1 - (eq / eq.cummax()).min():.0%} | "
              f"just holding {hold.mean() * y:+.0%}, ratio {hold.mean() / hold.std() * np.sqrt(y):.2f} | while long {hold[q > 0].mean() * y:+.0%}, while short {hold[q < 0].mean() * y:+.0%} a year (price, not profit) | flips {int((q.diff().abs() > 0).sum() / (len(q) / y))}/yr"
              f" | LONG OR OUT: mean {lf.mean() * y:+.0%}, ratio {ratio(lf):.2f}, worst fall {fall(lf):.0%} (holding {fall(hold):.0%})")
    A = pd.DataFrame(P); a = A.mean(axis=1); y = 24 * 365.25
    print(f"ten coins, equal money: mean {a.mean() * y:+.0%}, volatility {a.std() * np.sqrt(y):.0%}, ratio {a.mean() / a.std() * np.sqrt(y):.2f};  by year", {int(k): round(float(v), 2) for k, v in (a.groupby(a.index.year).mean() / a.groupby(a.index.year).std() * np.sqrt(y)).items()})
    for nm, Z in (("long or out", Q), ("just holding", W)):
        z = pd.DataFrame(Z).mean(axis=1); print(f"ten coins, equal money, {nm}: mean {z.mean() * y:+.0%}, volatility {z.std() * np.sqrt(y):.0%}, ratio {z.mean() / z.std() * np.sqrt(y):.2f}, worst fall {1 - ((1 + z).cumprod() / (1 + z).cumprod().cummax()).min():.0%};  by year",
              {int(k): round(float(v), 2) for k, v in (z.groupby(z.index.year).mean() / z.groupby(z.index.year).std() * np.sqrt(y)).items()})
    print("long or out beats holding (return per unit of volatility) on", better, "of 10 coins")
