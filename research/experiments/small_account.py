"""How small can the account be? Share of the main edition's signals of 2025 and 2026 that are large enough for CoinDCX.

An exchange takes no order below a minimum value, and quantities only in steps. Shorts risk half as much as longs, so they fall below the minimum first. A signal that
is too small is left out, never rounded up. Uses the stop distances of the last two years, and today's prices, steps and minimums.
What the risk itself does to an account is in risk_simulation.py.      python -m experiments.small_account [account in USDT ...]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd, requests
import lab, engine_v2 as V
from evaluate import MS

COINS = "BTC ETH SOL BNB XRP DOGE".split(); H = 3_600_000
get = lambda url, **q: requests.get(url, params=q, timeout=20).json()


def signals(c):
    b = lab.bars(c + "USDT", "1h", "futures"); return V.backtest(V.VERSIONS["v2.3"], {k: b[k] for k in "tohlc"} | dict(step=H), first=int(np.searchsorted(b["t"], MS("2025-01-01"))), keep_open=True)


if __name__ == "__main__":
    accounts = [float(x) for x in sys.argv[1:]] or [50, 100, 250, 500, 1000]; sig = {c: signals(c) for c in COINS}; rule = {}; print("coin   smallest order now   first stop, 8 in 10 signals")
    for c in COINS:
        i = get("https://api.coindcx.com/exchange/v1/derivatives/futures/data/instrument", pair=f"B-{c}_USDT", margin_currency_short_name="USDT")["instrument"]; px = float(get("https://fapi.binance.com/fapi/v1/ticker/price", symbol=c + "USDT")["price"])
        step, least = float(i["quantity_increment"]) * px, float(i["min_notional"]); rule[c] = step, least; lo, hi = np.percentile(100 * sig[c].riskpct, [10, 90]); print(f"{c:5s}  {np.ceil(least / step - 1e-9) * step:8.2f} USDT        {lo:.1f} to {hi:.1f}% away")
    print("\nshare of the signals that can be traded, longs/shorts\naccount    risk   " + "".join(f"{c:>10s}" for c in COINS))
    for a in accounts:
        for risk in (.1, .3, .5, 1.0):
            row = []
            for c in COINS:
                s, (step, least) = sig[c], rule[c]; ok = np.floor(a * risk / 100 * s["size"] / s.riskpct / step + 1e-9) * step >= least; row.append(f"{100 * ok[s.dir == 1].mean():.0f}/{100 * ok[s.dir == -1].mean():.0f}")
            print(f"{a:6.0f} USDT  {risk:.1f}%  " + "".join(f"{x:>10s}" for x in row))
