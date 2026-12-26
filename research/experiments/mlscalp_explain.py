"""What are the strongest predictions made of? (1) Shuffle one group of readings at a time and see how much of the result of the
strongest 0.5% is lost. (2) Where the picks sit in the distribution of each reading (0 = lowest ever, 100 = highest, 50 = normal)."""
import pickle
from mlscalp_data import *
from mlscalp_model import Ridge                                  # needed to read the saved models

GROUPS = {"moves 15m-1h": ["mv_15m", "mv_30m", "mv_1h", "pos_1h"], "moves 2h-4h": ["mv_2h", "mv_4h", "dd_4h", "up_4h", "rv_4h"],
          "moves 8h-24h": ["mv_8h", "mv_12h", "mv_24h", "dd_24h", "up_24h"], "moves 3d-20d": ["mv_3d", "mv_7d", "dd_20d", "up_20d"],
          "1h averages+rsi": ["e20_1h", "e50_1h", "e200_1h", "tr_1h", "rsi_1h"], "4h averages+rsi": ["e20_4h", "e50_4h", "e200_4h", "tr_4h", "rsi_4h"],
          "1d averages+rsi": ["e20_1d", "e50_1d", "e200_1d", "tr_1d", "rsi_1d", "slope_1d"], "volatility": ["u_d", "d_pct", "d_rel"],
          "volume": ["vol_15m", "vol_1h", "vol_4h"], "bitcoin": ["btc_1h", "btc_4h", "btc_24h", "btc_tr_4h", "btc_tr_1d", "rel_4h", "rel_24h"], "clock": ["hour", "dow"]}

if __name__ == "__main__":
    M = pickle.load(open(os.path.join(TMP, "models.pkl"), "rb")); names = load("BTCUSDT", "names")["names"]
    X, R, t = [], {f"R{a}{q}": [] for a in "LS" for q in (1, 4)}, []
    for s in lab.MAJORS:
        z = load(s, "t", "X", *R); k = np.arange(int(np.searchsorted(z["t"], lab.START)), len(z["t"]) - 100, 5); k = k[np.isfinite(z["X"][k][:, names.index("mv_7d")])]
        X.append(z["X"][k]); t.append(z["t"][k])
        for c in R: R[c].append(z[c][k])
    X, t = np.concatenate(X), np.concatenate(t); R = {c: np.concatenate(v) for c, v in R.items()}; yr = pd.to_datetime(t, unit="ms").year.to_numpy()
    pct = np.stack([pd.Series(X[:, j]).rank(pct=True).to_numpy() * 100 for j in range(X.shape[1])], 1); rng = np.random.default_rng(3)
    for q in (1, 4):
        def top(shuf=None):
            out = {1: [], -1: []}
            for y in range(2020, 2025):
                k = np.flatnonzero(yr == y); Z = X[k]
                if shuf is not None: Z = Z.copy(); w = rng.permutation(len(k)); jj = [names.index(c) for c in shuf]; Z[:, jj] = Z[w][:, jj]
                p = M[y, q, "trees"].predict(Z)
                out[1].append(k[p >= np.quantile(p, .995)]); out[-1].append(k[p <= np.quantile(p, .005)])
            return {s: np.concatenate(v) for s, v in out.items()}
        ref = top(); g = lambda d: {s: np.nanmean(R[f"R{'L' if s == 1 else 'S'}{q}"][d[s]]) for s in d}
        r0 = g(ref); print(f"\n### {q}h trees, strongest 0.5%: buys {r0[1]:+.3f} R, sells {r0[-1]:+.3f} R (every candle counted). Result after shuffling:")
        L = [(n, g(top(c))) for n, c in GROUPS.items()]
        print("   buys :", " | ".join(f"{n} {r[1]:+.3f}" for n, r in sorted(L, key=lambda x: x[1][1])))
        print("   sells:", " | ".join(f"{n} {r[-1]:+.3f}" for n, r in sorted(L, key=lambda x: x[1][-1])), flush=True)
        for s in (1, -1):
            m = np.nanmedian(pct[ref[s]], 0); o = np.argsort(-np.abs(m - 50))[:18]
            print("   ", "buys " if s == 1 else "sells", "typical place:", " ".join(f"{names[j]}={m[j]:.0f}({np.nanmedian(X[ref[s], j]):+.2f})" for j in o))
