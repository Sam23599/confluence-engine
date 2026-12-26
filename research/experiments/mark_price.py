"""Stops triggered by the mark price instead of the last price: how often does that matter?

NOT NEEDED FOR COINS ON COINDCX. This was written because of a help page that turned out to describe CoinDCX's "Global Futures" (foreign shares). The page for coin futures says
that stop loss and take-profit follow the last traded price, as the chart and all tests here do. Kept as a record. The text below is as it was written.

On CoinDCX a stop order is triggered by the mark price, on the chart and in all tests by the last price. How often does that matter?

Written on 26 December 2026 before the mark prices were loaded. The mark price is an average over several exchanges, so it has shorter spikes than the last price of one
exchange. Two things can happen to a trade of main 2.3 on the script's six coins, futures prices, 2021 to 2026:
- the mark price reaches the stop and the last price does not: the trader is out, the script goes on. The guide says to stay out until a new trade begins;
- the last price reaches the stop and the mark price does not: the script says the trade is over, but the position still stands. The trader closes it at the next of four
  looks (08:00, 13:00, 18:00, 23:00 in India), unless the mark price reaches the resting stop before.
Hourly candles of both prices, a stop is filled at its price or at the open of a candle that starts beyond it, costs 0.14%, no funding.
Expected: another result in a few of 100 trades, and less than 0.02 R of difference on average. If it costs more than 0.03 R per trade, the number to plan with goes down.
    python -m experiments.mark_price"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import lab, engine_v2 as V
from evaluate import MS
from experiments.funding_filter import ask
from experiments.more_coins_2026 import line

H, DAY, IST, FROM, END = 3_600_000, 86_400_000, 19_800_000, MS("2021-01-01"), MS("2026-12-25"); COINS = [c + "USDT" for c in "BTC ETH SOL XRP BNB DOGE".split()]; DIR = os.path.join(lab.ROOT, "mark"); LOOKS = (8, 13, 18, 23)


def load(s):
    f = os.path.join(DIR, f"{s}.npz")
    if os.path.exists(f): return
    out, a = [], FROM
    while a < END:
        r = ask("markPriceKlines", symbol=s, interval="1h", startTime=a, endTime=END - 1, limit=1500); out += [[float(v) for v in x[:5]] for x in r]
        if len(r) < 1500: break
        a = int(r[-1][0]) + H
    k = np.array(out); np.savez_compressed(f, t=k[:, 0].astype("int64"), **{c: k[:, i] for i, c in enumerate("ohlc", 1)})


def job(s):
    b, z = lab.bars(s, "1h", "futures"), np.load(os.path.join(DIR, f"{s}.npz")); T = b["t"]; ch = {k: b[k] for k in "tohlc"} | dict(step=H); v = V.VERSIONS["v2.3"]; r = V.readings(ch, H); sig = V.signals(v, r)
    m = {c: np.full(len(T), np.nan) for c in "hl"}; at = np.searchsorted(T, z["t"]); ok = (at < len(T)) & (T[np.minimum(at, len(T) - 1)] == z["t"])
    for c in "hl": m[c][at[ok]] = z[c][ok]
    base = V.backtest(v, ch, first=max(lab.WARMUP["1h"], int(np.searchsorted(T, FROM)))); out = []
    for q in base.itertuples():
        d, risk = q.dir, abs(q.ref - q.stop); touched = lambda j, stop, x: (x["l"][j] <= stop) if d == 1 else (x["h"][j] >= stop); fill = lambda j, stop: b["o"][j] if (b["o"][j] - stop) * d <= 0 else stop
        p = V.Position(v.setups[0], d, q.ref, q.stop, q.entry, q.t_in, H); k = q.i + 1; px = None; kind = "same"
        while k < len(T):
            stop = p.stop; leaving = p.leave
            if not leaving and touched(k, stop, m) and not touched(k, stop, b): px, kind = fill(k, stop), "mark only"; break
            p.on_candle(int(T[k]), b["o"][k], b["h"][k], b["l"][k], b["c"][k], r["a1"][k], sig["cover"][k])
            if p.why:
                if not leaving and not touched(k, stop, m) and np.isfinite(m["l"][k]):                                    # the script is out, the position is not
                    kind = "last only"; j = k + 1
                    while j < len(T) and not ((T[j] + IST) % DAY // H in LOOKS): 
                        if touched(j, stop, m): px = fill(j, stop); break
                        j += 1
                    if px is None: px = b["o"][min(j, len(T) - 1)]
                break
            k += 1
        net = q.net if px is None else ((px - q.entry) * d - V.COST * q.entry) / risk
        out.append((s, q.t, q.size, d, q.net, net, kind))
    return pd.DataFrame(out, columns=["sym", "t", "size", "dir", "last", "net", "kind"])


if __name__ == "__main__":
    os.makedirs(DIR, exist_ok=True)
    for s in COINS: load(s)
    t = pd.concat(lab.pmap(job, COINS, 6), ignore_index=True); t["year"] = pd.to_datetime(t.t, unit="ms").dt.year
    print("stop triggered by the last price:", line(t.assign(net=t["last"]))); print("stop triggered by the mark price:", line(t))
    for k, g in t.groupby("kind"): print(f"  {k:10s} {len(g):4d} trades ({100 * len(g) / len(t):.0f}%): {(g['size'] * g['last']).sum() / g['size'].sum():+.2f} R on the last price, {(g['size'] * g.net).sum() / g['size'].sum():+.2f} R on the mark price")
    print("difference by year: " + "  ".join(f"{y}: {(g['size'] * (g.net - g['last'])).sum() / g['size'].sum():+.3f}" for y, g in t.groupby("year")))
