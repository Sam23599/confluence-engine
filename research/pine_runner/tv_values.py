"""Do the averages and ATRs of the engine agree with TradingView's own? Reads both now, for eight coins, running candle included.

    python tv_values.py             futures (.P)
    python tv_values.py --spot

TradingView's public screener gives EMA 20, 50, 200 and ATR 14 on 1h, 4h and daily candles. Both scripts are built from these numbers. The price moves
between the two requests, so gaps of a few hundredths of a percent are normal; the ATR is hardly touched by that and should agree exactly."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "python"))
import numpy as np
import requests
import engine_v2 as V

SPOT = "--spot" in sys.argv
COINS = "BTC ETH SOL XRP BNB DOGE ADA LINK".split()
FRAMES = {"1h": "|60", "4h": "|240", "1d": ""}
NAMES = ("close", "EMA20", "EMA50", "EMA200", "ATR")

if __name__ == "__main__":
    cols = [n + s for s in FRAMES.values() for n in NAMES]
    r = requests.post("https://scanner.tradingview.com/crypto/scan", timeout=20,
                      json=dict(symbols=dict(tickers=[f"BINANCE:{c}USDT" + ("" if SPOT else ".P") for c in COINS], query=dict(types=[])), columns=cols)); r.raise_for_status()
    theirs = {x["s"].split(":")[1].split("USDT")[0]: dict(zip(cols, x["d"])) for x in r.json()["data"]}
    url, gap = "https://api.binance.com/api/v3/klines" if SPOT else "https://fapi.binance.com/fapi/v1/klines", {}
    for c in COINS:
        for tf, s in FRAMES.items():
            k = np.array(requests.get(url, params=dict(symbol=c + "USDT", interval=tf, limit=1000), timeout=20).json())[:, :5].astype(float); close = k[:, 4]
            ours = dict(close=close[-1], ATR=V.atr(dict(h=k[:, 2], l=k[:, 3], c=close))[-1], **{f"EMA{n}": V.ema(close, n)[-1] for n in (20, 50, 200)})
            for n in NAMES: gap.setdefault((tf, n), []).append((100 * abs(ours[n] / theirs[c][n + s] - 1), c, ours[n], theirs[c][n + s]))
    print("| Candles | Value | Median gap | Largest gap | Coin | Engine | TradingView |\n" + "| --- " * 7 + "|")
    for (tf, n), g in gap.items():
        d, c, a, b = max(g); print(f"| {tf} | {n} | {np.median([x[0] for x in g]):.4f}% | {d:.4f}% | {c} | {a:.6g} | {b:.6g} |")
