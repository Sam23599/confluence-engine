"""Second look at the futures gap: does it add anything once the size of the fall is known?  python -m experiments.flush_basis2
Found later: the weights (1 / candles in the same 4 hours) are only known afterwards, so the t values here are not reliable. The conclusion rests on
flush_rules.py and flush_mix.py, which use no weights."""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, candidates as C
from experiments.flush_basis import gap


def falls(sym, where="discovery", least=.75):
    b, raw, g = gap(sym, where); c = b["c"]
    D, U, T = C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), C.atr1h(b), C.ind(b, "1d", C.daily_up)
    f = (lab.shift(c, 48) - c) / D; pc = 100 * D / c
    lowest = pd.Series(g).rolling(12, min_periods=6).min().to_numpy()
    i = np.flatnonzero((f >= least) & np.isfinite(U) & np.isfinite(T) & np.isfinite(g) & np.isfinite(lowest)); i = i[(i >= lab.WARMUP["5m"]) & (b["t"][i] >= lab.START)]
    ev = pd.DataFrame(dict(i=i, dir=1, sl=c[i] - 1.5 * U[i], fall=f[i], T=T[i], gap=g[i] / pc[i], low=lowest[i] / pc[i], gap_pct=g[i], low_pct=lowest[i]))
    return lab.simulate(b, ev, lab.Exits(0, 0, 0, max_bars=48), U)


def ols(d, cols):
    """net on the columns, errors clustered by week, every closing 5-minute candle weighted by 1 / candles in its coin-episode (same 4 hours)"""
    ep = d.sym + (d.t // (4 * 3_600_000)).astype(str); w = 1 / ep.map(ep.value_counts()).to_numpy()
    X = np.column_stack([np.ones(len(d))] + [d[c] for c in cols]); y = d.net.to_numpy(); A = (X * w[:, None]).T @ X; be = np.linalg.solve(A, (X * w[:, None]).T @ y); e = (y - X @ be) * w
    k = d.t.to_numpy() // lab.WEEK; _, inv = np.unique(k, return_inverse=True); G = np.zeros((inv.max() + 1, X.shape[1])); np.add.at(G, inv, X * e[:, None]); V = np.linalg.solve(A, G.T @ G) @ np.linalg.inv(A)
    return be, be / np.sqrt(np.diag(V))


if __name__ == "__main__":
    d = pd.concat(lab.pmap(falls, lab.MAJORS, 5), ignore_index=True); d["year"] = pd.to_datetime(d.t, unit="ms").dt.year
    d["lgap"] = -np.clip(d.gap, -.2, .05); d["llow"] = -np.clip(d.low, -.4, .05); d["back"] = np.clip(d.gap - d.low, 0, .3); d["f"] = np.minimum(d.fall, 3)
    print("correlation of fall with gap and with the lowest gap of the last hour:", d[["f", "lgap", "llow", "back"]].corr().iloc[0].round(2).to_dict())
    for nm, m in (("daily up", d["T"] == 1), ("mixed", d["T"] == 0), ("daily down", d["T"] == -1), ("up or mixed", d["T"] >= 0)):
        for least in (.75, 1.25):
            q = d[m & (d.fall >= least)]
            for cols in (["f"], ["f", "lgap"], ["f", "llow"], ["f", "llow", "back"]):
                b, t = ols(q, cols); print(f"{nm:12s} fall >= {least}: " + "  ".join(f"{c} {x:+.2f} (t {y:+.1f})" for c, x, y in zip(["const"] + cols, b, t)))
