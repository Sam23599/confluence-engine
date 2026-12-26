"""On top of the fall, not instead of it. Trades of the plain rule at 0.8 (strict daily uptrend, already counted, 5m): which readings still
matter once the size of the fall is known, and which readings does the 1-hour model use there?

Each line: result (capped at +4 R) = a + b x fall size + c x reading, both in standard deviations, t-values by weeks, for both halves.
49 readings are tried: about 2-3 pass t = 2 in one half by luck, hardly any passes t = 1.5 in both halves with the same sign.
"""
from mlscalp_check import *
from mlscalp_fit import ols


def rows(rule, T=None):
    T = T or Table("5m"); L = []; N = load("BTCUSDT", "names")["names"]
    for d, i in T.take(rule):
        a = load(d["sym"], "t", "X"); p = np.load(os.path.join(TMP, f"pred_{d['sym']}.npz")); k = np.searchsorted(a["t"], d["t"][i])
        L.append(pd.DataFrame(a["X"][k], columns=N).assign(sym=d["sym"], t=d["t"][i], net=d["net"][i], fall=S0(d)[i], m1=p["trees1"][k], m4=p["trees4"][k]))
    return pd.concat(L, ignore_index=True), N


if __name__ == "__main__":
    q, N = rows(lambda d: UP(d) & (S0(d) >= .8)); y = pd.to_datetime(q.t, unit="ms").dt.year.to_numpy(); v = np.minimum(q.net, 4).to_numpy()
    z = lambda x: (x - x.mean()) / (x.std() + 1e-9); q["vol_15m"], q["vol_1h"], q["vol_4h"] = (np.log2(q[c].clip(.1, 64)) for c in ("vol_15m", "vol_1h", "vol_4h")); q["d_pct"] = np.log(q.d_pct)
    def inc(x, k): w, t = ols(np.column_stack([z(q.fall[k]), z(np.clip(x[k], *np.nanpercentile(x[k], [1, 99])).fillna(x[k].median()))]), v[k], np.unique(q.t[k] // lab.WEEK, return_inverse=True)[1]); return w[2], t[2]
    A, B, C_ = np.ones(len(q), bool), y <= 2022, y >= 2023; L = [(n, *inc(q[n], A), *inc(q[n], B), *inc(q[n], C_)) for n in N + ["m1", "m4"]]
    L.sort(key=lambda r: -np.sign(r[4] * r[6]) * min(abs(r[4]), abs(r[6]))); print("extra effect once the size of the fall is known (R per standard deviation):")
    for r in L[:18]: print(f"   {r[0]:9s} all {r[1]:+.3f} (t {r[2]:+.1f})   2020-22 {r[3]:+.3f} (t {r[4]:+.1f})   2023-24 {r[5]:+.3f} (t {r[6]:+.1f})")
    # what drives the 1-hour model inside these falls: stepwise copy of its prediction
    P = z(q.m1).to_numpy(); G = np.column_stack([z(q[n].fillna(q[n].median()).clip(*np.nanpercentile(q[n], [1, 99]))) for n in N]); pick = []
    for _ in range(7):
        b = max((np.corrcoef(np.column_stack([G[:, pick + [j]], np.ones(len(P))]) @ np.linalg.lstsq(np.column_stack([G[:, pick + [j]], np.ones(len(P))]), P, rcond=None)[0], P)[0, 1], j) for j in range(len(N)) if j not in pick); pick.append(b[1])
        w = np.linalg.lstsq(np.column_stack([G[:, pick], np.ones(len(P))]), P, rcond=None)[0]; print(f"   copy of the 1h model with {len(pick)}: corr {b[0]:.2f} ", " ".join(f"{N[j]} {a:+.2f}" for j, a in zip(pick, w)))
