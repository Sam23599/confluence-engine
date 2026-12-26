"""What separates the good entries from the bad ones inside a state? Every candle in the state, result of entering there with stop 1.5 U
and a time exit, minus the matched random entry on the same side.

    python experiments/mlscalp_within.py 1 4 0.8          buys, 4-hour exit, price at least 0.8 daily ATR below its level of 4 hours ago
    python experiments/mlscalp_within.py -1 4 low20       sells, 4-hour exit, close at most half a daily ATR above the 20-day low
    python experiments/mlscalp_within.py 1 4 high20       buys, 4-hour exit, close at most half a daily ATR below the 20-day high

For each reading: result in the lowest, middle and highest third, and the t-value of highest minus lowest, by halves. Weeks are the
unit of the error. 49 readings are looked at, so about 5 would pass t = 1.6 by luck alone: only agreement of both halves counts.
"""
import sys
from mlscalp_core import *


def tdiff(v, hi, lo, wk):
    """t of mean(hi) - mean(lo), weeks as clusters"""
    a, b = v[hi].mean(), v[lo].mean(); n = wk.max() + 1
    e = np.bincount(wk[hi], v[hi] - a, n) / hi.sum() - np.bincount(wk[lo], v[lo] - b, n) / lo.sum(); return (a - b) / np.sqrt((e ** 2).sum())


def state(side=1, hold=4, k=.8, cond=None):
    X, v, t, sy = [], [], [], []
    for s in lab.MAJORS:
        C = Coin(s, "5m")
        with np.errstate(invalid="ignore"): m = C.ok & (cond(C) if cond else side * C["mv_4h"] <= -k)
        r = every(C.b, C.U, hold, side) - C.yard(hold, side, STOP); m &= np.isfinite(r)
        X.append(C.X[m]); v.append(r[m]); t.append(C.t[m]); sy.append(np.full(m.sum(), s)); names = C.names
    return np.concatenate(X), np.concatenate(v), np.concatenate(t), np.concatenate(sy), names


if __name__ == "__main__":
    side, hold, k = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    cond = {"low20": lambda C: C["up_20d"] <= .5, "high20": lambda C: C["dd_20d"] >= -.5}.get(k)
    X, v, t, sy, names = state(side, hold, 0 if cond else float(k), cond); y = pd.to_datetime(t, unit="ms").year.to_numpy(); wk = np.unique(t // lab.WEEK, return_inverse=True)[1]; H1 = y <= 2022
    print(f"side {side} hold {hold}h state {k}: candles {len(v)}, weeks {wk.max() + 1}, edge over matched random {v.mean():+.3f}  (2020-22 {v[H1].mean():+.3f}, 2023-24 {v[~H1].mean():+.3f})")
    L = []
    for j, n in enumerate(names):
        x = X[:, j]; f = np.isfinite(x)
        if f.mean() < .8 or len(np.unique(x[f])) < 3: continue
        a, b = np.quantile(x[f], [1 / 3, 2 / 3]); lo, hi = f & (x <= a), f & (x >= b); mid = f & ~lo & ~hi
        if min(lo.sum(), hi.sum()) < 500: continue
        T = lambda h: tdiff(v, hi & h, lo & h, wk); L.append((n, v[lo].mean(), v[mid].mean() if mid.any() else np.nan, v[hi].mean(), T(np.ones(len(v), bool)), T(H1), T(~H1), a, b))
    L.sort(key=lambda r: -np.sign(r[5] * r[6]) * min(abs(r[5]), abs(r[6])))
    for r in L[:22]: print(f"  {r[0]:9s} low third {r[1]:+.3f}  mid {r[2]:+.3f}  high third {r[3]:+.3f}   t(high-low) {r[4]:+.1f}  2020-22 {r[5]:+.1f}  2023-24 {r[6]:+.1f}   cuts {r[7]:+.2f} {r[8]:+.2f}")
