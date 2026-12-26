"""Round 4: day trades on gold, silver and oil. The test bench for ideas that need 5- or 15-minute candles there.

Written on 26 December 2026, before any idea was tried. Why: short trades on coins die of the fee (0.12 to 0.14% for buying and selling). CoinDCX takes a
fifth of that on gold, silver and oil, and their sessions open at fixed times, which suits somebody with three to five short looks a day.

Parts (python metals_lab.py split   cuts them out of data/research/commodities and commodities-2026)
    discovery   2009 to 2018            the only part ideas may be built on
    check       2019 to 2022            one run per finalist
    final       2023 to 13 Nov 2026     one run per finalist that passed the check
Costs for buying and selling, % of the price: gold 0.04, silver 0.07, oil 0.06 (measured on CoinDCX on a holiday Saturday: 0.024, 0.047, 0.036).
Marks for a finalist
    discovery   at least 300 trades, average after costs of +0.08 R or more, t of 3 or more over weeks, 7 of 10 years positive, neighbours of every
                setting positive too, clearly better than the same trades with a random direction
    check       average above zero with t of 1.65 or more, and better than random direction
    final       the same again
Anything that misses a mark is written down as rejected. "Nothing passed" is an acceptable result.
Added on 26 December at 11:20, before any finalist was known
    oil         the candles jump when the source changes to the next contract month. Oil is run through without_rolls() of experiments/metals_momentum.py
                in the check and the final part. A finalist that needs oil's raw candles to pass has failed.
    futures     last step for gold and silver: the same rule on the futures candles of XAUUSDT and XAGUSDT since they exist (December 2025, January 2026),
                because the gap between futures and spot moves by about 0.2%, as much as a day trade's stop. The average has to stay above zero.
    paper       whatever passes everything starts on paper. There is no live signal of it before the end of this project day.

Time is New York time plus 7 hours: a trading day runs from minute 0 (17:00 in New York) to minute 1440, Monday to Friday. London opens at minute 600
(03:00 New York), the US metal and energy pits at 920 and 960 (08:20, 09:00), US stocks at 990 (09:30). 17:00-18:00 New York (minutes 0-59) has no trading.
India is 9.5 hours ahead of New York in summer and 10.5 in winter."""
import os, sys
import numba as nb, numpy as np, pandas as pd
import lab

MARKETS = ["XAUUSD", "XAGUSD", "WTIUSD", "BCOUSD"]
COST = {"XAUUSD": .04, "XAGUSD": .07, "WTIUSD": .06, "BCOUSD": .06}
DAY = 86_400_000
PARTS = {"discovery": ("2009-01-01", "2019-01-01"), "check": ("2019-01-01", "2023-01-01"), "final": ("2023-01-01", "2026-11-14")}


def load(sym, tf="5m", part="discovery"):
    """Candles t o h l c plus day (number of the trading day), minute (of the trading day, at the candle's open) and dow (0 = Monday).
    Check and final parts carry 400 days of older candles in front for averages; `lo` is the first index that counts."""
    b = lab.bars(sym, tf, "metals-" + part); b["day"], b["minute"] = b["t"] // DAY, (b["t"] % DAY) // 60_000; b["dow"] = (b["day"] + 3) % 7
    b["lo"] = int(np.searchsorted(b["t"], int(pd.Timestamp(PARTS[part][0]).timestamp() * 1000))); return b


@nb.njit(cache=True)
def _run(o, h, l, c, I, D, K, PX, SL, TP, LAST, OUT):
    m, n = len(I), len(c); r = np.full((m, 5), np.nan)                       # entry candle, exit candle, entry price, exit price, why (1 stop, 2 target, 3 time)
    for k in range(m):
        i, d, e, f = I[k], D[k], np.nan, -1
        if i < 0 or i >= n: continue
        if K[k] == 0: e, f = o[i], i                                           # market order at the open of candle i
        else:
            for j in range(i, min(LAST[k], n - 1) + 1):
                if K[k] == 1 and ((h[j] >= PX[k]) if d == 1 else (l[j] <= PX[k])): e, f = (max(PX[k], o[j]) if d == 1 else min(PX[k], o[j])), j; break       # stop order
                if K[k] == 2 and ((l[j] <= PX[k]) if d == 1 else (h[j] >= PX[k])): e, f = (min(PX[k], o[j]) if d == 1 else max(PX[k], o[j])), j; break       # limit order
        if f < 0 or (e - SL[k]) * d <= 0: continue
        r[k, 0], r[k, 2] = f, e
        for j in range(f, n):
            if j >= OUT[k] and j > f: r[k, 1], r[k, 3], r[k, 4] = j, o[j], 3; break      # out at the open of candle OUT
            if (l[j] <= SL[k]) if d == 1 else (h[j] >= SL[k]):                             # the stop is looked at first, also in the entry candle
                r[k, 1], r[k, 3], r[k, 4] = j, (min(SL[k], o[j]) if d == 1 else max(SL[k], o[j])) if j > f else SL[k], 1; break
            if j > f and TP[k] == TP[k] and ((h[j] >= TP[k]) if d == 1 else (l[j] <= TP[k])): r[k, 1], r[k, 3], r[k, 4] = j, TP[k], 2; break     # never in the entry candle
    return r


