"""Refit the 1h tree model on fewer readings.   python experiments/ceiling_ablate.py 1h 4h,1d

Shuffling a reading can mislead when readings overlap, so this refits from scratch without it (or with only a few) and
reports the walk-forward rank correlation again. Also reports BTC rows and the other coins separately.
"""
import sys
from ceiling_model import *

BTC = [k for k in NAMES if k.startswith("btc_")]
SETS = {
    "all": NAMES,
    "without btc_mom_1d": [k for k in NAMES if k != "btc_mom_1d"],
    "without btc_mom_1d and mom_1d": [k for k in NAMES if k not in ("btc_mom_1d", "mom_1d", "rs_1d")],
    "without any bitcoin reading": [k for k in NAMES if k not in BTC and not k.startswith("rs_")],
    "only btc_mom_1d": ["btc_mom_1d"],
    "only bitcoin readings": BTC,
}


def table(tf, step):
    P = []
    for i, s in enumerate(lab.MAJORS):
        b, a, X = matrix(s, tf); Y = outcomes(b, a); k = np.arange(lab.WARMUP[tf], len(a), step)
        P.append((X[k], Y[k], b["t"][k], np.full(len(k), i)))
    return [np.concatenate(q) for q in zip(*P)]


def walk(X, Y, t, j, ms, cols, make=trees):
    ix = [NAMES.index(c) for c in cols]; F = FLIP[ix]; p = np.full(len(t), np.nan)
    for y in range(2020, 2025):
        k = (t + ms + GAP <= year_start(y)) & np.isfinite(Y[:, j]); A, v = X[k][:, ix], Y[k, j]
        m = make().fit(np.concatenate([A, A * F]), np.concatenate([v, -v]))
        q = (t >= year_start(y)) & (t < year_start(y + 1)); Z = X[q][:, ix]
        p[q] = (m.predict(Z) - m.predict(Z * F)) / 2
    return p


if __name__ == "__main__":
    tf, hs = sys.argv[1], sys.argv[2].split(",")
    X, Y, t, coin = table(tf, STRIDE[tf]); yr = pd.to_datetime(t, unit="ms").year.to_numpy()
    for h in hs:
        j = list(HORIZONS).index(h)
        for nm, cols in SETS.items():
            p = walk(X, Y, t, j, HORIZONS[h], cols); f = lambda k: rank_corr(p[k], Y[k, j], t[k])[0]
            ic, tv = rank_corr(p, Y[:, j], t)
            print(f"{tf} {h} {nm:32s} corr {ic:+.4f} (t {tv:+.1f}) years", " ".join(f"{f(yr == y):+.3f}" for y in range(2020, 2025)),
                  f" BTC {f(coin == 0):+.3f}  others {f(coin != 0):+.3f}", flush=True)
