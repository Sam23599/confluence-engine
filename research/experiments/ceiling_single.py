"""How much does each reading predict on its own?   python experiments/ceiling_single.py 1h

Walk-forward, one reading at a time, long/short symmetric. "rank" is the plain rank correlation (sign = direction:
+ follow it, - fade it); "shape" is what a small tree model gets out of the same reading, so it also finds bent shapes.
Printed for 2020-22 and 2023-24 separately.
"""
import sys
from ceiling_ablate import *


def small():
    return HistGradientBoostingRegressor(learning_rate=0.05, max_iter=60, max_leaf_nodes=6, min_samples_leaf=1500, l2_regularization=50,
                                         max_bins=48, early_stopping=False, random_state=5)


if __name__ == "__main__":
    tf = sys.argv[1]
    X, Y, t, coin = table(tf, STRIDE[tf] * 2); yr = pd.to_datetime(t, unit="ms").year.to_numpy()
    A, B = (yr >= 2020) & (yr <= 2022), yr >= 2023; rows = []
    for k in NAMES[:N_DIR]:
        x = X[:, NAMES.index(k)].astype(float); d = dict(reading=k)
        for h in HORIZONS:
            j = list(HORIZONS).index(h)
            d["rank " + h] = "%+.3f %+.3f" % (rank_corr(x[A], Y[A, j], t[A])[0], rank_corr(x[B], Y[B, j], t[B])[0])
            if h != "3d":
                p = walk(X, Y, t, j, HORIZONS[h], [k], small)
                d["shape " + h] = "%+.3f %+.3f" % (rank_corr(p[A], Y[A, j], t[A])[0], rank_corr(p[B], Y[B, j], t[B])[0])
        rows.append(d)
    print(pd.DataFrame(rows).to_string(index=False))
