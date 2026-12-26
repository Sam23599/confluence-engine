"""Each reading on its own, on ordinary candles: does it point the right way, and in every year?   python score_readings.py 1h 15m 5m
Slope per 1 sd of the reading. Signed readings are judged on the 2-day move (in units of its typical size); readings
without direction on the net R of a wide-exit trade taken on a random side. t is clustered by week.
"""
import sys
from score_core import *

if __name__ == "__main__":
    res = {}
    for tf in sys.argv[1:]:
        G = pd.read_parquet(os.path.join(TMP, f"grid_{tf}.parquet")); G = G[G.y48.notna() & G.filled & (G.why != "END")]
        yr, wk = year(G["t"]), G["t"].to_numpy() // lab.WEEK
        O = [c for c in G if c.startswith("x_") and (c[2:] in ODD or c == "x_wick")]; E = ["x_" + c for c in EVEN]
        for cols, y in ((O, G["y48"].clip(-3, 3).to_numpy()), (E, G["net"].clip(-2, 6).to_numpy())):
            Z = Scaler(G[cols])(G[cols])
            _, t = cluster_t(Z, y, wk); b = np.linalg.lstsq(np.c_[np.ones(len(y)), Z[:, :0]], y, rcond=None) and (Z * (y - y.mean())[:, None]).mean(0)
            by = np.array([cluster_t(Z[yr == Y], y[yr == Y], wk[yr == Y])[0] for Y in range(2020, 2025)])
            t1, t2 = (cluster_t(Z[m], y[m], wk[m])[1] for m in (yr <= 2022, yr >= 2023))
            for k, c in enumerate(cols):
                res[(c[2:], tf)] = dict(kind="signed" if cols is O else "level", b=round(b[k], 3), t=round(t[k], 1), yrs=int((by[:, k] > 0).sum()), h1=round(t1[k], 1), h2=round(t2[k], 1))
        del G
    r = pd.DataFrame(res).T.unstack()
    r = r.sort_values([("kind", sys.argv[1]), ("t", sys.argv[1])], ascending=[False, False])
    r.columns = [f"{a}_{b}" for a, b in r.columns]
    print(r.drop(columns=[c for c in r if c.startswith("kind") and not c.endswith(sys.argv[1])]).to_string())
