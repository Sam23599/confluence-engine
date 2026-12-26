"""Setup A at market, last checks. Longs and shorts need the 4h trend (T1) unless stated.

1. random entries with the same trend filter and the 7 ATR trail      2. the 1h signal traded on 15m and 5m candles
3. the same setup built on 30m and 2h candles                         4. signals must not change when later candles are cut off

    python smartmoney_final.py
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab, feats
from smartmoney_plateau import P0
from smartmoney_detail import show, Y23
import engine as E

FAM = "smartmoney"
SLOW = lambda trail: lab.Exits(tp1R=0, tp2R=0, f1=0, max_bars=0, trailR=0, trail_atr=trail)


def trend4h(b):
    x = lab.htf(b, "4h"); c = x["c"]
    e20, e50, e200 = lab.ema(c, 20), lab.ema(c, 50), lab.ema(c, 200)
    return lab.up((np.sign(c - e50) + np.sign(e20 - e50) + np.sign(c - e200)) / 3, x["map"])


def signals(b, tf):
    """Setup A of engine.py with v1's settings; entry is the close of the break, stop = v1's, at least 3 ATRs away."""
    e = pd.DataFrame([dict(i=s["i"], dir=s["dir"], sl=s["sl"]) for s in E.detect(E.build_features(lab.frame(b)), P0, lab.WARMUP[tf])])
    a, tr = lab.atr(b["h"], b["l"], b["c"]), trend4h(b)
    e = e[(b["t"][e.i] >= lab.START) & (e.dir * tr[e.i] > .9)].reset_index(drop=True)
    ref = b["c"][e.i]
    e["sl"] = ref - e.dir * np.maximum((ref - e.sl) * e.dir, 3 * a[e.i])
    return e, a, tr


def rand(b, tf, a, tr, seed):
    lo = max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START)))
    i = np.sort(np.random.default_rng(seed).integers(lo, len(b["c"]) - 200, 6000))
    i = i[np.abs(tr[i]) > .9]
    d = np.sign(tr[i]).astype(int)
    return pd.DataFrame(dict(i=i, dir=d, sl=b["c"][i] - d * 3 * a[i]))


def job(sym):
    k, out = lab.MAJORS.index(sym), {}
    b = lab.bars(sym, "1h")
    e, a, tr = signals(b, "1h")
    for tl in (5, 7):
        out["1h", "A", tl] = lab.simulate(b, e, SLOW(tl))
        out["1h", "random", tl] = lab.simulate(b, rand(b, "1h", a, tr, 100 + k), SLOW(tl))
    for tf in ("15m", "5m"):                                                     # the 1h signal on faster candles
        q = lab.bars(sym, tf)
        x = lab.htf(q, "1h"); a1 = lab.up(lab.atr(x["h"], x["l"], x["c"]), x["map"])
        j = np.searchsorted(q["t"], b["t"][e.i] + lab.STEP["1h"]) - 1             # the candle that closes with the 1h candle
        out[tf, "A", 7] = lab.simulate(q, e.assign(i=j), SLOW(7), a1)
        del q, x
    for tf in ("30m", "2h"):
        q = lab.bars(sym, tf)
        e2, a2, tr2 = signals(q, tf)
        out[tf, "A", 5] = lab.simulate(q, e2, SLOW(5))
        out[tf, "random", 5] = lab.simulate(q, rand(q, tf, a2, tr2, 200 + k), SLOW(5))
    return out


def cut_test(sym="ETHUSDT", cuts=8):
    b = lab.bars(sym, "1h"); full, *_ = signals(b, "1h"); bad = n = 0
    for c in np.random.default_rng(5).integers(30_000, len(b["c"]) - 10, cuts):
        s = {k: (v[:c] if isinstance(v, np.ndarray) else v) for k, v in b.items()}
        p, *_ = signals(s, "1h")
        f = full[full.i < c].reset_index(drop=True)
        n += len(f); bad += len(f) != len(p) or not np.allclose(f.to_numpy(float), p.to_numpy(float), rtol=1e-9)
    print(f"cut-off test {sym}: {cuts} cuts, {n} signals compared, {bad} cuts with a difference")


if __name__ == "__main__":
    cut_test()
    res = lab.pmap(job, lab.MAJORS, 2)
    T = {k: pd.concat([r[k] for r in res], ignore_index=True) for k in res[0]}
    for k, v in T.items():
        tf, who, tl = k
        name = f"{tf} {'1h setup A at market' if who == 'A' and tf in ('5m', '15m') else 'setup A at market' if who == 'A' else 'random'} T1, stop 3 trail {tl}"
        tr = lab.one_at_a_time(v)
        s = lab.trial(FAM, name, tr, dict(tf=tf, who=who, trail=tl, filter="T1"))
        show("", tr)
        if who == "A" and (tf, "random", tl) in T:
            r = T[tf, "random", tl]
            for nm, w in (("all", lambda z: z), ("2020-22", lambda z: z[z.t < Y23]), ("2023-24", lambda z: z[z.t >= Y23])):
                q = [lab.diff(w(v[v.dir == d]), w(r[r.dir == d])) for d in (1, -1)]
                print(f"      over random T1, {nm}: long {q[0]['diff']:+.3f} [{q[0]['lo']:+.3f},{q[0]['hi']:+.3f}]  short {q[1]['diff']:+.3f} [{q[1]['lo']:+.3f},{q[1]['hi']:+.3f}]")
        if who == "A" and tl == 7:
            print("      per coin:", tr[tr.filled & (tr.why != "END")].groupby("sym").net.agg(["size", "mean"]).round(2).T.to_dict("list"))
