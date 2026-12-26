"""5-minute candles from before Binance existed, from Bitfinex's public archive: April 2013 to December 2017.

    python get_before_2018.py          about ten minutes, one request every two seconds

Bitfinex leaves out candles without a trade. They are filled here with the last close, so that 48 candles are always 4 hours.
Stored in data/research/before-2018/, in the same layout as the other candles."""
import os, time
import numpy as np
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "research", "before-2018")
STEP = 300_000
ms = lambda s: int(np.datetime64(s, "ms").astype("int64"))
END = ms("2018-01-01")
COINS = {"BTC": "2013-04-01", "LTC": "2013-05-19", "ETH": "2016-03-09", "ETC": "2016-07-26", "ZEC": "2016-10-29", "XMR": "2016-11-30", "DSH": "2017-03-03"}


def page(sym, start):
    for k in range(8):
        r = requests.get(f"https://api-pub.bitfinex.com/v2/candles/trade:5m:t{sym}USD/hist", params=dict(limit=10_000, sort=1, start=start, end=END - 1), timeout=60)
        time.sleep(2.1)
        if r.ok: return r.json()
        time.sleep(20)
    r.raise_for_status()


def main():
    os.makedirs(OUT, exist_ok=True)
    for sym, first in COINS.items():
        path = os.path.join(OUT, f"{sym}USD_5m.npz")
        if os.path.exists(path): continue
        rows, start = [], ms(first)
        while start < END:
            j = page(sym, start)
            if not j: break
            rows += j; start = j[-1][0] + STEP
        a = np.array(rows, float); a = a[np.argsort(a[:, 0], kind="stable")]; a = a[np.r_[True, np.diff(a[:, 0]) > 0]]        # t o c h l v
        t = np.arange(int(a[0, 0]), int(a[-1, 0]) + STEP, STEP); k = np.searchsorted(a[:, 0], t, side="right") - 1; real = a[k, 0] == t; c = a[k, 2]
        o, h, l = (np.where(real, a[k, j], c) for j in (1, 3, 4)); v = np.where(real, a[k, 5], 0.0)
        np.savez_compressed(path, t=t, o=o, h=np.maximum.reduce([o, h, l, c]), l=np.minimum.reduce([o, h, l, c]), c=c, v=v, qv=v * c, n=np.zeros(len(t)), tb=np.zeros(len(t)))
        print(f"{sym}: {len(t)} candles from {np.datetime64(int(t[0]), 'ms')}, {100 * (1 - real.mean()):.0f}% of them without a trade", flush=True)


if __name__ == "__main__":
    main()
