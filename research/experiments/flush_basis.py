"""Round three, first question: does the gap between the perpetual future and the spot price tell good crash buys from bad ones?
When traders are liquidated their futures are sold at any price, so the future should drop below spot.

Decided before the first run (26 December 2026, 07:35):
- Main 2.3 and scalp 1.5 stay as they are, whatever comes out. A strong result is at most an option that is off by default.
- Strong = at least 0.10 R per trade better than the plain rule at a similar number of trades, t of the difference above 3 on
  discovery, and the same sign in 2025.
- Ten majors, discovery set only in this file. Every variant goes through lab.trial.

    python -m experiments.flush_basis          (from research/, needs get_futures.py)"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, candidates as C


def gap(sym, where="discovery"):
    """Future against spot at each 5-minute close, in %, minus its median of the last 24 hours."""
    b, f = lab.bars(sym, "5m", where), lab.bars(sym, "5m", "futures")
    k = np.searchsorted(f["t"], b["t"]); ok = (k < len(f["t"])); k = np.minimum(k, len(f["t"]) - 1); ok &= f["t"][k] == b["t"]
    raw = np.where(ok, 100 * (f["c"][k] / b["c"] - 1), np.nan)
    return b, raw, raw - pd.Series(raw).rolling(288, min_periods=144).median().shift(1).to_numpy()


def falls(sym, where="discovery", least=.75, stop=1.5, hold=48):
    """Every 5-minute close after a fall of at least `least` daily ATRs in 4 hours, with the outcome of buying it."""
    b, raw, g = gap(sym, where); c = b["c"]
    D, U, T = C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), C.atr1h(b), C.ind(b, "1d", C.daily_up)
    f = (lab.shift(c, 48) - c) / D
    i = np.flatnonzero((f >= least) & np.isfinite(U) & np.isfinite(T) & np.isfinite(g)); i = i[(i >= lab.WARMUP["5m"]) & (b["t"][i] >= lab.START)]
    ev = pd.DataFrame(dict(i=i, dir=1, sl=c[i] - stop * U[i], fall=f[i], T=T[i], raw=raw[i], gap=g[i], gapD=g[i] / (100 * D[i] / c[i])))
    return lab.simulate(b, ev, lab.Exits(0, 0, 0, max_bars=hold), U)


if __name__ == "__main__":
    d = pd.concat(lab.pmap(falls, lab.MAJORS, 5), ignore_index=True)
    print(len(d), "closes after a fall; gap in % at 5/25/50/75/95:", np.percentile(d.gap, [5, 25, 50, 75, 95]).round(3))
    d["fallbin"] = pd.cut(d.fall, [.75, 1, 1.25, 1.6, 99], labels=["0.75-1", "1-1.25", "1.25-1.6", "1.6+"]); q = d.gapD.quantile([1 / 3, 2 / 3]).to_numpy()
    d["gapbin"] = np.where(d.gapD <= q[0], "1 deep discount", np.where(d.gapD <= q[1], "2 middle", "3 none")); print("terciles of gap in daily ATRs", q.round(4))
    for T, nm in ((1, "daily up"), (0, "mixed"), (-1, "daily down")):
        for fb in d.fallbin.cat.categories:
            o = []
            for gb in ("1 deep discount", "2 middle", "3 none"):
                x = lab.one_at_a_time(d[(d["T"] == T) & (d.fallbin == fb) & (d.gapbin == gb)]); s = lab.trial("flush basis", f"{nm} fall {fb} gap {gb}", x, quiet=True)
                o.append(f"{gb}: n{s['n']:4d} {s.get('net', np.nan):+.3f} (t {s.get('t', np.nan):+.1f})" if s["n"] >= 5 else f"{gb}: n{s['n']}")
            print(f"{nm:10s} fall {fb:9s}", " | ".join(o))
