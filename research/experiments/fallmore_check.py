"""Checks of the final fast-fall plans: signals and trades rebuilt from raw 5m candles in plain loops, from the written rule only (no lab
simulator, no table), compared trade by trade; and signals recomputed after cutting off all later candles must stay the same."""
from fallmore_final import *


def rebuild(sym, tf, plan):
    a = lab.bars(sym, tf); t, o, h, l, c = (a[x].tolist() for x in "tohlc"); back = {"5m": 48, "15m": 16}[tf]
    def closed(ms):                                                       # finished candles of the bigger chart: close time, high, low, close
        out, k0 = [], None
        for x, hi, lo, cl in zip(t, h, l, c):
            k = x // ms
            if k != k0: out.append([(k + 1) * ms, hi, lo, cl]); k0 = k
            else: q = out[-1]; q[1] = max(q[1], hi); q[2] = min(q[2], lo); q[3] = cl
        return out
    def atr14(z):
        r, y, pc = [], None, None
        for _, hi, lo, cl in z:
            tr = hi - lo if pc is None else max(hi - lo, abs(hi - pc), abs(lo - pc)); y = tr if y is None else y + (tr - y) / 14; pc = cl; r.append(y)
        return r
    d, u = closed(86_400_000), closed(3_600_000); aD, aU, e, E200 = atr14(d), atr14(u), None, []
    for q in d: e = q[3] if e is None else e + (q[3] - e) * 2 / 201; E200.append(e)
    trades, i, D, U = [], 0, -1, -1; free = 0; first = max(lab.WARMUP[tf], int(np.searchsorted(a["t"], lab.START)))
    for i in range(len(c) - 2):
        while D + 1 < len(d) and d[D + 1][0] <= t[i]: D += 1              # last daily / hourly candle that had closed when candle i opened
        while U + 1 < len(u) and u[U + 1][0] <= t[i]: U += 1
        if i < first or i < free or D < 200: continue
        fall = c[i - back] - c[i]
        if not (d[D][3] > E200[D] and fall >= aD[D]): continue
        risk = 1.5 * aU[U]; sl, en, x, part, got = c[i] - risk, o[i + 1], None, 1.0, 0.0
        if en <= sl: continue
        goal = c[i] + (.5 if plan == "A" else .75) * fall; half = c[i] + .25 * fall
        for j in range(i + 1, len(c)):
            if l[j] <= sl: x = sl if j == i + 1 else min(sl, o[j])
            else:
                if plan == "B" and part == 1.0 and h[j] >= half: got, part = .5 * (half - en), .5
                if h[j] >= goal: x = goal
                elif j == i + 1 + back: x = c[j]
            if x is not None: break
            if part == .5: sl = max(sl, en)
        if x is None: break
        trades.append((i, (got + part * (x - en) - .0014 * en) / risk)); free = j
    return pd.DataFrame(trades, columns=["i", "net"])


if __name__ == "__main__":
    for tf in ("5m", "15m"):
        ref = dict(A=done(ev_trades(fall_buy, tf, "discovery", workers=2, share=.5)), B=done(b_trades(tf)))
        for sym in ("BTCUSDT", "XRPUSDT", "AVAXUSDT"):
            for plan in "AB":
                me, r = rebuild(sym, tf, plan), ref[plan][ref[plan].sym == sym]; m = me.merge(r, on="i", suffixes=("", "_lab"))
                print(f"{tf:3s} {sym:8s} plan {plan}: rebuilt {len(me):4d}  bench {len(r):4d}  same signal candle {len(m):4d}  largest difference {(m.net - m.net_lab).abs().max():.1e} R  mean {me.net.mean():+.4f} / {r.net.mean():+.4f}")
    bad = n = 0; rng = np.random.default_rng(4)
    for sym in ("ETHUSDT", "SOLUSDT"):
        for tf in ("5m", "15m"):
            b = lab.bars(sym, tf); full, _, _ = fall_buy(b, None, share=.5); full = full[full.i >= lab.WARMUP[tf]]
            for i in list(rng.choice(full.i, 12, replace=False)) + list(rng.integers(lab.WARMUP[tf] + 5000, len(b["c"]) - 10, 12)):
                cut = {k: (x[:i + 3] if isinstance(x, np.ndarray) else x) for k, x in b.items()}; e, _, _ = fall_buy(cut, None, share=.5)
                p, q = e[e.i > i - 3000].reset_index(drop=True), full[(full.i > i - 3000) & (full.i <= i)].reset_index(drop=True); p = p[p.i >= lab.WARMUP[tf]].reset_index(drop=True); n += 1
                bad += not (len(p) == len(q) and np.allclose(p.to_numpy(float), q.to_numpy(float)))
    print(f"later candles removed: {n} cut points, {bad} with a changed signal")
