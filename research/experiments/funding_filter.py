"""Longs while funding is above normal: is it really a bad moment?

Written on 26 December 2026 before the candles were loaded. high_funding.py asked whether trades should be left out when funding is high. By its own marks the answer was no
(too few trades), but it showed a slope: on the ten largest coins, longs entered while the last funding rate was below the normal 0.01% per 8 hours made about +0.7 R,
those above it about nothing. That was found by looking, so it proves nothing. Here the same question goes to coins it was never asked of.

Data:   places 11 to 40 of each December's list (by_turnover.py), futures prices and real funding, 2021 to 2026, as far as a coin had futures 40 days before the year.
Trades: main 2.3, results after funding. "Above normal" = the last rate before entry above 0.0101% per 8 hours.
Marks:  confirmed if the longs above normal (1) lost money on average, (2) did at least 0.15 R worse than the other longs, with the whole 90% range of that difference below
        zero, and (3) did worse than the other longs of the same year in at least 4 of 6 years. Anything else: rejected.
        Bull years have high funding and good trends, so the difference is also shown with every trade compared only to its own year.
Then:   if confirmed, the to-do list may show the funding rate next to a long, as a hint that has to prove itself in the live record. The script stays as it is, and no version
        is built from it, because 2026 has been seen many times by now. If rejected, it goes to the list of rejected ideas.
    python -m experiments.funding_filter"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd, requests
import lab
from evaluate import MS
from experiments.by_turnover import universe
from experiments.high_funding import rated
from experiments.turnover_futures import DIR, NAMES

API, H, END = "https://fapi.binance.com/fapi/v1/", 3_600_000, MS("2026-12-26"); PLACES = (11, 40)


def ask(path, **q):
    """One request; keeps to half of the exchange's limit, because the live programs use the same connection."""
    for k in range(6):
        r = requests.get(API + path, params=q, timeout=30); used = int(r.headers.get("X-MBX-USED-WEIGHT-1M", 0))
        if used > 1200: time.sleep(61 - time.time() % 60)
        if r.ok: return r.json()
        if r.status_code == 400: return []
        time.sleep(int(r.headers.get("Retry-After", 30)))
    raise SystemExit("Binance does not answer")


def pages(path, key, start, end, **q):
    out = []
    while start < end:
        r = ask(path, startTime=start, endTime=end - 1, limit=1000, **q); out += r
        if len(r) < 1000: break
        start = int(r[-1][key]) + 1
    return out


def load(sym, years):
    """All years of a coin at once, stored per year in the format of turnover_futures.py."""
    todo = [y for y in years if not os.path.exists(os.path.join(DIR, f"{sym}_{y}.npz"))]
    if not todo: return
    n, a, e = NAMES.get(sym, sym), MS(f"{min(todo) - 1}-01-01"), min(MS(f"{max(todo) + 1}-01-01"), END); k = np.array([x[:5] for x in pages("klines", 0, a, e, symbol=n, interval="1h")], float).reshape(-1, 5)
    u = pages("fundingRate", "fundingTime", MS(f"{min(todo)}-01-01"), e, symbol=n) if len(k) else []; ft, fr = np.array([x["fundingTime"] for x in u], "int64"), np.array([float(x["fundingRate"]) for x in u])
    for y in todo:
        w, m = (k[:, 0] >= MS(f"{y - 1}-01-01")) & (k[:, 0] < MS(f"{y + 1}-01-01")), (ft >= MS(f"{y}-01-01")) & (ft < MS(f"{y + 1}-01-01"))
        np.savez_compressed(os.path.join(DIR, f"{sym}_{y}.npz"), t=k[w, 0].astype("int64"), **{c: k[w, i] for i, c in enumerate("ohlc", 1)}, ft=ft[m], fr=fr[m])


def compare(name, t):
    t = t[t.dir == 1].copy(); t["high"] = t.rate > .0101; t["r"] = t["size"] * t.net; mean = lambda x: x.r.sum() / max(x["size"].sum(), 1e-9)
    print(f"\n{name}: {len(t)} longs, {t.high.sum()} above normal funding"); wk = np.unique(t.t // lab.WEEK, return_inverse=True)[1]; n = wk.max() + 1; hi = t.high.to_numpy()
    s = [np.bincount(wk[x], t.r.to_numpy()[x], n) for x in (hi, ~hi)], [np.bincount(wk[x], t["size"].to_numpy()[x], n) for x in (hi, ~hi)]
    m = np.random.default_rng(1).multinomial(n, np.full(n, 1 / n), 4000); d = (m @ s[0][0]) / np.maximum(m @ s[1][0], 1e-9) - (m @ s[0][1]) / np.maximum(m @ s[1][1], 1e-9); lo, up = np.percentile(d, [5, 95])
    a, b = mean(t[t.high]), mean(t[~t.high]); print(f"  above normal {a:+.3f} R, the others {b:+.3f} R, difference {a - b:+.3f} R [{lo:+.3f}, {up:+.3f}]")
    by = {y: (mean(x[x.high]), mean(x[~x.high]), int(x.high.sum())) for y, x in t.groupby("year")}; print("  by year (above normal / others, trades above normal): " + "  ".join(f"{y}: {p:+.2f} / {q:+.2f} ({c})" for y, (p, q, c) in by.items()))
    own = sum(c * (p - q) for p, q, c in by.values() if c) / max(sum(c for *_, c in by.values()), 1); worse = sum(p < q for p, q, c in by.values() if c); print(f"  against the longs of the same year: {own:+.3f} R; worse in {worse} of {sum(c > 0 for *_, c in by.values())} years")
    return a < 0 and a - b <= -.15 and up < 0 and worse >= 4


if __name__ == "__main__":
    U = {y: c for y, c in universe().items() if y >= 2021}; need = {}
    for y, c in U.items():
        for s in c[PLACES[0] - 1:PLACES[1]]: need.setdefault(s, []).append(y)
    for i, (s, y) in enumerate(sorted(need.items())): load(s, y); print(f"\r{i + 1} of {len(need)} coins", end="", flush=True)
    get = lambda lo, hi: (lambda x: x.assign(rate=x.rate) if len(x) else x)(pd.concat(lab.pmap(rated, [(s, y, i + 1) for y, c in U.items() for i, s in enumerate(c) if lo <= i + 1 <= hi], 6), ignore_index=True).dropna(subset=["rate"]))
    print(); compare("the ten largest coins, where the slope was seen", get(1, 10)); ok = compare("places 11 to 40, the test", get(*PLACES)); print("\nverdict:", "CONFIRMED" if ok else "REJECTED")
