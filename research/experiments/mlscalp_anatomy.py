"""Where inside the plain fast-fall buy does the money come from? Slices of its own trades (one variant, already counted):
size of the fall at entry, how much of it came in the last 15 minutes / hour, first entry of the episode or re-entry after a stop, trend, Bitcoin."""
from mlscalp_fast import *


def attach(T, rule, cols=("mv_15m", "mv_30m", "mv_1h", "mv_4h", "mv_24h", "btc_1h", "btc_4h", "btc_tr_1d", "vol_15m", "vol_1h", "d_rel", "u_d", "hour", "tr_1d", "dd_20d", "rel_4h")):
    L = []
    for d, i in T.take(rule):
        q = pd.DataFrame({c: d[c][i] for c in cols}); q["net"], q["edge"], q["t"], q["sym"], q["sl"], q["i"] = d["net"][i], d["net"][i] - d["yard"][i], d["t"][i], d["sym"], d["why"][i], i
        gap = np.diff(d["t"][i], prepend=-1e15) / HOUR; q["gap"] = gap; q["after_stop"] = np.concatenate([[False], d["why"][i][:-1]]) & (gap < 4.2); L.append(q)
    return pd.concat(L, ignore_index=True)


def cut(q, col, edges, sgn=1):
    x = sgn * q[col]; y = pd.to_datetime(q.t, unit="ms").dt.year; out = []
    for a, b in zip(edges[:-1], edges[1:]):
        k = (x >= a) & (x < b)
        if k.sum() >= 15: out.append(f"{a:g}..{b:g}: {q.net[k].mean():+.2f} n{k.sum()} ({q.net[k & (y <= 2022)].mean():+.2f}/{q.net[k & (y >= 2023)].mean():+.2f})")
    return " | ".join(out)


if __name__ == "__main__":
    T = Table("5m"); q = attach(T, lambda d: UP(d) & (F(d, "4h") >= 1)); print("plain fast fall 5m: net by slice, n, (2020-22 / 2023-24)")
    print("fall 4h at entry   ", cut(q, "mv_4h", [1, 1.05, 1.1, 1.2, 1.35, 1.6, 9], -1)); print("last 15m of it     ", cut(q, "mv_15m", [-1, .05, .1, .2, .35, 9], -1)); print("last 1h of it      ", cut(q, "mv_1h", [-1, .2, .4, .6, .9, 9], -1))
    print("re-entry after stop", " | ".join(f"{'yes' if a else 'no'}: {g.net.mean():+.2f} n{len(g)}" for a, g in q.groupby("after_stop"))); print("hours since last   ", cut(q, "gap", [0, 4.2, 24, 72, 1e9]))
    print("btc fall 4h        ", cut(q, "btc_4h", [-9, .2, .5, .8, 9], -1)); print("coin beyond btc 4h ", cut(q, "rel_4h", [-9, 0, .3, .6, 9], -1)); print("btc daily trend    ", cut(q, "btc_tr_1d", [-1.1, -.9, .9, 1.1]))
    print("volume 15m         ", cut(q, "vol_15m", [0, 2, 4, 8, 999])); print("volatility vs 90d  ", cut(q, "d_rel", [0, .85, 1, 1.2, 9])); print("fall 24h           ", cut(q, "mv_24h", [-9, .5, 1, 1.5, 9], -1)); print("hour UTC           ", cut(q, "hour", [0, 4, 8, 12, 16, 20, 24]))
