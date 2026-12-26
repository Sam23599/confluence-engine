"""Funding on perpetual futures: what the versions would really have paid or received while holding trades.

    python funding.py get                     download the 8-hourly funding rates of the ten majors (Binance futures)
    python funding.py v2.1 [discovery]        add funding to each trade of a version and show the difference
"""
import os, sys, time
import numpy as np
import pandas as pd
import requests
import lab
from evaluate import PARTS
import engine_v2 as V

DIR = os.path.join(lab.ROOT, "funding")


def get():
    os.makedirs(DIR, exist_ok=True)
    for s in lab.MAJORS:
        rows, t = [], 1_568_000_000_000
        while True:
            r = requests.get("https://fapi.binance.com/fapi/v1/fundingRate", params=dict(symbol=s, startTime=t, limit=1000), timeout=30).json()
            rows += [(int(x["fundingTime"]), float(x["fundingRate"])) for x in r]
            if len(r) < 1000: break
            t = rows[-1][0] + 1; time.sleep(.3)
        a = np.array(rows); a = a[a[:, 0] < lab.STEP["1d"] * 20454]                    # up to the end of 2025 (2026 stays locked)
        np.savez(os.path.join(DIR, f"{s}.npz"), t=a[:, 0].astype("int64"), r=a[:, 1])
        print(s, len(a), str(np.datetime64(int(a[0, 0]), "ms"))[:10], f"average {100 * a[:, 1].mean():.4f}% per 8h")


def paid(sym, t):
    """Funding of each trade in R: longs pay a positive rate, shorts receive it."""
    z = np.load(os.path.join(DIR, f"{sym}.npz")); c = np.r_[0, np.cumsum(z["r"])]
    k = lambda x: np.searchsorted(z["t"], x)
    return -(c[k(t.t_out.to_numpy())] - c[k(t.t_in.to_numpy())]) * t.dir.to_numpy() / t.riskpct.to_numpy()


if __name__ == "__main__":
    if sys.argv[1] == "get":
        get(); raise SystemExit
    v = V.VERSIONS[sys.argv[1]]; where, coins, lo, hi = PARTS[sys.argv[2] if len(sys.argv) > 2 else "discovery"]
    out = []
    for s in [c for c in coins if c in lab.MAJORS]:
        b = lab.bars(s, v.chart, where); ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"])
        t = V.backtest(v, ch, first=max(lab.WARMUP[v.chart], int(np.searchsorted(b["t"], max(lo, lab.START))))); t = t[t.t < hi]
        out.append(t.assign(sym=s, fund=paid(s, t)))
    d = pd.concat(out); d["year"] = pd.to_datetime(d.t, unit="ms").dt.year
    print(f"{v.name}: {len(d)} trades, net {d.net.mean():+.3f} R, funding {d.fund.mean():+.3f} R per trade -> {(d.net + d.fund).mean():+.3f} R")
    print(d.groupby("dir")[["net", "fund"]].mean().round(3).to_string()); print(d.groupby("year")[["net", "fund"]].mean().round(3).T.to_string())
