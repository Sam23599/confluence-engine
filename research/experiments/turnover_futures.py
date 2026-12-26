"""The ten largest coins of each year as a futures trader gets them: Binance's perpetual futures (the same prices as on CoinDCX) and the funding that was really paid.

Written on 26 December 2026 before loading. Same lists, years and rules as by_turnover.py, places 1 to 10, 2021 to 2026 (futures are younger than spot). Coins without
futures at the start of a year are left out and named. Costs 0.14% for buying and selling, then the funding between entry and exit.
Expected: a few hundredths of an R below spot, 0.02 to 0.05 R less again after funding. Nothing is decided here, it only corrects the number to plan with if the gap is
larger than that.      python -m experiments.turnover_futures"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, requests
import lab, engine_v2 as V
from evaluate import MS
from experiments.by_turnover import DAY, H, job as spot, universe
from experiments.more_coins_2026 import line

API, DIR = "https://fapi.binance.com/fapi/v1/", os.path.join(lab.ROOT, "turnover-futures"); NAMES = {s: "1000" + s for s in ("SHIBUSDT", "PEPEUSDT", "LUNCUSDT", "BONKUSDT", "FLOKIUSDT")}


def ask(path, **q):
    for k in range(6):
        r = requests.get(API + path, params=q, timeout=30)
        if r.ok: return r.json()
        if r.status_code == 400: return []
        time.sleep(int(r.headers.get("Retry-After", 10)))
    raise SystemExit("Binance does not answer")


def pages(path, key, step, start, end, limit, **q):
    out = []
    while start < end:
        r = ask(path, startTime=start, endTime=end - 1, limit=limit, **q); out += r
        if len(r) < limit: break
        start = int(r[-1][key]) + step
    return out


def load(j):
    s, y = j; f = os.path.join(DIR, f"{s}_{y}.npz")
    if os.path.exists(f): return
    n, a, e = NAMES.get(s, s), MS(f"{y - 1}-01-01"), min(MS(f"{y + 1}-01-01"), MS("2026-12-26")); k = np.array([x[:5] for x in pages("klines", 0, 1, a, e, 1500, symbol=n, interval="1h")], float).reshape(-1, 5); u = pages("fundingRate", "fundingTime", 1, MS(f"{y}-01-01"), e, 1000, symbol=n)
    np.savez_compressed(f, t=k[:, 0].astype("int64"), **{c: k[:, i] for i, c in enumerate("ohlc", 1)}, ft=np.array([x["fundingTime"] for x in u], "int64"), fr=np.array([float(x["fundingRate"]) for x in u]))


def job(j):
    s, y, place = j; z = np.load(os.path.join(DIR, f"{s}_{y}.npz")); t = z["t"]; m = MS(f"{y}-01-01")
    if not len(t) or t[0] > m - 40 * DAY: return pd.DataFrame(dict(sym=[s], year=[y], place=[place], net=[np.nan]))
    gap = np.flatnonzero(np.diff(t) > 5 * DAY); hi = next((g + 1 for g in gap if t[g] >= m), len(t)); lo = max([g + 1 for g in gap if t[g] < m], default=0); ch = {x: z[x][lo:hi] for x in "tohlc"} | dict(step=H); first = max(V.MONTH + 1, int(np.searchsorted(ch["t"], m)))
    q = V.backtest(V.VERSIONS["v2.3"], ch, first=first, keep_open=True)
    if not len(q): return q
    c = np.r_[0.0, np.cumsum(z["fr"])]; paid = (c[np.searchsorted(z["ft"], q.t_out, side="right")] - c[np.searchsorted(z["ft"], q.t_in, side="right")]) * q["dir"] * q.ref / (q.ref - q.stop).abs()
    return q.assign(sym=s, year=y, place=place, funded=q.net - paid)


if __name__ == "__main__":
    os.makedirs(DIR, exist_ok=True); L = [(s, y, i + 1) for y, c in universe().items() if y >= 2021 for i, s in enumerate(c[:10])]
    with ThreadPoolExecutor(4) as ex: list(ex.map(load, [(s, y) for s, y, _ in L]))
    a = pd.concat(lab.pmap(job, L, 6), ignore_index=True); none = a[a.net.isna()]; f = a[a.net.notna()]; have = set(zip(f.sym, f.year)); print("without futures at the start of the year:", " ".join(f"{s} {y}" for s, y in zip(none.sym, none.year)) or "none")
    s = pd.concat([x for x in lab.pmap(spot, [(c, y, p, "v2.3") for c, y, p in L if (c, y) in have], 6) if len(x)], ignore_index=True)
    for title, t in (("spot prices     ", s), ("futures prices  ", f), ("after funding   ", f.assign(net=f.funded))): print(title, line(t), "| " + "  ".join(f"{y}: {(x['size'] * x.net).sum() / x['size'].sum():+.2f}" for y, x in t.groupby("year")))
    six = {c + "USDT" for c in "BTC ETH SOL XRP BNB DOGE".split()}; g = f.assign(net=f.funded)                                    # added after the first run
    for n, x in (("the script's six coins, in the years they were among the ten", g[g.sym.isin(six)]), ("the other coins of the ten", g[~g.sym.isin(six)])): print(f"{n}, after funding: {line(x)}")
    for d, n in ((1, "longs"), (-1, "shorts")): x = f[f.dir == d]; print(f"funding paid by {n}: {(x['size'] * (x.net - x.funded)).sum() / x['size'].sum():+.3f} R per unit of risk")
