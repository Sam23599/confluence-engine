"""Can five readings stand in for the tree model?   python experiments/ceiling_distil.py trees_1d|trees_4h|trees_3d

Picks readings one at a time so that a straight-line score copies the walk-forward tree predictions of 2020-2022 as well
as possible, then checks the score on 2023-2024. A reading may enter as its value or only as its sign.
Then trades the strongest 10% of the score with 3 ATR stop and 5 ATR trail, on 1h exits.
"""
import sys
from ceiling_skill import *
from ceiling_ic import load

if __name__ == "__main__":
    col = sys.argv[1]; h = col[-2:]; Z = load("1h"); j = list(HORIZONS).index(h)
    P, F, Y, T = [], [], [], []
    for s in lab.MAJORS:
        b, a, X = matrix(s, "1h"); k = np.arange(int(np.searchsorted(b["t"], lab.START)), len(a), 5); k = k[np.isfinite(Z[s][col][k])]
        P.append(Z[s][col][k]); F.append(X[k][:, :N_DIR]); Y.append(Z[s]["Y"][k, j]); T.append(b["t"][k])
    P, F, Y, T = map(np.concatenate, (P, F, Y, T)); F = np.nan_to_num(F); yr = pd.to_datetime(T, unit="ms").year.to_numpy()
    sd = F.std(0); G = np.concatenate([np.clip(F / sd, -3, 3), np.sign(F)], 1); names = [k for k in NAMES[:N_DIR]] + ["sign " + k for k in NAMES[:N_DIR]]
    A, B = yr <= 2022, yr >= 2023; pick = []
    for step in range(5):
        best = None
        for c in range(G.shape[1]):
            if c in pick or c % N_DIR in [q % N_DIR for q in pick]:
                continue
            M = G[A][:, pick + [c]]; w = np.linalg.lstsq(M, P[A], rcond=None)[0]; r = np.corrcoef(M @ w, P[A])[0, 1]
            if best is None or r > best[0]:
                best = (r, c, w)
        pick.append(best[1]); w = best[2]; S = G[:, pick] @ w
        print(f"{step + 1} readings: copies the trees at corr {best[0]:.2f} (2023-24: {np.corrcoef(S[B], P[B])[0, 1]:.2f}); rank corr with the outcome "
              f"2020-22 {rank_corr(S[A], Y[A], T[A])[0]:+.3f} (trees {rank_corr(P[A], Y[A], T[A])[0]:+.3f})  2023-24 {rank_corr(S[B], Y[B], T[B])[0]:+.3f} (trees {rank_corr(P[B], Y[B], T[B])[0]:+.3f})")
    print("score =", " ".join(f"{v / (sd[c % N_DIR] if c < N_DIR else 1):+.4f}*{names[c]}" for v, c in zip(w, pick)), "  (values capped at 3 sd:", {names[c]: round(3 * float(sd[c]), 2) for c in pick if c < N_DIR}, ")")
    lim = np.quantile(np.abs(S[A]), .90); print(f"threshold (strongest 10% of 2020-22): {lim:.4f}")
    base = base_table("1h", "1h")
    def entries_of(s, q=1.0):
        b, a, X = matrix(s, "1h"); f = np.nan_to_num(X[:, :N_DIR]); g = np.concatenate([np.clip(f / sd, -3, 3), np.sign(f)], 1)[:, pick] @ w
        i = np.flatnonzero((b["t"] >= lab.START) & (np.arange(len(a)) >= lab.WARMUP["1h"]) & (np.abs(g) >= lim * q) & np.isfinite(a))
        return b["t"][i] + b["step"], np.sign(g[i]).astype(int)
    test(f"1h five-reading copy of {col}, 1h exits", entries_of, base, src="1h", readings=[names[c] for c in pick])
