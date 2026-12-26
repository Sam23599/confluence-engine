"""Final read of the fall score: 2023-2024 (not used in its design), 2018-2019 (before the period round one reported on), 15m chart, both halves, against
the plain fast fall at the same number of trades and against matched random buys."""
from mlscalp_fast import *
from mlscalp_points import SCORES, S0, ANY

SC = SCORES["+ volume"]


def halves(tr, ref):
    f = lambda t, a, z: t[(t.t >= year_start(a)) & (t.t < year_start(z + 1))]
    return " ".join(f"{a}-{z % 100}: {f(tr, a, z).net.mean():+.3f} (n{len(f(tr, a, z))}) vs {f(ref, a, z).net.mean():+.3f} (n{len(f(ref, a, z))}) {(lambda q: '%+.3f [%+.2f,%+.2f]' % (q['diff'], q['lo'], q['hi']))(lab.diff(f(tr, a, z), f(ref, a, z)))} |" for a, z in ((2020, 2022), (2023, 2024), (2020, 2024)))


if __name__ == "__main__":
    for tf in ("5m", "15m"):
        T = Table(tf)
        for need in ((6, 7, 8) if tf == "5m" else (7,)):
            tr = T.trades(lambda d: SC(d) >= need); lab.trial("mlscalp", f"{tf} FALL SCORE >= {need}", tr, dict(need=need, w=3, volx=4, stop=1.5, hold=4), quiet=True); pd.to_pickle(tr, os.path.join(TMP, f"final_{tf}_{need}.pkl"))
            k = T.match(S0, UP, len(tr)); ref = T.trades(lambda d: UP(d) & (S0(d) >= k)); lab.trial("mlscalp", f"{tf} plain fall >= {k:.2f} (reference)", ref, dict(k=round(k, 3)), quiet=True); print(text(f"{tf} fall score >= {need}", tr)); print(text(f"   plain fall >= {k:.2f}, same number", ref)); print("      score vs plain", halves(tr, ref))
            y = pd.to_datetime(tr.t, unit="ms").dt.year; print("      by year", " ".join(f"{q}:{tr.net[y == q].mean():+.2f}({(y == q).sum()})" for q in range(2020, 2025)), "| by coin", " ".join(f"{s[:-4]}{g.net.mean():+.2f}({len(g)})" for s, g in tr.groupby("sym")), "| trend 3/mixed/0:", " ".join(f"{tr.net[m].mean():+.2f}({m.sum()})" for m in (tr['T'] == 1, tr['T'] == 0, tr['T'] == -1)), flush=True)
    T = Table("5m", y0=2018, y1=2019)
    for nm, r in (("plain fall >= 1", lambda d: UP(d) & (S0(d) >= 1)), ("FALL SCORE >= 7", lambda d: SC(d) >= 7)):
        tr = T.trades(r); lab.trial("mlscalp", f"5m 2018-19 {nm}", tr, dict(period="2018-2019"), quiet=True); s = lab.summary(tr); e = lab.summary(tr, "edge"); print(f"5m 2018-19 untouched: {nm:18s} {lab.line(s)} | edge {e['net']:+.3f} t {e['t']:+.1f}")
