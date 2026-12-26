"""The main edition on the coins that were large AT THE TIME, year by year, with those that have been taken off the exchange since.

Written on 26 December 2026 before the candles were loaded. Why: every earlier test used coins that are known today, which leaves out the ones that died, and in 2026 the
result fell with the size of the coin (57 coins by turnover of December 2025: places 1 to 8 +0.24 R, 9 to 16 +0.18 R, 17 to 30 -0.08 R, 31 to 57 -0.12 R).

Coins:  for each year the 40 USDT pairs with the largest turnover on Binance in December of the year before, stable and gold coins left out.
Rules:  main 2.3 and v2.3 breakouts on 1-hour candles, 0.14% costs. Each year on its own, candles of the year before as warm-up, open trades valued on 31 December or
        on the last candle before a coin was taken off (a pause of more than five days counts as that; some names were given to a new coin afterwards).
Question 1: how much of the main edition's result is left without the choice of coins?   (the years to 2025 were still used to make the rules)
Question 2: are large coins better? YES = places 1 to 10 beat places 21 to 40 in at least 6 of the 8 years 2019 to 2026 and in the sum of all years. Then the guide says:
        only coins among the ten with the largest turnover, looked up once a year. Otherwise it says nothing about size.
Answer 1: +0.21 R [+0.12, +0.30] on all 40 places, 11,181 trades. Answer 2: YES. Places 1 to 10 made +0.40 R [+0.26, +0.55], above zero in all 8 years, and beat places
21 to 40 in all 7 years that have so many pairs (2019 had fewer than 21). Added after the run: random entries with the trend, and the account.
Corrected after the run: a stable coin (PAX, 2019 and 2020) and the Australian dollar (2023) had slipped into the lists. The numbers above are from the first run.
    python -m experiments.by_turnover"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from concurrent.futures import ThreadPoolExecutor
import json, time
import numpy as np, pandas as pd
import candidates as C, lab, engine_v2 as V
from evaluate import MS
from experiments.more_coins_2026 import ask, line, NOT, H
NOT = NOT | {"PAX", "AUD", "GBP", "BRL", "TRY", "UST", "SUSD", "USDSB", "BKRW", "IDRT"}                 # stable coins and currencies of earlier years

DIR, YEARS, TOP = os.path.join(lab.ROOT, "by-turnover"), range(2019, 2027), 40; DAY = 86_400_000


def universe():
    """year -> coins in the order of their turnover in December of the year before."""
    path = os.path.join(DIR, "universe.json")
    if os.path.exists(path): return {int(k): v for k, v in json.load(open(path)).items()}
    pairs = [x["symbol"] for x in ask("exchangeInfo")["symbols"] if x["quoteAsset"] == "USDT" and x["baseAsset"] not in NOT and not x["baseAsset"].endswith(("UP", "DOWN", "BULL", "BEAR")) or x["symbol"] in ("JUPUSDT", "SYRUPUSDT")]
    with ThreadPoolExecutor(8) as ex: months = dict(zip(pairs, ex.map(lambda s: {pd.to_datetime(k[0], unit="ms").strftime("%Y-%m"): float(k[7]) for k in ask("klines", symbol=s, interval="1M", limit=1000)}, pairs)))
    u = {y: sorted((s for s in pairs if months[s].get(f"{y - 1}-12", 0) > 0), key=lambda s: -months[s][f"{y - 1}-12"])[:TOP] for y in YEARS}; json.dump(u, open(path, "w")); return u


def hours(j):
    """1-hour candles of one coin for the years it is needed, cut at the first pause of more than five days after the first of January it is needed for."""
    s, years = j; path = os.path.join(DIR, s + "_1h.npz")
    if os.path.exists(path): return
    out, start, end = [], MS(f"{min(years) - 1}-01-01"), min(MS(f"{max(years) + 1}-01-01"), int(time.time() * 1000) // H * H)
    while start < end:
        r = ask("klines", symbol=s, interval="1h", startTime=start, endTime=end - 1, limit=1000); out += r
        if len(r) < 1000: break
        start = r[-1][0] + 1
    a = np.array([x[:5] for x in out], float).reshape(-1, 5); np.savez_compressed(path, t=a[:, 0].astype("int64"), o=a[:, 1], h=a[:, 2], l=a[:, 3], c=a[:, 4])


def candles(s, y):
    """The coin's candles for one year and the year before, and the index of the first of January."""
    z = np.load(os.path.join(DIR, s + "_1h.npz")); t = z["t"]; a, m, e = MS(f"{y - 1}-01-01"), MS(f"{y}-01-01"), MS(f"{y + 1}-01-01"); k = (t >= a) & (t < e); t = t[k]
    if not len(t): return None, 0, False
    gap = np.flatnonzero(np.diff(t) > 5 * DAY); before = gap[t[gap] < m]; after = gap[t[gap] >= m]; lo, hi = (before[-1] + 1 if len(before) else 0), (after[0] + 1 if len(after) else len(t))
    ch = {x: z[x][k][lo:hi] for x in "tohlc"} | dict(step=H); first = max(lab.WARMUP["1h"], int(np.searchsorted(ch["t"], m)))
    return (ch, first, hi < len(t)) if first < len(ch["t"]) - 5 else (None, 0, False)


