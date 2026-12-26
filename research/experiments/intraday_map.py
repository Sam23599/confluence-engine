"""A map instead of single rules: where is price against the day's open (or the day's average price), what time is it, and what
follows? Average move from the next open in basis points (a round trip costs 14), by daily trend. Hourly snapshots, 15m candles.
The t values treat one calendar week of all coins as one observation."""
from intraday_core import *

EDGES = [-99, -1, -.75, -.5, -.25, 0, .25, .5, .75, 1, 99]


def job(sym):
    b = load(sym, "15m"); n = len(b["c"]); e = b["t"] + b["step"]
    m = b["ok"] & (e % (4 * HOUR) == 0) & (np.arange(n) < n - 200)
    i = np.flatnonzero(m); nxt = b["o"][i + 1]; S = session(b, "day")
    last = np.flatnonzero(S["last"]); de = last[np.searchsorted(last, i)]                       # last candle of this UTC day
    f = lambda j: 1e4 * (b["o"][np.minimum(j, n - 1)] / nxt - 1)
    return pd.DataFrame(dict(sym=sym, t=b["t"][i], h=((e[i] % DAY) // HOUR).astype(int), x=(b["c"][i] - b["open_d"][i]) / b["D"][i], w=(b["c"][i] - b["vwap"][i]) / b["D"][i],
                             T1=b["T1"][i], T4=b["T4"][i], end=np.where(de > i, f(de + 1), np.nan), h4=f(i + 17), h24=f(i + 97)))


def cell(g, col):
    g = g[np.isfinite(g[col])]
    if len(g) < 100: return ""
    r = g[col].to_numpy(); u, k = np.unique(g.t.to_numpy() // lab.WEEK, return_inverse=True); mu = r.mean()
    s = np.bincount(k, r) - mu * np.bincount(k); return f"{mu:+.0f} (t{mu / (np.sqrt((s ** 2).sum()) / len(r)):+.1f}, {len(r)})"


if __name__ == "__main__":
    d = pd.concat(lab.pmap(job, lab.MAJORS, 2)); d = d[d.h != 0]
    d["trend"] = np.where(d.T1 == 1, "daily up", np.where(d.T1 == -1, "daily down", "between"))
    for v, nm in (("x", "distance from the day's open"), ("w", "distance from the day's average price")):
        d["bin"] = pd.cut(d[v], EDGES if v == "x" else [-99, -.75, -.5, -.3, -.15, 0, .15, .3, .5, .75, 99])
        for tn in ("daily up", "daily down"):
            q = d[d.trend == tn]
            print(f"\n{tn}: {nm} (daily ATRs) x hour of day (UTC). Move to the end of the day, bp"); print(q.groupby(["bin", "h"], observed=True).apply(cell, "end", include_groups=False).unstack().to_string())
            print(f"{tn}: same, all hours together"); print(pd.DataFrame({c: q.groupby("bin", observed=True).apply(cell, c, include_groups=False) for c in ("end", "h4", "h24")}).to_string())
