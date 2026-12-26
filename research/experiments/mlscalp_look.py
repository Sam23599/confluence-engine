"""How good are the walk-forward predictions? Rank correlation by year, and what follows the strongest ones (no trading yet).

Errors treat each calendar week as one observation. "fast fall" = close[4h ago] - close >= 1 daily ATR in a strict daily uptrend.
"""
from mlscalp_data import *


def rank_corr(p, y, t):
    k = np.isfinite(p) & np.isfinite(y); p, y, t = p[k], y[k], t[k]
    z = lambda x: (lambda r: (r - r.mean()) / r.std())(pd.Series(x).rank().to_numpy())
    q = z(p) * z(y); ic = q.mean(); _, inv = np.unique(t // lab.WEEK, return_inverse=True)
    return ic, ic / (np.sqrt((np.bincount(inv, q - ic) ** 2).sum()) / len(q))


if __name__ == "__main__":
    P, Y, R, t, F = {}, [], {}, [], []
    for s in lab.MAJORS:
        z = load(s, "t", "Y", "T", "X", "names", *[f"R{a}{q}" for a in "LS" for q in HOLD]); p = np.load(os.path.join(TMP, f"pred_{s}.npz"))
        k = np.arange(int(np.searchsorted(z["t"], lab.START)), len(z["t"]), 3); k = k[np.isfinite(p["trees4"][k])]          # every 15 minutes
        for c in p.files: P.setdefault(c, []).append(p[c][k])
        for c in z:
            if c[0] == "R": R.setdefault(c, []).append(z[c][k])
        Y.append(z["Y"][k]); t.append(z["t"][k]); F.append((z["T"][k] == 1) & (z["X"][k][:, z["names"].index("mv_4h")] <= -1))
    P = {c: np.concatenate(v) for c, v in P.items()}; R = {c: np.concatenate(v) for c, v in R.items()}
    Y, t, F = np.concatenate(Y), np.concatenate(t), np.concatenate(F); yr = pd.to_datetime(t, unit="ms").year.to_numpy()
    print("candles", len(t), " share in a fast fall", f"{100 * F.mean():.2f}%")
    for m in ("trees", "ridge"):
        for j, q in enumerate(HOLD):
            p = P[f"{m}{q}"]; ic, tv = rank_corr(p, Y[:, j], t); by = " ".join(f"{rank_corr(p[yr == y], Y[yr == y, j], t[yr == y])[0]:+.3f}" for y in range(2020, 2025))
            print(f"\n{m} {q}h: rank corr {ic:+.3f} (t {tv:+.1f})  by year {by}")
            rk = np.empty(len(p))
            for y in range(2020, 2025): rk[yr == y] = pd.Series(p[yr == y]).rank(pct=True)                               # strength within the year
            for a, side in (("L", 1), ("S", -1)):
                w = rk if side == 1 else 1 - rk; out = []
                for lo, hi in ((0, .002), (.002, .005), (.005, .01), (.01, .03), (.03, .1), (.1, .5)):
                    g = (w <= 1 - lo) & (w > 1 - hi); r = R[f"R{a}{q}"][g]
                    out.append(f"{100 * lo:g}-{100 * hi:g}%: move {np.nanmean(side * Y[g, j]):+.2f} R {np.nanmean(r):+.2f} ff {100 * F[g].mean():.0f}%")
                print("   ", "buy " if side == 1 else "sell", " | ".join(out), f"| all R {np.nanmean(R[f'R{a}{q}']):+.2f}", flush=True)
