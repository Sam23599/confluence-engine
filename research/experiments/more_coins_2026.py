"""2026 again, on 30 coins nobody here has looked at: is +0.07 R for the main edition typical, or was it these 27 coins?

Written on 26 December 2026 before the candles were loaded. The exam on 2026 had 27 coins; its range (-0.20 to +0.37 R) is wide. More coins of the same year cannot make
up for more years, because all coins share the same weeks, but they show how much of the number was the choice of coins.

Coins:  the 30 USDT pairs with the largest turnover on Binance in December 2024 that are neither among the 27 nor a stable or gold coin. Pairs that were taken off
        the exchange since then are kept in, up to their last candle.
Rules:  main 2.3 and v2.3 breakouts, 1-hour candles from 1 January 2025 (warm-up), trades from 1 January 2026, 0.14% costs, open trades valued at the last close.
Expected: main between 0 and +0.15 R; breakouts better than pullbacks, as on every other set of new data. For comparison only, nothing is built from it.
    python -m experiments.more_coins_2026"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, requests
import lab, scoreboard, engine_v2 as V
from evaluate import MS

API, H = "https://api.binance.com/api/v3/", 3_600_000; DIR = os.path.join(lab.ROOT, "more-coins"); USED = set(lab.MAJORS + lab.VALID_COINS + scoreboard.LOCKED)
NOT = {"USDC", "FDUSD", "TUSD", "USDP", "DAI", "EUR", "EURI", "AEUR", "BUSD", "USTC", "PAXG", "XAUT", "WBTC", "WBETH", "BNSOL", "USDE", "XUSD", "USD1", "BFUSD", "RLUSD", "USDS"}


def ask(path, **q):
    for k in range(6):
        try:
            r = requests.get(API + path, params=q, timeout=30)
            if r.ok: return r.json()
            if r.status_code == 400: return []
            time.sleep(int(r.headers.get("Retry-After", 5)))
        except requests.RequestException: time.sleep(2 + 2 * k)
    raise SystemExit("Binance does not answer")


def hours(s):
    path = os.path.join(DIR, s + "_1h.npz")
    if not os.path.exists(path):
        out, start = [], MS("2025-01-01")
        while True:
            r = ask("klines", symbol=s, interval="1h", startTime=start, limit=1000); out += r
            if len(r) < 1000: break
            start = r[-1][0] + 1
        a = np.array([x[:5] for x in out], float); a = a[a[:, 0] + H <= time.time() * 1000]; np.savez_compressed(path, t=a[:, 0].astype("int64"), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4])
    return s


def job(j):
    s, name = j; z = np.load(os.path.join(DIR, s + "_1h.npz")); ch = {k: z[k] for k in "tohlc"} | dict(step=H); lo = int(np.searchsorted(ch["t"], MS("2026-01-01")))
    if lo >= len(ch["t"]) - 5: return pd.DataFrame()
    return V.backtest(V.VERSIONS[name], ch, first=max(lab.WARMUP["1h"], lo), keep_open=True).assign(sym=s)


def line(t):
    w = t["size"].to_numpy(); r = w * t.net.to_numpy(); i = np.unique(t.t // lab.WEEK, return_inverse=True)[1]; a, b = np.bincount(i, r), np.bincount(i, w); m = np.random.default_rng(1).multinomial(len(a), np.full(len(a), 1 / len(a)), 4000); q = np.percentile((m @ a) / np.maximum(m @ b, 1e-9), [5, 95])
    return f"{r.sum() / w.sum():+.3f} R [{q[0]:+.2f}, {q[1]:+.2f}] ({len(t)} trades, won {100 * (t.net > 0).mean():.0f}%, sum {r.sum():+.0f})"


if __name__ == "__main__":
    os.makedirs(DIR, exist_ok=True); names = os.path.join(DIR, "coins.txt")
    if not os.path.exists(names):
        pairs = [x["symbol"] for x in ask("exchangeInfo")["symbols"] if x["quoteAsset"] == "USDT" and x["baseAsset"] not in NOT and x["symbol"] not in USED and not x["baseAsset"].endswith(("UP", "DOWN", "BULL", "BEAR"))]
        with ThreadPoolExecutor(8) as ex: vol = dict(zip(pairs, ex.map(lambda s: sum(float(k[7]) for k in ask("klines", symbol=s, interval="1M", startTime=MS("2024-12-01"), endTime=MS("2024-12-31"))), pairs)))
        open(names, "w").write("\n".join(sorted(vol, key=vol.get, reverse=True)[:30]))
    C = open(names).read().split(); print(len(C), "coins:", " ".join(c.removesuffix("USDT") for c in C))
    with ThreadPoolExecutor(6) as ex: list(ex.map(hours, C))
    both, only = (pd.concat([x for x in lab.pmap(job, [(c, n) for c in C], 6) if len(x)], ignore_index=True) for n in ("v2.3", "v2.3 breakouts"))
    print("main 2.3        ", line(both)); print("  breakouts in it", line(both[both.setup == "B"])); print("  pullbacks in it", line(both[both.setup == "P"])); print("breakouts only  ", line(only)); print("  longs", line(both[both.dir == 1]), "\n  shorts", line(both[both.dir == -1]))
    g = both.assign(r=both["size"] * both.net).groupby("sym"); a = (g.r.sum() / g["size"].sum()).sort_values(); print(f"{(a > 0).sum()} of {len(a)} coins above zero; lowest", a.head(3).round(2).to_dict(), "highest", a.tail(3).round(2).to_dict())
