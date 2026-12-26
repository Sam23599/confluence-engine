"""Two gauges from outside Binance, up to the end of 2025:
Coinbase Exchange 5-minute candles in US dollars, and DVOL, Deribit's index of implied volatility (hourly), for BTC and ETH.

    python get_outside.py                   everything that is missing (safe to stop and start again)
    python get_outside.py BTC-USD dvol      only these
    python get_outside.py report            what is stored (no download)

Writes data/research/outside/
    cb_<PRODUCT>.npz    t (open time, ms), o h l c, v (volume in coins). Only candles with trades exist, the others are simply missing.
                        `asked` = blocks of 300 candles that were asked for, `days` = UTC days on which the product traded.
    dvol_<COIN>.npz     t (open time, ms), o h l c of the index in % a year.
A candle that opens at t is finished, and so known, at t + 5 minutes (DVOL: t + 1 hour).

Hard cap: no request may reach beyond 2025-12-31 23:59 UTC, it is checked before a request is sent, and an answer with a later candle is an error.
Coinbase ignores start and end when one of them is missing and then sends the newest candles, so both are always sent.
Public data, no key. Coinbase allows 10 requests a second; this stays at 8."""
from __future__ import annotations
import os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import requests
import lab

OUT = os.path.join(lab.ROOT, "outside")
END = int(np.datetime64("2026-01-01", "ms").astype("int64"))          # first moment that is not allowed
START = int(np.datetime64("2019-12-01", "ms").astype("int64"))        # one month of run-up before the bench starts
SPLIT = int(np.datetime64("2025-01-01", "ms").astype("int64"))        # discovery years are fetched first
STEP, DAY, HOUR = 300_000, 86_400_000, 3_600_000
BLOCK = 300 * STEP
MAJORS = ["BTC-USD", "ETH-USD", "LTC-USD", "LINK-USD", "XRP-USD", "SOL-USD", "DOGE-USD", "ADA-USD", "AVAX-USD"]
OTHERS = ["UNI-USD", "BCH-USD", "ZEC-USD", "DOT-USD", "NEAR-USD", "SUI-USD"]
RATE, THREADS = 8.0, 12
_lock, _next, _local = threading.Lock(), [0.0], threading.local()
iso = lambda ms: str(np.datetime64(int(ms), "s" if ms < 1e11 else "ms"))[:19] + "Z"


def wait() -> None:
    """At most RATE requests a second over all threads."""
    with _lock:
        now = time.monotonic(); at = max(now, _next[0]); _next[0] = at + 1 / RATE
    if at > now: time.sleep(at - now)


def ask(url: str, params: dict):
    s = _local.s = getattr(_local, "s", None) or requests.Session()
    for k in range(10):
        wait()
        try:
            r = s.get(url, params=params, timeout=30)
            if r.status_code == 429: time.sleep(2 + 2 * k); continue
            if r.status_code == 404: return None
            r.raise_for_status(); return r.json()
        except (requests.RequestException, ValueError):
            if k == 9: raise
            time.sleep(1 + 2 * k)
    raise RuntimeError(f"no answer from {url} {params}")


