"""Is adding to winners worth it for the account, not only per trade? Compares main 2.3 with and without additions on profit per unit of weekly
swing and per unit of deepest fall, open trades valued every hour.      python -m experiments.add_main2 [discovery valid-time valid-coins old-years]"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V
from evaluate import PARTS

H = 3_600_000


def job(j):
    sym, part = j; where, _, lo, hi = PARTS[part]; v = V.VERSIONS["v2.3"]; b = lab.bars(sym, "1h", where); ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"])
    r = V.readings(ch, b["step"]); s = V.signals(v, r); T, C = b["t"], b["c"]; first = max(lab.WARMUP["1h"], int(np.searchsorted(T, lo)))
    base = V.backtest(v, ch, first=first); base = base[base.t < hi]; sig = np.flatnonzero(s["dir"] != 0); rows, pnl = [], {k: np.zeros((hi - lo) // H + 1) for k in (0, 5, 8)}

    def follow(i, d, stop):
        e = b["o"][i + 1]
        if (e - stop) * d <= 0: return None
        p = V.Position(v.setups[0], d, C[i], stop, e, int(T[i + 1]), b["step"]); k = i + 1; val = [0.0]
        while k < len(C) and not p.why:
            p.on_candle(int(T[k]), b["o"][k], b["h"][k], b["l"][k], C[k], r["a1"][k], s["cover"][k]); val.append(p.R(C[k]) if not p.why else p.net + V.COST * e / p.risk); k += 1
        if not p.why: return None
        inc = np.diff(val); inc[0] -= V.COST * e / p.risk; h = (T[i + 1:k] - lo) // H; ok = (h >= 0) & (h < len(pnl[0])); w = v.short_risk if d == -1 else 1.0
        return p.net, w, h[ok], w * inc[ok]
    for q in base.itertuples():
        x = follow(q.i, q.dir, s["stop"][q.i])
        if x is None: continue
        for g in pnl: np.add.at(pnl[g], x[2], x[3])
        rows.append((0, q.t, q.dir, x[0], x[1])); end = int(np.searchsorted(T, q.t_out))
        for g in (5, 8):
            last, n = q.entry, 0
            for i in sig[(sig > q.i) & (sig < end)]:
                if n == 2: break
                if s["dir"][i] != q.dir or (C[i] - last) * q.dir < g * r["a1"][i]: continue
                y = follow(i, q.dir, s["stop"][i])
                if y is None: continue
                n += 1; last = b["o"][i + 1]; np.add.at(pnl[g], y[2], y[3]); rows.append((g, int(T[i]), q.dir, y[0], y[1]))
    return pd.DataFrame(rows, columns=["gap", "t", "dir", "net", "size"]).assign(sym=sym, tf="1h", filled=True, why="x", gross=0.0, hold_h=0.0), pnl


if __name__ == "__main__":
    for part in sys.argv[1:] or ["discovery"]:
        r = lab.pmap(job, [(s, part) for s in PARTS[part][1]], 5); d = pd.concat([x[0] for x in r], ignore_index=True); print("==", part)
        for g, nm in ((0, "no additions"), (5, "add after 5 ATR"), (8, "add after 8 ATR")):
            p = np.sum([x[1][g] for x in r], axis=0); eq = np.cumsum(p); wk = np.add.reduceat(p, np.arange(0, len(p), 168)); fall = (np.maximum.accumulate(eq) - eq).max(); yrs = len(p) * H / (365.25 * 86_400_000)
            m = d.gap == g; s = lab.trial("add main account", f"{part} {nm}", d[m], dict(gap=g), where=part, quiet=True)
            print(f"{nm:16s} trades {s['n']:5d}, {s['net']:+.3f} R each | account: {eq[-1] / yrs:6.1f} R a year, deepest fall {fall:5.1f} R, profit / fall {eq[-1] / yrs / fall:.2f}, yearly Sharpe of weekly results {wk.mean() / wk.std() * np.sqrt(52.18):.2f}")
