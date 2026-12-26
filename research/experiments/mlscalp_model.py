"""Walk-forward models as a microscope: what do 49 readings together say about the next 1, 2, 4 and 8 hours?

    python experiments/mlscalp_model.py            fits, saves predictions for every 5m candle of 2019-2024

For each test year the models see only earlier years, minus a gap of 7 days plus the horizon. 2019 is predicted only to set
the first thresholds. Training rows: every 7th candle (35 minutes), so every minute of the hour is covered. Longs and shorts
are not forced to be mirror images, because round one found that falls and spikes behave differently.
"""
import pickle, time
from sklearn.ensemble import HistGradientBoostingRegressor
from mlscalp_data import *

YEARS, GAP, STRIDE = [2019, 2020, 2021, 2022, 2023, 2024], 7 * 24 * HOUR, 7


def trees(seed=5, it=160):
    return HistGradientBoostingRegressor(learning_rate=.05, max_iter=it, max_leaf_nodes=15, min_samples_leaf=800, l2_regularization=50,
                                         max_features=.3, max_bins=128, early_stopping=False, random_state=seed)


class Ridge:
    """Readings scaled and capped at 4 deviations, missing = average."""
    def prep(self, X): return np.clip(np.nan_to_num((X - self.mu) / self.sd), -4, 4)
    def fit(self, X, y):
        self.mu, self.sd = np.nanmean(X, 0), np.nanstd(X, 0) + 1e-9
        Z = self.prep(X).astype(float); self.y0 = y.mean()
        self.w = np.linalg.solve(Z.T @ Z + .1 * len(Z) * np.eye(Z.shape[1]), Z.T @ (y - self.y0)); return self
    def predict(self, X): return self.prep(X) @ self.w + self.y0


def rows(syms=lab.MAJORS, stride=STRIDE, keep=None):
    X, Y, t = [], [], []
    for s in syms:
        z = load(s, "t", "X", "Y"); k = np.arange(lab.WARMUP["5m"], len(z["t"]), stride)
        if keep is not None: k = k[keep(z["X"][k])]
        X.append(z["X"][k]); Y.append(z["Y"][k]); t.append(z["t"][k])
    return np.concatenate(X), np.concatenate(Y), np.concatenate(t)


if __name__ == "__main__":
    t0 = time.time(); X, Y, t = rows(); names = load("BTCUSDT", "names")["names"]
    print("training rows", X.shape, f"{time.time() - t0:.0f}s", flush=True); M = {}
    for y in YEARS:
        for j, q in enumerate(HOLD):
            k = (t + q * HOUR + GAP <= year_start(y)) & np.isfinite(Y[:, j])
            M[y, q, "trees"], M[y, q, "ridge"] = trees().fit(X[k], Y[k, j]), Ridge().fit(X[k], Y[k, j])
        print(y, "fitted on", int(k.sum()), "rows", f"{time.time() - t0:.0f}s", flush=True)
    pickle.dump(M, open(os.path.join(TMP, "models.pkl"), "wb")); del X, Y
    for s in lab.MAJORS:
        z = load(s, "t", "X"); N = len(z["t"]); P = {f"{m}{q}": np.full(N, np.nan, "float32") for m in ("trees", "ridge") for q in HOLD}
        for y in YEARS:
            k = np.flatnonzero((z["t"] >= year_start(y)) & (z["t"] < year_start(y + 1)) & (np.arange(N) >= lab.WARMUP["5m"]))
            if len(k):
                for m in ("trees", "ridge"):
                    for q in HOLD: P[f"{m}{q}"][k] = M[y, q, m].predict(z["X"][k])
        np.savez(os.path.join(TMP, f"pred_{s}.npz"), **P)
    print("predictions saved", f"{time.time() - t0:.0f}s", flush=True)
