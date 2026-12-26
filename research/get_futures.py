"""5-minute candles of the ten majors' USDT perpetual futures up to the end of 2025 (up to 24 December 2026 once open_lockbox.py has been run), to
check that rules found on spot prices also hold on the prices futures traders get. Writes data/research/futures/.   python get_futures.py"""
import os, time
import numpy as np
import requests
import lab

OUT = os.path.join(lab.ROOT, "futures"); STEP = 300_000
OPENED = os.path.isdir(os.path.join(lab.ROOT, "all"))                                  # written by open_lockbox.py; until then 2026 stays locked
LO, HI = int(np.datetime64("2019-09-01", "ms").astype("int64")), int(np.datetime64("2026-12-25" if OPENED else "2026-01-01", "ms").astype("int64"))

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); s = requests.Session()
    for sym in lab.MAJORS:
        path = os.path.join(OUT, f"{sym}_5m.npz"); old = np.load(path) if os.path.exists(path) else None
        if old is not None and int(old["t"][-1]) + STEP >= HI: continue
        rows, t = [], LO if old is None else int(old["t"][-1]) + STEP
        while t < HI:
            for k in range(8):
                try:
                    r = s.get("https://fapi.binance.com/fapi/v1/klines", params=dict(symbol=sym, interval="5m", startTime=t, endTime=HI - 1, limit=1500), timeout=30)
                    if r.status_code in (418, 429): time.sleep(int(r.headers.get("Retry-After", 60))); continue
                    r.raise_for_status(); break
                except requests.RequestException: time.sleep(3 + 3 * k)
            b = r.json()
            if not b: break
            rows += [[float(x[k]) for k in (0, 1, 2, 3, 4, 5, 7, 8, 9)] for x in b]; t = b[-1][0] + STEP; time.sleep(.27)
        a = np.array(rows)
        if old is not None: a = np.vstack([np.column_stack([old[k] for k in ("t", "o", "h", "l", "c", "v", "qv", "n", "tb")]).astype(float), a])
        np.savez(path, t=a[:, 0].astype("int64"), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4], v=a[:, 5], qv=a[:, 6], n=a[:, 7], tb=a[:, 8])
        print(sym, len(a), np.datetime64(int(a[0, 0]), "ms"), "->", np.datetime64(int(a[-1, 0]), "ms"), flush=True)