def job(j):
    s, y, place, name = j; ch, first, gone = candles(s, y)
    if ch is None: return pd.DataFrame()
    q = V.backtest(V.VERSIONS[name], ch, first=first, keep_open=True); return q.assign(sym=s, place=place, year=y, gone=gone) if len(q) else q


def chance(j):
    """Random entries in the direction of the 4-hour trend with the exits of main, shorts at half size."""
    s, y, seed = j; ch, first, _ = candles(s, y)
    if ch is None: return y, 0.0, 0.0
    one = np.ones(len(ch["t"])); b = dict(ch, sym=s, tf="1h", v=one, qv=one, n=one, tb=one); ev, x, a = C.random_trend(b, None, per_day=.25, seed=seed); ev = ev[ev.i >= first]
    if not len(ev): return y, 0.0, 0.0
    t = lab.one_at_a_time(lab.simulate(b, ev, x, a)); t = t[t.filled]; w = np.where(t.dir == 1, 1, .5); return y, float((w * t.net).sum()), float(w.sum())


if __name__ == "__main__":
    os.makedirs(DIR, exist_ok=True); U = universe(); need = {}
    for y, cs in U.items():
        for s in cs: need.setdefault(s, []).append(y)
    with ThreadPoolExecutor(8) as ex: list(ex.map(hours, need.items()))
    print(len(need), "different coins;", "ten largest:", {y: " ".join(s.removesuffix("USDT") for s in c[:10]) for y, c in U.items()})
    R = {}
    for name in ("v2.3", "v2.3 breakouts"):
        t = R[name] = pd.concat([x for x in lab.pmap(job, [(s, y, i + 1, name) for y, c in U.items() for i, s in enumerate(c)], 7) if len(x)], ignore_index=True); t["r"] = t["size"] * t.net; print(f"\n{name}: all {TOP} coins of every year", line(t))
        G = ((1, 10), (11, 20), (21, 40)); print("  year   " + "".join(f"{f'places {a} to {b}':>24s}" for a, b in G)); wins = 0
        for y in YEARS:
            v = [(x.r.sum() / x["size"].sum(), len(x)) if len(x) else (np.nan, 0) for a, b in G for x in [t[(t.year == y) & (t.place >= a) & (t.place <= b)]]]; wins += v[0][0] > v[2][0]; print(f"  {y}   " + "".join(f"{f'{a:+.2f} R ({n})':>24s}" for a, n in v))
        for a, b in G: print(f"  places {a:2d} to {b:2d}:", line(t[(t.place >= a) & (t.place <= b)]))
        print(f"  the ten largest beat places 21 to 40 in {wins} of {len(YEARS)} years; coins that vanished during a year: {t[t.gone].groupby(['sym', 'year']).ngroups}, their trades {line(t[t.gone]) if t.gone.sum() > 5 else '-'}")
    d = pd.DataFrame(lab.pmap(chance, [(c, y, k) for y, cs in U.items() for c in cs[:10] for k in range(10)], 7), columns=["year", "r", "w"]).groupby("year").sum(); print("\nrandom entries with the trend, ten largest: " + "  ".join(f"{y}: {x.r / x.w:+.2f}" for y, x in d.iterrows()) + f"   all years {d.r.sum() / d.w.sum():+.3f} R")
    for name, t in R.items(): x = t[t.place <= 10].groupby("year").r.sum() * .1; print(f"{name}, the ten largest at 0.1% risk per trade, % of the account: " + "  ".join(f"{y}: {v:+.1f}" for y, v in x.items()) + f"   a year {x.mean():+.1f}")
