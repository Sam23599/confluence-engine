"""The two surviving rules written a second time from the raw 5m candles in plain pandas, without the shared modules, to catch mistakes.
Numbers to match (intraday_final.py, 5m): weekend dip 1081 trades +0.162 R, evening buy 2297 trades +0.103 R. Takes a few seconds."""
import os
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "research", "discovery")
COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT", "ADAUSDT", "LINKUSDT", "LTCUSDT", "AVAXUSDT"]


def atr(d, n=14):
    pc = d.c.shift(1); tr = pd.concat([d.h - d.l, (d.h - pc).abs(), (d.l - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def coin(sym):
    z = np.load(os.path.join(ROOT, f"{sym}_5m.npz")); d = pd.DataFrame({k: z[k] for k in "tohlc"}); d.index = pd.to_datetime(d.t, unit="ms", utc=True)
    ag = dict(o="first", h="max", l="min", c="last"); day, hour = d.resample("1D").agg(ag).dropna(), d.resample("1h").agg(ag).dropna()
    e = lambda s, n: s.ewm(span=n, adjust=False).mean()
    up = ((day.c > e(day.c, 50)) & (day.c > e(day.c, 200)) & (e(day.c, 20) > e(day.c, 50))).astype(float); up.iloc[:200] = np.nan
    D, T = (x.shift(1).reindex(d.index.floor("1D")).to_numpy() for x in (atr(day), up))          # yesterday's finished day
    U = atr(hour).shift(1).reindex(d.index.floor("1h")).to_numpy()                                 # the hour before the current one
    start = day.o.reindex(d.index.floor("1D")).to_numpy()
    o, l, c, t = d.o.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.t.to_numpy(); n = len(c); close = d.index + pd.Timedelta("5min"); wd = np.asarray(d.index.day_of_week)
    ok = (t >= pd.Timestamp("2020-01-01", tz="UTC").timestamp() * 1000) & (np.arange(n) >= 12096) & np.isfinite(T) & np.isfinite(U) & np.isfinite(D)
    ago = np.concatenate([np.full(48, np.nan), c[:-48]])
    rules = {"weekend dip": (ok & (wd >= 5) & (T == 1) & (c - ago <= -.5 * D), 1.5),
             "evening buy": (ok & (wd < 5) & np.asarray((close.hour == 21) & (close.minute == 0)) & (c - start >= .5 * D), 2.0)}
    out = []
    for nm, (sig, mult) in rules.items():
        free = -1
        for i in np.flatnonzero(sig):
            if i < free or i + 1 >= n: continue
            R = mult * U[i]; stop = c[i] - R; buy, sell = o[i + 1], None
            if buy <= stop: free = i + 1; continue
            for j in range(i + 1, min(i + 50, n)):
                if l[j] <= stop: sell = min(o[j], stop) if j > i + 1 else stop; break
                if j == i + 49: sell = c[j]; break
            if sell is None: continue
            free = j; out.append((sym, nm, (sell - buy) / R - .0014 * buy / R))
    return out


if __name__ == "__main__":
    r = pd.DataFrame([x for s in COINS for x in coin(s)], columns=["sym", "rule", "net"])
    print(r.groupby("rule").net.agg(["size", "mean"]).round(4).to_string())
