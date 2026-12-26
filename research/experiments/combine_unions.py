"""Main edition, step 2: which modules add to each other? One position per coin, any module may open it. Everything with the
same plan (stop 3, trail 8), so differences come from the entries only. Yardstick: random entries with the 4h trend, as many trades.

    python experiments/combine_unions.py
"""
from combine_core import *

SETS = [["BO20", "DEEP"], ["BO120", "DEEP"], ["BO20", "BO120", "DEEP"], ["EDGE", "DEEP"], ["BO20", "SCORE"], ["DEEP", "SCORE"],
        ["BO20", "DEEP", "SCORE"], ["BO20", "DEEP", "BO120", "SCORE", "POS7", "POS30", "EDGE"]]


def by_module(T):
    o = ok(T); g = o.groupby("mod").net.agg(["size", "mean", "sum"])
    return "  ".join(f"{ORDER[int(k)]} {int(r['size'])}x{r['mean']:+.2f}={r['sum'] / coin_years():.1f}/y" for k, r in g.iterrows())


def versus(T, E, n=10, side=0, **plan):
    """The rule minus its yardstick: net R per trade with a week-resampled range, and R per year, Sharpe, fall of the yardstick."""
    Y, o, _ = matched(len(ok(T)), n, side, **plan); d = lab.diff(T, o)
    return (f"yardstick n={Y.n.mean():.0f} win={Y.win.mean():.1f} net={Y.net.mean():+.3f} PF={Y.pf.mean():.2f} R/y={Y.R_year.mean():.1f} ({Y.R_year.min():.1f}..{Y.R_year.max():.1f}) Sharpe={Y.sharpe.mean():.2f} "
            f"({Y.sharpe.min():.2f}..{Y.sharpe.max():.2f}) R/fall={Y.ratio.mean():.2f} ({Y.ratio.min():.2f}..{Y.ratio.max():.2f}) | gap {d['diff']:+.3f} [{d['lo']:+.2f},{d['hi']:+.2f}] p={d['p_better']:.2f}")


if __name__ == "__main__":
    for s in SETS:
        r = run(s); nm = "+".join(s) if len(s) < 7 else "all seven"
        show(f"{nm} 3/8", *r, dict(modules=s, stop=3, trail=8)); print("      ", by_module(r[0])); print("      ", versus(*r[:2]))
    print("\nscore in the trade's direction at the signal candle: quartiles, and share at or above 0 / 30")
    for m in ("BO20", "DEEP", "BO120", "EDGE", "POS30"):
        v = np.concatenate([(K["S"] * K["sig"][m])[K["lo"]:][K["sig"][m][K["lo"]:] != 0] for K in coins()])
        print(f"  {m:6s} {np.percentile(v, [10, 25, 50, 75, 90]).round(0)}  >=0 {np.mean(v >= 0):.2f}  >=30 {np.mean(v >= 30):.2f}  below -30 {np.mean(v < -30):.2f}")
