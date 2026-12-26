"""Main edition, step 1: each entry module on its own, first with one common exit plan, then with its own exits. How much do
they overlap and move together, and what do random entries with the 4h trend make with the same plan and as many trades?

    python experiments/combine_modules.py
"""
from combine_core import *

NAMES = ["BO20", "DEEP", "BO120", "SCORE", "POS7", "POS30", "EDGE"]
place_leave = lambda key, z: (lambda K: np.where(K[key] < 1 - z, 1, np.where(K[key] > z, -1, 0)).astype(np.int8))
OWN = {"BO120": dict(stop=4, trail=10), "SCORE": dict(stop=5, trail=0, leave=30), "POS7": dict(stop=5, trail=0, leave=place_leave("p7", .65)),
       "POS30": dict(stop=5, trail=0, leave=place_leave("p30", .65)), "EDGE": dict(stop=4, trail=7)}


def overlap(R):
    """Share of the row's trades that were opened while a trade of the column, same direction, was open or opened with it."""
    M = pd.DataFrame(index=R, columns=R, dtype=float)
    for a in R:
        for b in R:
            hit = n = 0
            for s in lab.MAJORS:
                x, y = R[a][0], R[b][0]; x, y = x[x.sym == s], y[y.sym == s]
                f, e, d = y.fill_i.to_numpy(), y.exit_i.to_numpy(), y.dir.to_numpy()
                k = np.searchsorted(f, x.fill_i.to_numpy(), side="right") - 1
                hit += ((k >= 0) & (e[k] >= x.fill_i.to_numpy()) & (d[k] == x.dir.to_numpy())).sum(); n += len(x)
            M.loc[a, b] = hit / n
    return M


if __name__ == "__main__":
    print("one common plan: stop 3, trail 8, no target"); R = {}
    for m in NAMES:
        R[m] = run([m]); show(f"{m} alone 3/8", *R[m], dict(modules=m, stop=3, trail=8))
    print("own exits"); Q = {}
    for m, p in OWN.items():
        Q[m] = run([m], **p); show(f"{m} alone own exits", *Q[m], dict(modules=m, own=True, **{k: (v if np.isscalar(v) else "place .35/.65") for k, v in p.items()}))
    print("\nrandom entries with the full 4h trend, stop 3 trail 8, as many trades as the module (10 draws)")
    for m in ("BO20", "DEEP", "SCORE"):
        Y, o, p = matched(len(ok(R[m][0])))
        print(f"  like {m:6s} n={Y.n.mean():5.0f} win={Y.win.mean():4.1f} net={Y.net.mean():+.3f} (draws {Y.net.min():+.2f}..{Y.net.max():+.2f}) PF={Y.pf.mean():.2f} R/y={Y.R_year.mean():5.1f} ({Y.R_year.min():.1f}..{Y.R_year.max():.1f}) "
              f"Sharpe={Y.sharpe.mean():.2f} ({Y.sharpe.min():.2f}..{Y.sharpe.max():.2f}) fall={Y.fall_all.mean():.0f} R/fall={Y.ratio.mean():.2f} in {100 * Y.time_in.mean():.0f}% L {Y.long.mean():+.2f} S {Y.short.mean():+.2f}")
    print("\nshare of the row's trades opened while the column's trade in the same direction was open (3/8 plan)"); print(overlap(R).round(2).to_string())
    W = pd.DataFrame({**{m: weekly(R[m][1]).sum(0) for m in NAMES}, **{m + "*": weekly(Q[m][1]).sum(0) for m in OWN}})
    print("\ncorrelation of weekly results, all coins together (* = own exits)"); print(W.corr().round(2).to_string())
