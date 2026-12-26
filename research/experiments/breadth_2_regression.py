"""Breadth 2: which market readings say something about the bounce once the coin's own fall is known?
Least squares of the trade result (net R) on own fall plus one context at a time, then on all of them together. Every falling candle is a
row; errors are clustered by calendar week over all coins. Other coins than Bitcoin and Ethereum, own daily trend up, 4h fall >= 0.5."""
from breadth_lib import *


def ols(t, cols, y="net"):
    X = t[cols].to_numpy(float); ok_ = np.isfinite(X).all(1); X, Y, w = X[ok_], t[y].to_numpy(float)[ok_], (t.t.to_numpy() // lab.WEEK)[ok_]
    X = (X - X.mean(0)) / X.std(0); A = np.column_stack([np.ones(len(X)), X]); XtX = np.linalg.inv(A.T @ A); b = XtX @ A.T @ Y; e = Y - A @ b
    _, g = np.unique(w, return_inverse=True); S = np.column_stack([np.bincount(g, A[:, k] * e) for k in range(A.shape[1])])
    V = XtX @ (S.T @ S) @ XtX * (S.shape[0] / (S.shape[0] - 1)); return b[1:], b[1:] / np.sqrt(np.diag(V))[1:], len(X), S.shape[0]


def table(t, ctx, title):
    print(f"\n{title}: change in net R per one standard deviation (t value); rows {len(t)}")
    halves = {"all": t, "20-22": t[t.yr <= 2022], "23-24": t[t.yr >= 2023]}
    for c in ctx:
        s = []
        for nm, h in halves.items():
            b, tv, n, w = ols(h, ["f4", c]); s.append(f"{nm}: own fall {b[0]:+.3f} ({tv[0]:+.1f})  {c} {b[1]:+.3f} ({tv[1]:+.1f})")
        print(f"  {c:7s}", " | ".join(s), f"corr with own fall {t['f4'].corr(t[c]):+.2f}")


if __name__ == "__main__":
    d = load(); d = d[d.filled]; d["excess1"] = d.f1 - d.B_f1; d["m50s"] = d.m50 / d.nc
    d["B_last1h"] = d.B_f1; d["n50s"] = d.n50 / d.nc; d["n100s"] = d.n100 / d.nc
    alts = ~d.sym.isin(["BTCUSDT", "ETHUSDT"]); up = d["T"] == 1
    ctx = ["B_f4", "E_f4", "B_f2", "B_f1", "ex4", "res4", "beta", "n50s", "n75s" if "n75s" in d else "share", "n100s", "m50s", "B_T", "E_T", "B_up", "up", "f1", "B_dp", "dp"]
    for lo in (.5, .8):
        t = d[alts & up & (d.f4 >= lo)]; table(t, ctx, f"own trend up, 4h fall >= {lo}")
        cols = ["f4", "f1", "B_f4", "B_f1", "n75", "B_T", "B_up", "up"]
        for nm, h in (("all", t), ("20-22", t[t.yr <= 2022]), ("23-24", t[t.yr >= 2023])):
            b, tv, n, w = ols(h, cols); print("  together", nm, " ".join(f"{c}:{x:+.3f}({v:+.1f})" for c, x, v in zip(cols, b, tv)), f"rows {n} weeks {w}")
    lab.trial(FAM, "5m regression sample: alts, day up, f4>=0.5", lab.one_at_a_time(d[alts & up & (d.f4 >= .5)]), dict(note="context regression", contexts=ctx))
