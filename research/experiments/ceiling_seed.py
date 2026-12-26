"""Is the headline model result luck of one random seed?   python experiments/ceiling_seed.py

Refits the 1-day tree model on 1h candles twice, with another seed and with clearly smaller trees, and trades the
strongest 10% exactly as before (3 ATR stop, 5 ATR trail, 1h ATR).
"""
from ceiling_model import *
from ceiling_shift import *


def variant(k):
    kw = dict(max_leaf_nodes=15, max_iter=200, learning_rate=.03, min_samples_leaf=1000) if k == "other seed" else dict(max_leaf_nodes=6, max_iter=250, learning_rate=.04, min_samples_leaf=2000)
    return HistGradientBoostingRegressor(l2_regularization=50, max_features=.3, max_bins=64, early_stopping=False, random_state=77, **kw)


if __name__ == "__main__":
    M = {s: matrix(s, "1h") for s in lab.MAJORS}; Yy = {s: outcomes(b, a)[:, 1] for s, (b, a, X) in M.items()}
    k = {s: np.arange(lab.WARMUP["1h"], len(M[s][1]), 5) for s in M}; X = np.concatenate([M[s][2][k[s]] for s in M]); Y = np.concatenate([Yy[s][k[s]] for s in M]); t = np.concatenate([M[s][0]["t"][k[s]] for s in M])
    D = prepared("1h", "1h")
    for nm in ("other seed", "smaller trees"):
        Z = {s: dict(t=M[s][0]["t"], p=np.full(len(M[s][1]), np.nan)) for s in M}
        for y in YEARS:
            q = (t + HORIZONS["1d"] + GAP <= year_start(y)) & np.isfinite(Y); m = variant(nm).fit(np.concatenate([X[q], X[q] * FLIP]), np.concatenate([Y[q], -Y[q]]))
            for s in M:
                j = np.flatnonzero((Z[s]["t"] >= year_start(y)) & (Z[s]["t"] < year_start(y + 1)) & (np.arange(len(M[s][1])) >= lab.WARMUP["1h"]))
                if len(j):
                    Z[s]["p"][j] = odd(m, M[s][2][j])
        thr = thresholds(Z, "p", .90); ev = {s: signals(Z[s], M[s][0], M[s][1], "p", thr) for s in M}
        tr = lab.one_at_a_time(pd.concat([lab.simulate(M[s][0], ev[s], TRAIL) for s in M])); r = lab.trial("ceiling", f"1h trees_1d top 10% trail, {nm}", tr, dict(kind=nm))
        print("      ", sides(tr), list(r["by_year"].values())); shift_test("       " + nm, {s: (M[s][0]["t"][ev[s].i.to_numpy()] + HOUR, ev[s].dir.to_numpy()) for s in M}, D, n=100)
