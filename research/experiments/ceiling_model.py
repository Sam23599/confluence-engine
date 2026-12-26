"""Walk-forward models: how well can ~75 readings together predict the next 4 hours, 1 day and 3 days?

    python experiments/ceiling_model.py 1h|15m        fits, prints rank correlations by year and coin, saves predictions

For each test year the models see only earlier years, minus a gap of 7 days plus the horizon. 2019 is predicted only to
set the first thresholds; results are for 2020-2024. Two models: boosted trees (conservative) and a ridge regression.
Both are forced to treat longs and shorts alike.
"""
import pickle, sys, time
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from ceiling_data import *

YEARS = [2019, 2020, 2021, 2022, 2023, 2024]
GAP = 7 * 24 * HOUR


def trees():
    return HistGradientBoostingRegressor(learning_rate=0.03, max_iter=200, max_leaf_nodes=15, min_samples_leaf=1000,
                                         l2_regularization=50, max_features=0.3, max_bins=64, early_stopping=False, random_state=5)


class Ridge:
    """Directional readings only, scaled, capped at 4 deviations, no constant."""
    def prep(self, X):
        return np.clip(np.nan_to_num(X[:, :N_DIR] / self.sd), -4, 4)
    def fit(self, X, y):
        self.sd = np.nanstd(X[:, :N_DIR], axis=0) + 1e-9
        Z = self.prep(X).astype(float)
        self.w = np.linalg.solve(Z.T @ Z + 0.3 * len(Z) * np.eye(N_DIR), Z.T @ y)
        return self
    def predict(self, X): return self.prep(X) @ self.w


def odd(m, X): return (m.predict(X) - m.predict(X * FLIP)) / 2


def main(tf):
    t0 = time.time()
    tr_X, tr_Y, tr_t = [], [], []
    for s in lab.MAJORS:
        b, a, X = matrix(s, tf); Y = outcomes(b, a)
        k = np.arange(lab.WARMUP[tf], len(a), STRIDE[tf])
        tr_X.append(X[k]); tr_Y.append(Y[k]); tr_t.append(b["t"][k])
        del X
    X, Y, t = np.concatenate(tr_X), np.concatenate(tr_Y), np.concatenate(tr_t); del tr_X
    print(tf, "training rows", X.shape, f"{time.time() - t0:.0f}s", flush=True)
    models = {}
    for y in YEARS:
        for j, (h, ms) in enumerate(HORIZONS.items()):
            k = (t + ms + GAP <= year_start(y)) & np.isfinite(Y[:, j])
            A, v = X[k], Y[k, j]
            models[y, h, "trees"] = trees().fit(np.concatenate([A, A * FLIP]), np.concatenate([v, -v]))
            models[y, h, "ridge"] = Ridge().fit(A, v)
        print(y, "fitted on", int(k.sum()), "rows", f"{time.time() - t0:.0f}s", flush=True)
    pickle.dump(models, open(f"{TMP}/models_{tf}.pkl", "wb"))
    del X, Y
    for s in lab.MAJORS:
        b, a, X = matrix(s, tf)
        P = {f"{m}_{h}": np.full(len(a), np.nan, "float32") for m in ("trees", "ridge") for h in HORIZONS}
        for y in YEARS:
            k = np.flatnonzero((b["t"] >= year_start(y)) & (b["t"] < year_start(y + 1)) & (np.arange(len(a)) >= lab.WARMUP[tf]))
            if len(k):
                Z = X[k]
                for h in HORIZONS:
                    P["trees_" + h][k] = odd(models[y, h, "trees"], Z)
                    P["ridge_" + h][k] = models[y, h, "ridge"].predict(Z)
        np.savez(f"{TMP}/pred_{tf}_{s}.npz", t=b["t"], Y=outcomes(b, a), **P)
        del X
    print("predictions saved", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
