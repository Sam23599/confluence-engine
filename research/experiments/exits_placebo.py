"""Placebo test of the whole chain (signals, fills, exits): on prices without any trend every plan must earn nothing before costs.

    python exits_placebo.py

Each 1-hour candle is turned upside down or left alone by a coin toss. Volatility and its clusters stay, trends and drift go.
Signals, ATRs and the 4h trend are rebuilt on that series. A plan that still shows a gross profit would point to a bug
or to look-ahead in this bench. Not a strategy test, so nothing is registered.
"""
import numpy as np
import exits_bench as X, lab
from exits_final import PLANS


def coin_toss(sym, seed):
    C = X.Coin(sym, "1h")
    b = C.b; pc = np.concatenate([[b["o"][0]], b["c"][:-1]])
    ro, rh, rl, rc = (np.log(b[k] / pc) for k in "ohlc")
    s = np.random.default_rng(seed).choice([1.0, -1.0], len(pc))
    ro, rc, rh, rl = s * ro, s * rc, np.where(s > 0, rh, -rl), np.where(s > 0, rl, -rh)
    base = np.concatenate([[0.0], np.cumsum(rc - 0.5 * rc.var())[:-1]])        # small correction so that the price itself has no drift
    for k, r in zip("ohlc", (ro, rh, rl, rc)):
        b[k] = 100 * np.exp(base + r)
    one = np.ones(len(pc)); z = lab.htf({**b, "v": one, "qv": one, "n": one, "tb": one}, "4h"); hc = z["c"]
    e20, e50, e200 = (lab.ema(hc, n) for n in (20, 50, 200))
    C.tr4 = lab.up((np.sign(hc - e50) + np.sign(e20 - e50) + np.sign(hc - e200)) / 3, z["map"])
    C.atr["chart"] = C.atr["1h"] = lab.atr(b["h"], b["l"], b["c"]); C._ema, C._don = {}, {}
    return C


if __name__ == "__main__":
    out = {}
    for seed in range(12):
        for s in lab.MAJORS:
            C = coin_toss(s, 100 * seed + lab.MAJORS.index(s))
            for kind in ("trend", "random"):
                ev = C.entries(kind)
                for n, p in PLANS.items():
                    t = lab.one_at_a_time(C.trades(ev, p)); t = t[t.filled & (t.why != "END")]
                    out.setdefault((kind, n), []).append(t.gross.to_numpy())
    for (kind, n), g in out.items():
        g = np.concatenate(g)
        print(f"{kind:7s} {n:50s} n={len(g):6d} gross {g.mean():+.4f} +- {g.std() / np.sqrt(len(g)):.4f}  win {100 * (g > 0).mean():.1f}%")
