"""Which few readings carry the information? Straight-line fits inside "something is falling" candles, 2020-2022 only.

State: at least one of: down 0.4 daily ATR in 1h, 0.6 in 4h, 1.2 in 24h (any trend). Outcome: buy with stop 1.5 U and 4h exit, minus the
matched random buy, capped at +4 R. Coefficients are R per unit of the reading; t-values treat weeks as single observations.
Forward selection adds the reading that raises the average outcome of the best 10% of the score most, judged on held-out years.
"""
import sys
from mlscalp_core import *

CAND = {"f15": ("mv_15m", -1), "f1": ("mv_1h", -1), "f2": ("mv_2h", -1), "f4": ("mv_4h", -1), "f8": ("mv_8h", -1), "f24": ("mv_24h", -1), "f3d": ("mv_3d", -1), "f7d": ("mv_7d", -1),
        "b1": ("btc_1h", -1), "b4": ("btc_4h", -1), "b24": ("btc_24h", -1), "tr1d": ("tr_1d", 1), "btr1d": ("btc_tr_1d", 1), "tr4h": ("tr_4h", 1), "dpct": ("d_pct", 1), "drel": ("d_rel", 1), "ud": ("u_d", 1), "pos1": ("pos_1h", -1)}


def pool(hold=4, years=(2020, 2022), side=1):
    X, v, t = [], [], []
    for s in lab.MAJORS:
        C = Coin(s, "5m"); y = pd.to_datetime(C.t, unit="ms").year; m = C.ok & np.asarray((y >= years[0]) & (y <= years[1]))
        m &= (side * C["mv_1h"] <= -.4) | (side * C["mv_4h"] <= -.6) | (side * C["mv_24h"] <= -1.2)
        r = every(C.b, C.U, hold, side) - C.yard(hold, side, STOP); m &= np.isfinite(r)
        Z = np.stack([np.clip(C[c][m] * k, -4, 4) if n != "dpct" else np.clip(C[c][m], 0, 15) for n, (c, k) in CAND.items()] + [np.log2(np.clip(C["vol_15m"][m], .25, 16)), np.log2(np.clip(C["vol_1h"][m], .25, 16))], 1)
        X.append(Z); v.append(np.minimum(r[m], 4)); t.append(C.t[m])
    return np.nan_to_num(np.concatenate(X)), np.concatenate(v), np.concatenate(t)


NAMES = list(CAND) + ["v15", "v1h"]


def ols(X, v, wk):
    A = np.column_stack([np.ones(len(v)), X]).astype(float); G = np.linalg.pinv(A.T @ A); w = G @ (A.T @ v); e = v - A @ w
    S = np.zeros((wk.max() + 1, A.shape[1]))
    for j in range(A.shape[1]): S[:, j] = np.bincount(wk, A[:, j] * e, wk.max() + 1)
    se = np.sqrt(np.diag(G @ (S.T @ S) @ G)); return w, w / se


if __name__ == "__main__":
    for hold in (1, 4):
        X, v, t = pool(hold); wk = np.unique(t // lab.WEEK, return_inverse=True)[1]; y = pd.to_datetime(t, unit="ms").year.to_numpy()
        w, T = ols(X, v, wk); print(f"\nhold {hold}h, 2020-22: candles {len(v)}, weeks {wk.max() + 1}, mean {v.mean():+.3f}\n  all together:", " ".join(f"{n} {a:+.3f}(t{b:+.1f})" for n, a, b in zip(NAMES, w[1:], T[1:])))
        print("  one at a time:", " ".join(f"{n} {ols(X[:, [j]], v, wk)[0][1]:+.3f}(t{ols(X[:, [j]], v, wk)[1][1]:+.1f})" for j, n in enumerate(NAMES)))
        pick = []                                                                    # forward selection, each year predicted from the other two
        for step in range(6):
            best = None
            for j in range(len(NAMES)):
                if j in pick: continue
                q = pick + [j]; top = []
                for h in (2020, 2021, 2022):
                    a, b = y != h, y == h; c = ols(X[a][:, q], v[a], np.unique(wk[a], return_inverse=True)[1])[0]; p = X[b][:, q] @ c[1:]; top.append(v[b][p >= np.quantile(p, .9)].mean())
                if best is None or np.mean(top) > best[0]: best = (np.mean(top), j, top)
            pick.append(best[1]); c, tt = ols(X[:, pick], v, wk)
            print(f"  {step + 1}: best 10% earns {best[0]:+.3f} (2020-22 each held out: {' '.join(f'{z:+.2f}' for z in best[2])})  ", " ".join(f"{NAMES[k]} {a:+.3f}(t{b:+.1f})" for k, a, b in zip(pick, c[1:], tt[1:])), flush=True)