def candles(product: str, lo: int, hi: int, step: int = STEP) -> np.ndarray:
    """Candles that open from lo to hi (both included, ms), oldest first."""
    if not (lo <= hi and hi + step <= END): raise ValueError(f"{product}: {iso(lo)} to {iso(hi)} is not allowed")
    if (hi - lo) // step >= 300: raise ValueError("more than 300 candles")
    x = ask(f"https://api.exchange.coinbase.com/products/{product}/candles", dict(granularity=step // 1000, start=iso(lo), end=iso(hi)))
    if not x: return np.empty((0, 6))
    a = np.array(x, float); a[:, 0] *= 1000
    if a[:, 0].min() < lo or a[:, 0].max() > hi: raise ValueError(f"{product}: the answer does not fit the question {iso(lo)} to {iso(hi)}")
    return a[np.argsort(a[:, 0])][:, [0, 3, 2, 1, 4, 5]]                # sent as time, low, high, open, close, volume


def load(name: str) -> dict:
    with np.load(os.path.join(OUT, f"{name}.npz")) as z: return {k: z[k] for k in z.files}


def save(name: str, **a) -> None:
    p = os.path.join(OUT, f"{name}.npz"); np.savez_compressed(p + ".part.npz", **a); os.replace(p + ".part.npz", p)


def coinbase(product: str, ex: ThreadPoolExecutor, until: int = END) -> None:
    name = f"cb_{product}"; have = load(name) if os.path.exists(os.path.join(OUT, f"{name}.npz")) else {}
    a = np.column_stack([have[c] for c in "tohlcv"]) if have else np.empty((0, 6)); asked = set(have.get("asked", [])); t0 = time.time()
    if "days" in have: days = have["days"]
    else:                                                                  # daily candles tell when the product was traded at all
        lo = np.arange(START, END, 300 * DAY); d = list(ex.map(lambda x: candles(product, int(x), int(min(x + 299 * DAY, END - DAY)), DAY), lo))
        days = np.concatenate(d)[:, 0].astype("int64") // DAY
    on = np.unique(np.concatenate([days * DAY // BLOCK, (days * DAY + DAY - STEP) // BLOCK])); on = on[on * BLOCK < until]
    todo = [int(k) for k in on if int(k) not in asked]
    for q in range(0, len(todo), 160):
        part = todo[q:q + 160]; x = list(ex.map(lambda k: candles(product, k * BLOCK, min(k * BLOCK + BLOCK, END) - STEP), part))
        a = np.concatenate([a] + x); a = a[np.unique(a[:, 0], return_index=True)[1]]; asked |= set(part)
        assert len(a) == 0 or a[-1, 0] + STEP <= END
        save(name, **{c: a[:, i].astype("int64") if i == 0 else a[:, i] for i, c in enumerate("tohlcv")}, asked=np.array(sorted(asked), "int64"), days=days)
    print(f"{line(product)}  ({len(todo)} calls, {time.time() - t0:.0f}s)", flush=True)


def line(product: str) -> str:
    z = load(f"cb_{product}"); t = z["t"]; gap = np.diff(t) // STEP
    if not len(t): return f"{product:9s} nothing"
    return f"{product:9s} {len(t):7d} candles {iso(t[0])[:16]} -> {iso(t[-1])[:16]}, {100 * len(t) / ((t[-1] - t[0]) // STEP + 1):.1f}% of the 5-minute steps have trades, longest hole {gap.max() / 12:.1f} h"


def dvol(coin: str, step: int = HOUR, lo: int | None = None, hi: int | None = None, keep: bool = True) -> np.ndarray:
    """Index candles [t, o, h, l, c] that open from lo to hi (both included)."""
    lo = int(np.datetime64("2021-03-24", "ms").astype("int64")) if lo is None else lo; hi = END - step if hi is None else hi; out = []
    for x in range(lo, hi + 1, 900 * step):
        y = min(x + 899 * step, hi)
        if y + step > END: raise ValueError(f"DVOL {coin}: {iso(y)} is not allowed")
        r = ask("https://www.deribit.com/api/v2/public/get_volatility_index_data", dict(currency=coin, start_timestamp=x, end_timestamp=y, resolution=step // 1000))["result"]
        if r.get("continuation"): raise ValueError("the answer was cut")
        d = np.array(r["data"], float).reshape(-1, 5)
        if len(d) and (d[:, 0].min() < x or d[:, 0].max() > y): raise ValueError("the answer does not fit the question")
        out.append(d)
    a = np.concatenate(out); a = a[np.unique(a[:, 0], return_index=True)[1]]
    if keep:
        save(f"dvol_{coin}", **{c: a[:, i].astype("int64") if i == 0 else a[:, i] for i, c in enumerate("tohlc")})
        print(f"DVOL {coin}: {len(a)} hours {iso(a[0, 0])[:16]} -> {iso(a[-1, 0])[:16]}, longest hole {np.diff(a[:, 0]).max() / HOUR - 1:.0f} h, close {a[:, 4].min():.0f} to {a[:, 4].max():.0f}", flush=True)
    return a


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); want = sys.argv[1:]
    if want == ["report"]:
        for p in MAJORS + ["USDT-USD"] + OTHERS:
            if os.path.exists(os.path.join(OUT, f"cb_{p}.npz")): print(line(p))
        raise SystemExit
    if not want or "dvol" in want:
        for coin in ("BTC", "ETH"): dvol(coin)
    with ThreadPoolExecutor(THREADS) as pool:
        if want:
            for p in [w for w in want if w != "dvol"]: coinbase(p, pool)
        else:
            for until, products in ((SPLIT, MAJORS + ["USDT-USD"]), (END, MAJORS + ["USDT-USD"] + OTHERS)):
                for p in products: coinbase(p, pool, until)
