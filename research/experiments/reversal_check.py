"""Independent re-check of the final fast-fall buy. Signals and trades are rebuilt from raw 5m candles in plain loops, straight from
the written rule and without feats.py or lab.simulate, then compared trade by trade with reversal_final.py. Also shows how
bunched the trades are across coins."""
from reversal_common import *


def rebuild(sym, tf):
    a = lab.bars(sym, tf); t, o, h, l, c = (a[x] for x in "tohlc"); n = {"5m": 48, "15m": 16, "1h": 4}[tf]
    def candles(ms):                                     # complete higher-timeframe candles: close time, high, low, close
        g = pd.DataFrame(dict(k=t // ms, h=h, l=l, c=c)).groupby("k").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        return (g.index.to_numpy() + 1) * ms, g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()
    def smooth(x, w):
        y, out = x[0], []
        for q in x: y += w * (q - y); out.append(y)
        return np.array(out)
    def atr14(H, L, C):
        pc = np.append(C[0], C[:-1]); tr = np.maximum(H, pc) - np.minimum(L, pc); tr[0] = H[0] - L[0]; return smooth(tr, 1 / 14)
    hT, *hh = candles(3_600_000); dT, dH, dL, dC = candles(86_400_000)
    A1, AD, e20, e50, e200 = atr14(*hh), atr14(dH, dL, dC), *(smooth(dC, 2 / (k + 1)) for k in (20, 50, 200))
    trades, i = [], max(lab.WARMUP[tf], int(np.searchsorted(t, lab.START)))
    while i < len(c) - 12:
        D, H1 = np.searchsorted(dT, t[i], "right") - 1, np.searchsorted(hT, t[i], "right") - 1      # closed before candle i opened
        if dC[D] > e50[D] and dC[D] > e200[D] and e20[D] > e50[D] and c[i - n] - c[i] >= AD[D]:
            sl, e, j, x = c[i] - 1.5 * A1[H1], o[i + 1], i + 1, None
            if e > sl:
                while x is None:
                    if l[j] <= sl: x = min(sl, o[j]) if j > i + 1 else sl
                    elif j - i - 1 == n: x = c[j]
                    elif j == len(c) - 1: break
                    else: j += 1
                if x is None: break
                trades.append((i, (x - e) / (c[i] - sl) - .0014 * e / (c[i] - sl))); i = j; continue
        i += 1
    return pd.DataFrame(trades, columns=["i", "net"])


if __name__ == "__main__":
    R = pd.read_pickle(f"{OUT}/final.pkl")
    for tf in ("5m", "15m", "1h"):
        ref = R[f"FINAL {tf}"]; ref = ref[ref.filled & (ref.why != "END")]
        for sym in ("BTCUSDT", "XRPUSDT", "AVAXUSDT"):
            me, r = rebuild(sym, tf), ref[ref.sym == sym]; m = me.merge(r, on="i", suffixes=("", "_lab"))
            print(f"{tf:3s} {sym:9s} rebuilt {len(me):4d}  bench {len(r):4d}  same signal candle {len(m):4d}  largest difference {(m.net - m.net_lab).abs().max():.1e} R  mean {me.net.mean():+.3f} / {r.net.mean():+.3f}")
        t = ref.sort_values("t").copy(); st = lab.STEP[tf]; a, z = t.t.to_numpy() + st, t.t.to_numpy() + (t.exit_i - t.i).to_numpy() * st
        live = np.array([((a <= q) & (z > q)).sum() for q in a]); eq = t.sort_values("exit_i").net.cumsum() if False else t.net.cumsum()
        grp = t.t // 14_400_000; g = t.groupby(grp).agg(n=("sym", "nunique"), r=("net", "sum"))
        print(f"    open at once across the 10 coins: typical {np.median(live):.0f}, 90% {np.percentile(live, 90):.0f}, most {live.max()} | 4-hour windows with a signal {len(g)}, one coin only {100 * (g.n == 1).mean():.0f}%, five or more {100 * (g.n >= 5).mean():.0f}%"
              f" | worst 4-hour window {g.r.min():+.1f} R | deepest fall of the running total {(eq - eq.cummax()).min():.1f} R of {eq.iloc[-1]:+.0f} R")
        for s in ("BTCUSDT", "ETHUSDT"):
            q = lab.summary(t[t.sym == s]); print(f"    {s}: {lab.line(q)}")
