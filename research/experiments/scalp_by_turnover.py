"""The scalp on the coins that were large at the time, dead ones included: how much of its old results is left without hindsight in the choice of coins?

Written on 26 December 2026 before the candles were loaded. Why: a rule that buys crashes profits most from hindsight. Every coin it was tested on came back; Luna, bought
again and again in May 2022, would not have. Coins, years and cuts as in by_turnover.py, places 1 to 20, 5-minute candles, scalp 1.5 and "Two take-profits", 0.14% costs.
Stops are counted twice: filled at the stop price, and a quarter of the way down to the candle's low.
For comparison only: the scalp is on paper whatever comes out. If 2019 to 2025 together fall below +0.15 R with the worse fills, the condition for its return is raised from
+0.10 R to +0.20 R on 100 trades.
    python -m experiments.scalp_by_turnover        about 15 minutes the first time"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
import lab, engine_v2 as V
from evaluate import MS
from experiments.more_coins_2026 import ask, line
from experiments.by_turnover import DAY, YEARS, candles, universe, H

DIR, TOP, M5 = os.path.join(lab.ROOT, "by-turnover-5m"), 20, 300_000


def load(j):
    s, y = j; path = os.path.join(DIR, f"{s}_{y}.npz")
    if os.path.exists(path): return
    out, start, end = [], MS(f"{y}-01-01") - 3 * DAY, min(MS(f"{y + 1}-01-01"), MS("2026-12-26"))
    while start < end:
        r = ask("klines", symbol=s, interval="5m", startTime=start, endTime=end - 1, limit=1000); out += [x[:5] for x in r]
        if len(r) < 1000: break
        start = r[-1][0] + 1
    a = np.array(out, float).reshape(-1, 5); np.savez_compressed(path, t=a[:, 0].astype("int64"), **{k: a[:, i].astype("float64") for i, k in enumerate("ohlc", 1)})


def job(j):
    s, y, place, name = j; z = np.load(os.path.join(DIR, f"{s}_{y}.npz")); big, _, _ = candles(s, y)
    if big is None or len(z["t"]) < 2000: return pd.DataFrame()
    k = z["t"] <= big["t"][-1]; ch = {x: z[x][k] for x in "tohlc"} | dict(step=M5); hi = {"1h": big, "4h": V.resample(big, "4h"), "1d": V.resample(big, "1d")}; plain = V.readings      # cut where the hourly candles were cut
    V.readings = lambda c, step, higher=None: plain(c, step, higher or hi)
    try: t = V.backtest(V.VERSIONS[name], ch, first=int(np.searchsorted(ch["t"], MS(f"{y}-01-01"))), keep_open=True)
    finally: V.readings = plain
    if not len(t): return t
    i = np.searchsorted(ch["t"], t.t_out.to_numpy()).clip(max=len(ch["t"]) - 1); low = ch["l"][i]; rk = (t.ref - t.stop).abs(); slip = np.where(t.why == "SL", .25 * np.maximum(t.exit - low, 0) / rk * np.where(t.hit1, .5, 1) if "hit1" in t else .25 * np.maximum(t.exit - low, 0) / rk, 0)
    return t.assign(sym=s, year=y, place=place, worse=t.net - slip)


if __name__ == "__main__":
    os.makedirs(DIR, exist_ok=True); U = {y: c[:TOP] for y, c in universe().items()}
    with ThreadPoolExecutor(8) as ex: list(ex.map(load, [(s, y) for y, c in U.items() for s in c]))
    for name in ("s1.5", "s1.5 marks"):
        t = pd.concat([x for x in lab.pmap(job, [(s, y, i + 1, name) for y, c in U.items() for i, s in enumerate(c)], 7) if len(x)], ignore_index=True); w = t.assign(net=t.worse); print(f"\n{name}, places 1 to {TOP}")
        for title, k in (("2019 to 2025", t.year < 2026), ("  places 1 to 10", (t.year < 2026) & (t.place <= 10)), ("2026", t.year == 2026)): print(f"  {title:18s} at the stop price {line(t[k])}   |   a quarter lower {line(w[k])}")
        print("  by year, a quarter lower: " + "  ".join(f"{y}: {x.net.mean():+.2f} ({len(x)})" for y, x in w.groupby("year"))); g = w.assign(r=w.net).groupby(["sym", "year"]).r.agg(["sum", "size"]).sort_values("sum"); print("  worst coins:", [f"{a} {b}: {r['sum']:+.1f} R in {r['size']:.0f}" for (a, b), r in g.head(5).iterrows()])
