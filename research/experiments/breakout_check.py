"""Checks on the final breakout rule: no new variants here.

1. The rule written again from scratch as one plain loop over candles (it only ever sees the past) must give the same trades.
2. Slices of the trades already counted: halves, sides, years, coins, dependence on the biggest winners, BTC alone,
   losing streaks, and the gap to random entries with the same exit.
python breakout_check.py
"""
import numpy as np
import pandas as pd
import breakout_core as B
import lab
from breakout_final import P


def plain(sym, tf, days=20, stop=3.0, trail=8.0, n=14, hour_close=False):
    b = lab.bars(sym, tf); t, o, h, l, c = (b[k] for k in "tohlc"); H = 3_600_000
    start = max(lab.WARMUP[tf], int(np.searchsorted(t, lab.START)))
    hh, ll, atr, pc = [], [], None, None                                 # closed hours: highs, lows, running ATR
    cur = [t[0] // H, h[0], l[0], c[0]]
    pos, want, out = None, None, []
    for i in range(len(c)):
        if t[i] // H != cur[0]:                                         # a new hour starts: the old one is now closed
            tr = cur[1] - cur[2] if pc is None else max(cur[1] - cur[2], abs(cur[1] - pc), abs(cur[2] - pc))
            atr = tr if atr is None else atr + (tr - atr) / n
            pc = cur[3]; hh.append(cur[1]); ll.append(cur[2]); cur = [t[i] // H, h[i], l[i], c[i]]
        else:
            cur = [cur[0], max(cur[1], h[i]), min(cur[2], l[i]), c[i]]
        if want and not pos:                                            # signal on the last close: fill at this open
            d, sl, risk, si = want
            pos = [d, o[i], sl, risk, o[i], si, i]
        want = None
        if pos:
            d, e, sl, risk, best, si, fi = pos
            if (l[i] <= sl) if d == 1 else (h[i] >= sl):
                x = o[i] if i > fi and (o[i] - sl) * d < 0 else sl
                out.append((si, d, (x - e) * d / risk)); pos = None
            else:
                best = max(best, h[i]) if d == 1 else min(best, l[i])
                s2 = best - d * trail * atr
                pos = [d, e, max(sl, s2) if d == 1 else min(sl, s2), risk, best, si, fi]
        if not pos and i >= start and len(hh) >= days * 24 and (not hour_close or (t[i] + b["step"]) % H == 0):
            up, dn = max(hh[-days * 24:]), min(ll[-days * 24:])
            d = 1 if c[i] > up else -1 if c[i] < dn else 0
            if d:
                want = (d, c[i] - d * stop * atr, stop * atr, i)
    return pd.DataFrame(out, columns=["i", "dir", "gross"])


if __name__ == "__main__":
    for sym, tf in (("BTCUSDT", "1h"), ("SOLUSDT", "1h"), ("ETHUSDT", "15m"), ("AVAXUSDT", "5m")):
        a = plain(sym, tf); F = pd.read_parquet(f"{B.OUT}/final_{tf}.parquet")
        f = F[(F.vid == "FINAL 20d 3/8") & (F.sym == sym) & (F.why != "END")]
        m = a.merge(f, on=["i", "dir"], how="outer", suffixes=("_a", "_b"), indicator=True)
        k = m[m._merge == "both"]
        print(f"{sym} {tf}: plain loop {len(a)} trades, bench {len(f)}, same signal {len(k)}, largest difference {np.abs(k.gross_a - k.gross_b).max():.2e} R, mean {a.gross.mean():+.3f} / {f.gross.mean():+.3f}")
    done = {"1h": pd.read_parquet(B.OUT + "/final_1h.parquet").query("vid == 'FINAL 20d 3/8'")}
    for tf in ("15m", "5m"):
        done[tf] = pd.read_parquet(f"{B.OUT}/hourclose_{tf}.parquet")
    for sym, tf in (("BTCUSDT", "15m"), ("SOLUSDT", "5m")):
        a = plain(sym, tf, hour_close=True); f = done[tf]; f = f[(f.sym == sym) & (f.why != "END")]
        k = a.merge(f, on=["i", "dir"], suffixes=("_a", "_b"))
        print(f"{sym} {tf} on the hourly close: plain loop {len(a)}, bench {len(f)}, same {len(k)}, largest difference {np.abs(k.gross_a - k.gross_b).max():.2e} R")
    print("\nthe three versions handed over: t-value with clusters of a week, a month, a quarter; and the worst case with one coin or one year left out")
    for tf, t in done.items():
        t = t[t.why != "END"]; d = pd.to_datetime(t.t, unit="ms"); s = lab.summary(t); z = B.slices(t)
        def tv(key):
            g = t.groupby(key).net.agg(["sum", "size"]); e = g["sum"] - t.net.mean() * g["size"]
            return t.net.mean() / (np.sqrt((e ** 2).sum()) / len(t))
        coin = {c: t[t.sym != c].net.mean() for c in t.sym.unique()}; year = {y: t[d.dt.year != y].net.mean() for y in d.dt.year.unique()}
        print(f"{tf}: {lab.line(s)}\n    t week {s['t']:.1f} month {tv(d.dt.year * 12 + d.dt.month):.1f} quarter {tv(d.dt.year * 4 + d.dt.quarter):.1f} | without {min(coin, key=coin.get)[:-4]} {min(coin.values()):+.3f} | without {min(year, key=year.get)} {min(year.values()):+.3f}"
              f" | halves {z['h1']:+.3f} {z['h2']:+.3f} | long {z['long']:+.3f} short {z['short']:+.3f} | by year {s['by_year']}")
        for nm, g in (("2022-24 only", t[d.dt.year >= 2022]), ("BTC and ETH only", t[t.sym.isin(["BTCUSDT", "ETHUSDT"])])):
            print(f"    {nm}: {lab.line(lab.summary(g))}")
    if "short" in __import__("sys").argv:
        raise SystemExit
    E = pd.read_parquet(B.OUT + "/exits2_1h.parquet")
    pct = lambda x: " ".join(f"{k}:{v:+.2f}" for k, v in x.items())
    keep = {}
    for tf in ("1h", "15m", "5m"):
        F = pd.read_parquet(f"{B.OUT}/final_{tf}.parquet"); F = F[F.why != "END"]
        rnd = (E if tf == "1h" else F); rnd = rnd[rnd.vid.str.startswith("random with-trend")]
        for v in ("FINAL 20d 3/8", "FINAL 30d 3/8", "FINAL 20d 5/8"):
            t = F[F.vid == v]; keep[tf, v] = t
            s = t.sort_values("net", ascending=False).net.to_numpy(); n = len(s)
            print(f"\n{tf} {v}: {lab.line(lab.summary(t))}")
            print("   capped at 10R %+.3f | without best 1%% %+.3f, 2%% %+.3f, 5%% %+.3f | median %+.2f" % (np.minimum(s, 10).mean(), *(s[int(np.ceil(n * q)):].mean() for q in (.01, .02, .05)), np.median(s)))
            print("   years", pct(t.groupby(pd.to_datetime(t.t, unit="ms").dt.year).net.mean()), "| coins", pct(t.groupby(t.sym.str[:-4]).net.mean()))
            for nm, g in (("long", t[t.dir == 1]), ("short", t[t.dir == -1]), ("long 23-24", t[(t.dir == 1) & (t.t >= B.CUT)]), ("short 23-24", t[(t.dir == -1) & (t.t >= B.CUT)]), ("BTC", t[t.sym == "BTCUSDT"])):
                print(f"   {nm:11s}", lab.line(lab.summary(g)))
            if v == "FINAL 20d 3/8":
                for nm, g in (("all", lambda x: x), ("20-22", lambda x: x[x.t < B.CUT]), ("23-24", lambda x: x[x.t >= B.CUT]), ("long", lambda x: x[x.dir == 1]), ("short", lambda x: x[x.dir == -1])):
                    print(f"   minus random with-trend, {nm:6s}", lab.diff(g(t), g(rnd)))
                streak = lambda x: max((len(q) for q in "".join("L" if y <= 0 else "W" for y in x).split("W")), default=0)
                dd = lambda x: (np.maximum.accumulate(np.r_[0, np.cumsum(x)]) - np.r_[0, np.cumsum(x)]).max()
                g = t.sort_values("t").groupby("sym").net
                print("   per coin: longest losing streak", g.apply(lambda x: streak(x)).to_dict(), "| deepest drawdown in R", g.apply(lambda x: round(dd(x.to_numpy()), 1)).to_dict())
                print("   exits:", t.why.value_counts(normalize=True).round(2).to_dict(), "| share reaching 1R/2R/5R/10R", [round(float((t.mfe >= q).mean()), 2) for q in (1, 2, 5, 10)])
    for tf in ("15m", "5m"):
        for v in ("FINAL 20d 3/8", "FINAL 30d 3/8", "FINAL 20d 5/8"):
            print(f"{tf} minus 1h, {v}:", lab.diff(keep[tf, v], keep["1h", v]))