def simulate(b, ev):
    """ev: one row per order. i = first candle in which the order works, dir = 1 or -1, sl = stop price, out = candle at whose open the trade ends at the latest.
    Optional: kind = 0 market at the open of i (default), 1 stop order, 2 limit order at px, working up to candle `last`; tp = target price.
    Everything must be known at the close of candle i - 1. Orders on one market may overlap; keep that in mind when you count risk."""
    m = len(ev); g = lambda c, d, t: ev[c].to_numpy(t) if c in ev else np.full(m, d, t)
    r = _run(b["o"], b["h"], b["l"], b["c"], g("i", 0, np.int64), g("dir", 1, np.int64), g("kind", 0, np.int64), g("px", np.nan, float), g("sl", np.nan, float), g("tp", np.nan, float), g("last", 0, np.int64), g("out", 0, np.int64))
    t = ev.reset_index(drop=True).copy(); t["fill_i"], t["exit_i"], t["entry"], t["exit"], t["why"] = r.T; t = t[np.isfinite(t.exit) & (t.fill_i >= b["lo"])].copy()
    ref = np.where(g("kind", 0, np.int64)[t.index] == 0, t.entry, t.px if "px" in t else t.entry); t["risk"] = np.abs(ref - t.sl) / ref * 100          # % of the price
    t["gross"] = (t.exit - t.entry) * t.dir / np.abs(ref - t.sl); t["net"] = t.gross - COST[b["sym"]] / t.risk; t["sym"], t["t"] = b["sym"], b["t"][t.fill_i.astype(int)]; t["hours"] = (t.exit_i - t.fill_i) * b["step"] / 3.6e6
    return t


def summary(name, t, family="metals", part="discovery", show=True, log=True):
    """Prints one line and writes the variant to the registry. t-value and range from resampling whole weeks."""
    if len(t) < 5: print(name, "too few trades"); return {}
    k = np.unique(t.t.to_numpy() // lab.WEEK, return_inverse=True)[1]; S, N = np.bincount(k, t.net), np.bincount(k); m = S.sum() / N.sum(); se = np.sqrt(((S - m * N) ** 2).sum()) / N.sum() * np.sqrt(len(S) / max(len(S) - 1, 1))
    y = t.net.groupby(pd.to_datetime(t.t, unit="ms").dt.year).mean(); s = dict(n=len(t), avg=m, t=m / se, gross=t.gross.mean(), won=(t.net > 0).mean(), years=f"{int((y > 0).sum())}/{len(y)}", risk=t.risk.median(), hours=t.hours.median())
    if log: lab.trial(family, f"{part} {name}", t.assign(filled=True, why="x", hold_h=t.hours), where="metals-" + part, quiet=True)
    if show: print(f"{name:58s} n {len(t):5d}  avg {m:+.3f} R  t {m / se:+5.1f}  before costs {s['gross']:+.3f}  won {100 * s['won']:.0f}%  years {s['years']}  stop {s['risk']:.2f}%  {s['hours']:.1f} h | " + " ".join(f"{a[:3]} {x.net.mean():+.2f}" for a, x in t.groupby("sym")), flush=True)
    return s


def run(fn, part="discovery", markets=MARKETS, name=None, tf="5m", log=True, **kw):
    """fn(b, **kw) -> table of orders for one market. Returns all trades and prints the line."""
    t = pd.concat([simulate(b, ev) for s in markets for b in [load(s, tf, part)] for ev in [fn(b, **kw)] if len(ev)], ignore_index=True); summary(name or fn.__name__ + str(kw or ""), t, part=part, log=log); return t


def coin_flip(fn, part="discovery", markets=MARKETS, tf="5m", draws=20, **kw):
    """The yardstick: the same moments and the same distances for stop and target, but a random direction, as market orders at the price of the fill."""
    out = []
    for s in markets:
        b = load(s, tf, part); t = simulate(b, fn(b, **kw)); w = (t.sl - t.entry).abs(); q = (t.tp - t.entry).abs() if "tp" in t else np.nan
        for k in range(draws):
            d = np.random.default_rng(k).choice([1, -1], len(t)); i = t.fill_i.astype(int) + 1; e = b["o"][np.minimum(i, len(b["o"]) - 1)]
            out.append(simulate(b, pd.DataFrame(dict(i=i.to_numpy(), dir=d, sl=e - d * w.to_numpy(), tp=e + d * (q.to_numpy() if "tp" in t else np.nan), out=t.out.to_numpy()))).assign(k=k))
    a = pd.concat(out).groupby("k").net.mean(); print(f"   random direction: {a.mean():+.3f} R ({a.min():+.3f} to {a.max():+.3f})"); return a.mean()


if __name__ == "__main__" and "split" in sys.argv:
    for part, (lo, hi) in PARTS.items():
        d = os.path.join(lab.ROOT, "metals-" + part); os.makedirs(d, exist_ok=True); a, z = (int(pd.Timestamp(x).timestamp() * 1000) for x in (lo, hi)); a -= 400 * DAY if part != "discovery" else 0
        for s in MARKETS:
            q = np.load(os.path.join(lab.ROOT, "commodities-2026" if part == "final" else "commodities", s + "_5m.npz")); k = (q["t"] >= a) & (q["t"] < z); f = os.path.join(d, s + "_5m.npz"); np.savez_compressed(f + ".new.npz", **{x: q[x][k] for x in q.files}); os.replace(f + ".new.npz", f); print(part, s, int(k.sum()))
