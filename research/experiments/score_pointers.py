"""Do v1's 18 pointers rank its setups the right way round?   python score_pointers.py 1h 15m 5m
Each pointer is compared with the result (gross R) among setups of the same type (A, B, C, D), so that a pointer is not
credited for the setup type it belongs to. t is clustered by week; "yrs+" counts the years 2020-2024 with a positive slope.
"""
import sys
from score_core import *


def table(tf):
    d = pd.read_parquet(os.path.join(TMP, f"ev_{tf}.parquet"))
    P = ["c_" + k for k in PTR] + ["score"]
    out = {}
    for p in "vw":
        r = view(d, p); r = r[r.filled & (r.why != "END")]
        q = d.loc[r.index]; y = r.gross.clip(-2, 6); g = q["trig"]
        y = (y - y.groupby(g).transform("mean")).to_numpy()
        Z = q[P].astype(float); Z = (Z - Z.groupby(g).transform("mean")).to_numpy()
        wk, yr = q["t"].to_numpy() // lab.WEEK, year(q["t"])
        sd = Z.std(0)
        with np.errstate(all="ignore"):
            b, t = cluster_t(Z, y, wk)
            by = np.array([cluster_t(Z[yr == Y], y[yr == Y], wk[yr == Y])[0] for Y in range(2020, 2025)])
        out[p + "_R/sd"], out[p + "_t"], out[p + "_yrs+"] = (b * sd).round(4), t.round(1), (by > 0).sum(0)
        out[p + "_h1"], out[p + "_h2"] = [np.round(cluster_t(Z[m], y[m], wk[m])[1], 1) for m in (yr <= 2022, yr >= 2023)]
        print(tf, p, "rows", len(y))
    return pd.DataFrame(out, index=[k.replace("c_", "") for k in P])


if __name__ == "__main__":
    for tf in sys.argv[1:]:
        with np.errstate(all="ignore"):
            print(f"\n== {tf}: v = v1 exits, w = wide stop and trail\n" + table(tf).to_string())
