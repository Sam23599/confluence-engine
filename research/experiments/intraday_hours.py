"""When do strong days pay? For every hour of the day (UTC): price is at least 0.75 daily ATRs from the day's open in the direction
of the daily trend at the start of the hour; average move over that hour in the same direction (bp of price, and in 1-hour ATRs U).
Weekdays and weekends, both halves. Second table: the path of the days that qualify at 16:00 UTC. Discovery data, no trades."""
from intraday_core import *


def job(sym):
    b = load(sym, "15m"); n = len(b["c"]); e = b["t"] + b["step"]
    i = np.flatnonzero(b["ok"] & (e % HOUR == 0) & (np.arange(n) < n - 200)); nxt = b["o"][i + 1]
    x = np.where(e[i] % DAY == 0, 0, (b["c"][i] - b["open_d"][i]) / b["D"][i])
    d = pd.DataFrame(dict(sym=sym, t=b["t"][i], h=(e[i] % DAY) // HOUR, x=x, T1=b["T1"][i], wk=b["weekend"][i]))
    for k in range(1, 17): d[f"r{k}"] = 1e4 * (b["o"][np.minimum(i + 1 + 4 * k, n - 1)] / b["o"][i + 1 + 4 * (k - 1)] - 1)
    d["u1"] = d.r1 / 1e4 * nxt / b["U"][i]
    return d


def ts(g, col):
    r = (g[col] * np.sign(g.x)).to_numpy(); u, k = np.unique(g.t.to_numpy() // lab.WEEK, return_inverse=True); mu = r.mean()
    s = np.bincount(k, r) - mu * np.bincount(k); return mu, mu / (np.sqrt((s ** 2).sum()) / len(r))


if __name__ == "__main__":
    d = pd.concat(lab.pmap(job, lab.MAJORS, 2)); y = pd.to_datetime(d.t, unit="ms").dt.year
    q = d[(np.abs(d.x) >= .75) & (np.sign(d.x) == d.T1)]; yq = y[q.index] if q.index.is_unique else pd.to_datetime(q.t, unit="ms").dt.year
    rows = []
    for h, g in q.groupby("h"):
        r = dict(hour=h)
        for nm, w in (("weekday", ~g.wk), ("weekend", g.wk), ("wd 20-22", ~g.wk & (pd.to_datetime(g.t, unit="ms").dt.year <= 2022)), ("wd 23-24", ~g.wk & (pd.to_datetime(g.t, unit="ms").dt.year > 2022))):
            z = g[w]
            if len(z) >= 60: mu, t = ts(z, "r1"); r[nm] = f"{mu:+.0f}bp t{t:+.1f} u{(z.u1 * np.sign(z.x)).mean():+.2f} n{len(z)}"
        rows.append(r)
    print("Hour starting (UTC): move in the day's direction over that hour, |distance from open| >= .75D with the daily trend"); print(pd.DataFrame(rows).fillna("").to_string(index=False))
    z = q[(q.h == 16) & ~q.wk]; hh = pd.to_datetime(z.t, unit="ms").dt.year <= 2022
    print("\nDays that qualify at 16:00 UTC (weekdays): average move per later hour, bp (t)")
    print(pd.DataFrame([{"hour": (16 + k - 1) % 24, "all": "%+.0f (%+.1f)" % ts(z, f"r{k}"), "20-22": "%+.0f (%+.1f)" % ts(z[hh], f"r{k}"), "23-24": "%+.0f (%+.1f)" % ts(z[~hh], f"r{k}"),
                         "median all": f"{(z[f'r{k}'] * np.sign(z.x)).median():+.0f}"} for k in range(1, 17)]).to_string(index=False))
