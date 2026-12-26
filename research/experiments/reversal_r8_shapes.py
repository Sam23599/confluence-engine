"""Round 8: fair second look at the candle-shape extremes that failed with a 24-hour hold. Same exits as the fast-fall buy (stop
1.5 U, close after 4 hours), traded only in the direction of the daily trend, 5m chart, against random entries. The last lines
split the buys by whether price had already fallen one daily ATR in 4 hours AT the signal candle (known at that moment), to see
where any edge comes from."""
from reversal_run import *


def split_by_fall(R, names):
    mv = {s: load(s, "5m")[0]["mv4"].to_numpy(float) for s in lab.MAJORS}
    for n in names:
        t = R[n]; t = t[t.filled & (t.why != "END") & (t.dir == 1)]
        fell = np.array([mv[s][i] for s, i in zip(t.sym, t.i)]) <= -1
        print(f"  buys {n[:20]:20s} fall already >= 1 daily ATR: {t[fell].net.mean():+.3f} ({fell.sum()})   no such fall: {t[~fell].net.mean():+.3f} ({(~fell).sum()})")


if __name__ == "__main__":
    B = dict(tf="5m", trend="with1d", stop=1.5, hold=4, base=True)
    V = [dict(B, name=f"5m {n} {k} with 1d trend hold4", ev=[(n, k)]) for n, k in (("climax", 6), ("wick", 5), ("rsi", 15), ("pd", 2), ("wk", 1))]
    split_by_fall(run("r8", V), [v["name"] for v in V])
