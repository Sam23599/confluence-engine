"""Facts for the scalp edition, all from the plain fast fall (already counted): full numbers at 1.0 and 1.25 on both charts, the result by
depth of the fall at entry (a grade a script can print), and whether re-entries are better because they are re-entries or because they are deeper."""
from mlscalp_check import *


def frame(T, K):
    L = []
    for d, i in T.take(lambda d: UP(d) & (S0(d) >= K)):
        x = frame_of(T, d, i); x["fall"] = S0(d)[i]; L.append(x)
    q = pd.concat(L, ignore_index=True).sort_values(["sym", "t"]); new = (q.sym != q.sym.shift()) | (q.t - q.t.shift() > 5 * HOUR); q["nr"] = q.groupby(new.cumsum()).cumcount() + 1; return q


G = ((1, 1.2), (1.2, 1.6), (1.6, 99))

if __name__ == "__main__":
    for tf in ("5m", "15m"):
        T = Table(tf); old = frame(Table(tf, y0=2018, y1=2019), 1.0)
        for K in (1.0, 1.25):
            q = frame(T, K); y = pd.to_datetime(q.t, unit="ms").dt.year; s = lab.summary(q); print(text(f"{tf} plain fall >= {K}", q)); print(f"      gross {s['gross']:+.3f} | by year", " ".join(f"{a}:{q.net[y == a].mean():+.2f}({(y == a).sum()})" for a in range(2020, 2025)), "| by coin", " ".join(f"{c[:-4]}{g.net.mean():+.2f}({len(g)})" for c, g in q.groupby("sym")))
            if K == 1.0:
                f = lambda z, m: f"{z.net[m].mean():+.2f} (n{int(m.sum())})" if m.sum() >= 5 else "-"
                for a, b in G:
                    m = (q.fall >= a) & (q.fall < b); o = (old.fall >= a) & (old.fall < b); print(f"      depth {a}-{b}: {f(q, m)} win {100 * (q.net[m] > 0).mean():.0f}% | 20-22 {f(q, m & (y <= 2022))} 23-24 {f(q, m & (y >= 2023))} 18-19 {f(old, o)} | first entry {f(q, m & (q.nr == 1))} re-entry {f(q, m & (q.nr > 1))}")
                w = np.select([q.fall < 1.2, q.fall < 1.6], [.5, 1.0], 1.5); print(f"      risk 0.5 / 1 / 1.5 by depth: {np.average(q.net, weights=w):+.3f} R per unit of risk (equal risk {q.net.mean():+.3f})")
                a, z = q.t.to_numpy(), q.t.to_numpy() + (q.exit_i - q.i).to_numpy() * T.step; live = np.array([((a <= x) & (z > x)).sum() for x in a]); print(f"      open at once over the 10 coins: typical {np.median(live):.0f}, 90% {np.percentile(live, 90):.0f}, most {live.max()} | stop {100 * q.riskpct.median():.1f}% of price, stopped out {100 * (q.why == 'SL').mean():.0f}% | cost 0.25%: {(q.gross - .0025 / q.riskpct).mean():+.3f}, 0.40%: {(q.gross - .004 / q.riskpct).mean():+.3f}")
