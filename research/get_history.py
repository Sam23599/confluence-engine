"""Download 5-minute history for the research split and store it in three separate places.

    python get_history.py            fetch whatever is missing

data/research/open/      what experiments may read: majors and validation coins, up to 2025-12-31
data/research/lockbox/   never read until the final check: every coin from 2026-01-01, and the whole history of the
                         coins in LOCKED_COINS, which this project had never loaded before

Columns kept: open time (ms), open, high, low, close, volume, quote volume, trade count, taker-buy volume.
"""
from __future__ import annotations
import os, sys, time, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "data", "research")
OPEN, LOCK = os.path.join(ROOT, "open"), os.path.join(ROOT, "lockbox")
BASE = "https://api.binance.com/api/v3/klines"
STEP = 300_000
MAJORS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT", "ADAUSDT", "LINKUSDT", "LTCUSDT", "AVAXUSDT"]
VALID_COINS = ["TRXUSDT", "NEARUSDT", "SUIUSDT", "UNIUSDT", "ZECUSDT", "BCHUSDT", "DOTUSDT"]
LOCKED_COINS = ["SHIBUSDT", "PEPEUSDT", "APTUSDT", "ARBUSDT", "ATOMUSDT", "ETCUSDT", "XLMUSDT", "AAVEUSDT", "HBARUSDT", "FILUSDT"]
GOLD = ["PAXGUSDT"]
ms = lambda s: int(np.datetime64(s, "ms").astype("int64"))
START, CUT = ms("2018-01-01"), ms("2026-01-01")

_lock, _next = threading.Lock(), [0.0]
RATE = 16.0        # requests per second over all threads (weight 2 each; the limit is 6000 weight a minute)
_sess = threading.local()


def call(sym, start, end):
    s = getattr(_sess, "s", None) or requests.Session()
    _sess.s = s
    for attempt in range(8):
        with _lock:
            t = max(time.time(), _next[0]); _next[0] = t + 1.0 / RATE
        time.sleep(max(0.0, t - time.time()))
        try:
            r = s.get(BASE, params=dict(symbol=sym, interval="5m", startTime=start, endTime=end, limit=1000), timeout=30)
            if r.status_code in (418, 429):
                time.sleep(int(r.headers.get("Retry-After", 30))); continue
            r.raise_for_status()
            return r.json()
        except Exception:
            if attempt == 7: raise
            time.sleep(1 + 2 * attempt)


def span(sym, lo, hi):
    """All closed 5m candles with lo <= open time < hi."""
    first = call(sym, lo, hi - 1)
    if not first:
        return np.empty((0, 9))
    lo = first[0][0]
    starts = list(range(lo, hi, STEP * 1000))
    with ThreadPoolExecutor(6) as ex:
        parts = list(ex.map(lambda a: call(sym, a, min(a + STEP * 1000, hi) - 1), starts))
    rows = [[float(b[k]) for k in (0, 1, 2, 3, 4, 5, 7, 8, 9)] for p in parts for b in p]
    a = np.array(rows)
    a = a[np.argsort(a[:, 0])]
    return a[np.concatenate([[True], np.diff(a[:, 0]) > 0])]


def save(path, a):
    np.savez_compressed(path, t=a[:, 0].astype("int64"), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4], v=a[:, 5],
                        qv=a[:, 6], n=a[:, 7], tb=a[:, 8])


def main():
    os.makedirs(OPEN, exist_ok=True); os.makedirs(LOCK, exist_ok=True)
    now = int(time.time() * 1000) // STEP * STEP
    jobs = []
    for s in MAJORS + VALID_COINS + GOLD:
        jobs += [(OPEN, s, START, CUT), (LOCK, s, CUT, now)]
    for s in LOCKED_COINS:
        jobs.append((LOCK, s, START, now))
    for d, s, lo, hi in jobs:
        path = os.path.join(d, f"{s}_5m.npz")
        if os.path.exists(path):
            continue
        t0 = time.time()
        a = span(s, lo, hi)
        save(path, a)
        gaps = int((np.diff(a[:, 0]) > STEP).sum())
        f = lambda x: str(np.datetime64(int(x), "ms"))[:16]
        print(f"{os.path.basename(d):8s} {s:9s} {len(a):7d} bars {f(a[0, 0])} -> {f(a[-1, 0])} gaps={gaps} {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
