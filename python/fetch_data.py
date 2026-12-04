"""Download historical OHLCV candles from Binance's public market-data API (no API key needed).

Usage:  python fetch_data.py BTCUSDT 15m 2022-01-01
Writes: ../data/<SYMBOL>_<INTERVAL>.csv   (columns: time[UTC ms], open, high, low, close, volume)
"""
import sys, time, os, datetime as dt
import requests
import pandas as pd

BASE = "https://api.binance.com/api/v3/klines"
STEP_MS = {"1m": 60_000, "5m": 300_000, "15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}


def fetch(symbol: str, interval: str, start: str, end: str | None = None) -> pd.DataFrame:
    start_ms = int(dt.datetime.fromisoformat(start).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    end_ms = int(time.time() * 1000) if end is None else int(
        dt.datetime.fromisoformat(end).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    rows, cur = [], start_ms
    while cur < end_ms:
        r = requests.get(BASE, params=dict(symbol=symbol, interval=interval, startTime=cur, limit=1000), timeout=30)
        r.raise_for_status()
        batch = r.json()
        if not batch:
            break
        rows += batch
        cur = batch[-1][0] + STEP_MS[interval]
        time.sleep(0.05)
    df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume", "ct", "qv", "n", "tb", "tq", "ig"])
    df = df[["time", "open", "high", "low", "close", "volume"]].astype(
        {"time": "int64", "open": float, "high": float, "low": float, "close": float, "volume": float})
    # drop the still-forming last candle
    df = df[df["time"] + STEP_MS[interval] <= end_ms].drop_duplicates("time").reset_index(drop=True)
    return df


if __name__ == "__main__":
    sym, itv, start = sys.argv[1], sys.argv[2], sys.argv[3]
    out = os.path.join(os.path.dirname(__file__), "..", "data", f"{sym}_{itv}.csv")
    d = fetch(sym, itv, start)
    d.to_csv(out, index=False)
    print(sym, itv, len(d), pd.to_datetime(d.time.iloc[0], unit="ms"), "->", pd.to_datetime(d.time.iloc[-1], unit="ms"))
