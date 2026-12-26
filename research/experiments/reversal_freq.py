"""How often each extreme happens (no results looked at). Used to fix thresholds by frequency instead of by profit.
A new event counts only if the last one on that side was at least 24 hours earlier."""
from reversal_common import *

GRID = dict(climax=(2, 2.5, 3, 4, 5, 6, 8, 10), wick=(2, 2.5, 3, 4, 5, 6, 8), stretch=(3, 4, 5, 6, 7, 8, 10, 12), bb=(1.25, 1.5, 1.75, 2),
            rsi=(5, 10, 15, 20, 25, 30), mv1=(.3, .4, .5, .6, .8, 1), mv4=(.5, .6, .7, .8, 1, 1.25, 1.5), mv24=(1, 1.5, 2, 2.5, 3),
            pd=(0, 1, 2, 3, 5), wk=(0, 1, 2, 3, 5))


def job(sym):
    out = {}
    for tf in ("1h", "15m", "5m"):
        d, b, ok = load(sym, tf); yrs = ok.sum() * b["step"] / (365.25 * 86_400_000); gap = hours(tf, 24)
        rows = []
        for nm, ks in GRID.items():
            for k in ks:
                n = [0, 0]
                for s, m in enumerate(sides(d, b, nm, k)):
                    last = -10 ** 9
                    for i in np.flatnonzero(m & ok):
                        if i - last >= gap:
                            n[s] += 1; last = i
                rows.append(dict(tf=tf, ev=nm, k=k, buy=n[0] / yrs, sell=n[1] / yrs))
        out[tf] = pd.DataFrame(rows); del d, b; gc.collect()
    return out


if __name__ == "__main__":
    r = pd.concat(collect(job).values())
    g = r.groupby(["ev", "k", "tf"])[["buy", "sell"]].mean().round(0).unstack("tf")
    print(g.to_string())
