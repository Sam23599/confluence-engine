"""Why does the score do worse on 2018-2019? Slices of trades already counted: by trend state, by which part of the score let the trade in,
and how much of the off-trend result comes from a handful of crash weeks."""
from mlscalp_final import *


def tab(T, r):
    L = []
    for d, i in T.take(r): L.append(pd.DataFrame(dict(sym=d["sym"], t=d["t"][i], net=d["net"][i], T=np.nan_to_num(d["T"][i], nan=9), pts=np.round(1.5 * d["tr_1d"][i] + 1.5), fall=-d["mv_4h"][i], burst=d["vol_15m"][i] >= 4)))
    return pd.concat(L, ignore_index=True)


def s(x):
    if len(x) < 5: return f"n{len(x)}"
    w = x.groupby(x.t // lab.WEEK).net.sum().sort_values(ascending=False); c = x[~(x.t // lab.WEEK).isin(w.index[:3])]
    return f"{x.net.mean():+.2f} n{len(x)} weeks {len(w)}, best 3 weeks {w.iloc[:3].sum():+.0f}R of {x.net.sum():+.0f}R, without them {c.net.mean() if len(c) else np.nan:+.2f}"


if __name__ == "__main__":
    for nm, y0, y1 in (("2018-19", 2018, 2019), ("2020-22", 2020, 2022), ("2023-24", 2023, 2024)):
        q = tab(Table("5m", y0=y0, y1=y1), lambda d: SC(d) >= 7); print(f"\n{nm}  score >= 7: {s(q)}")
        for a, k in (("uptrend, volume burst, fall 1-1.33", (q.pts == 3) & q.burst & (q.fall < 4 / 3)), ("uptrend, fall over 1.33", (q.pts == 3) & (q.fall >= 4 / 3)), ("2 trend points", q.pts == 2), ("1 trend point", q.pts == 1), ("0 trend points", q.pts == 0)): print(f"   {a:36s} {s(q[k])}")
