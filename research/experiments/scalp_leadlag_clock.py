"""Scalping ideas on 5m candles: (1) do other coins lag a sharp Bitcoin candle, (2) is there a drift by hour of day.
Prints the average move in basis points (0.01%) after the signal; a round trip costs about 14. Discovery data only."""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab

btc = lab.bars("BTCUSDT", "5m"); ab = lab.atr(btc["h"], btc["l"], btc["c"])
rows, clock = [], []
for sym in lab.MAJORS:
    b = lab.bars(sym, "5m"); c = b["c"]; n = len(c)
    a = lab.atr(b["h"], b["l"], c)
    fwd = {k: np.concatenate([c[k:] / b["o"][1:n - k + 1] - 1, np.full(k, np.nan)])[:n] * 1e4 for k in (1, 3, 12, 48)}   # from the next open
    if sym != "BTCUSDT":
        j = np.searchsorted(btc["t"], b["t"]); j = np.clip(j, 1, len(btc["t"]) - 1); ok = (btc["t"][j] == b["t"]) & (b["t"] >= lab.START)
        z = (btc["c"][j] - btc["c"][j - 1]) / ab[j - 1]                      # Bitcoin's candle in its own ATRs
        own = np.concatenate([[0], np.diff(c)]) / lab.shift(a, 1)
        for lo, hi in ((2, 3), (3, 5), (5, 99)):
            for nm, lag in (("lagged", np.sign(z) * own < 0.5 * np.abs(z)), ("moved too", np.sign(z) * own >= 0.5 * np.abs(z))):
                m = ok & (np.abs(z) >= lo) & (np.abs(z) < hi) & lag
                for k in fwd:
                    x = np.sign(z[m]) * fwd[k][m]; rows.append((sym, f"BTC {lo}-{hi} ATR", nm, k * 5, np.nansum(x), np.isfinite(x).sum(), np.nansum(x ** 2)))
    T = pd.to_datetime(b["t"] + 300_000, unit="ms", utc=True); hourly = (b["t"] >= lab.START) & (T.minute == 0)
    clock.append(pd.DataFrame(dict(sym=sym, h=T.hour[hourly], y=T.year[hourly], r=fwd[12][hourly])))
d = pd.DataFrame(rows, columns=["sym", "btc", "alt", "min", "s", "n", "s2"]).groupby(["btc", "alt", "min"])[["s", "n", "s2"]].sum()
d["bp"] = d.s / d.n; d["t"] = d.bp / np.sqrt((d.s2 / d.n - d.bp ** 2) / d.n)
print("Average move of the coin in Bitcoin's direction (bp), by minutes after the signal"); print(d.reset_index().pivot_table(index=["btc", "alt"], columns="min", values=["bp", "t", "n"]).round(1).to_string())
c = pd.concat(clock); g = c.groupby("h").r.agg(["mean", "std", "size"]); g["t"] = g["mean"] / (g["std"] / np.sqrt(g["size"] / 4))    # /4: coins move together
yr = c.pivot_table(index="h", columns="y", values="r", aggfunc="mean")
print("\nNext-hour move by hour of day, UTC (bp)"); print(pd.concat([g[["mean", "t"]], yr], axis=1).round(1).to_string())
