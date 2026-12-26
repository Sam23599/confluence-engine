"""Breadth 8: "company". A coin is in company when other coins have also fallen a full daily ATR within 4 hours at some point during the last
4 hours. The trades of the plain rule enter when the own fall first reaches the threshold, so own depth is the same for all of them and the
effect of company can be read directly. Which measure is best (one regression), depth x company, and versions that need only a few symbols."""
from breadth_lib import *
from breadth_table import readings
from numpy.lib.stride_tricks import sliding_window_view

REFS = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT"]                      # large coins with full history, chosen before looking at results


def rolling_max(x, n):
    y = np.where(np.isfinite(x), x, -9.0); y = np.concatenate([np.full(n - 1, -9.0), y]); return sliding_window_view(y, n).max(1)


def add_company(d, tf="5m"):
    """r100: other coins that fell 1.0 daily ATR in 4h at any time in the last 4 hours; q100: the same among REFS only; q75now: REFS down .75 now;
    first: hours since the first other coin reached 1.0 within that window."""
    n = 4 * 3_600_000 // lab.STEP[tf]; grid = lab.bars("BTCUSDT", tf)["t"]
    M = np.zeros((len(lab.MAJORS), len(grid)), bool); N = np.zeros_like(M)
    for k, s in enumerate(lab.MAJORS):
        b, r = readings(s, tf); f = np.full(len(grid), np.nan); f[np.searchsorted(grid, b["t"])] = r["f4"]
        M[k] = rolling_max(f, n) >= 1
        with np.errstate(invalid="ignore"): N[k] = f >= .75
    j = np.searchsorted(grid, d.t.to_numpy()); own = d.sym.map({s: k for k, s in enumerate(lab.MAJORS)}).to_numpy(); R = [lab.MAJORS.index(s) for s in REFS]
    d["r100"] = M.sum(0)[j] - M[own, j]; isref = np.isin(own, R)
    d["q100"] = M[R].sum(0)[j] - (M[own, j] & isref); d["q75now"] = N[R].sum(0)[j] - (N[own, j] & isref); d["two"] = M[0][j].astype(int) + M[1][j] - (M[own, j] & (own < 2))
    return d


if __name__ == "__main__":
    from breadth_2_regression import ols
    print("tries so far:", sum('"family": "breadth"' in l for l in open(lab.REGISTRY)))
    d = add_company(load()); up = d["T"] == 1
    t = ok(lab.one_at_a_time(d[up & (d.f4 >= 1)])); print("own fall at entry of the plain rule, quartiles:", t.f4.quantile([.25, .5, .75]).round(2).tolist())
    print("one reading at a time on the plain rule's trades: net R per standard deviation (t)")
    for c in ("r100", "q100", "q75now", "two", "n100", "n75", "E_f4", "B_f4", "f4", "f1"):
        s = [ols(h, [c]) for h in (t, t[t.yr <= 2022], t[t.yr >= 2023])]; print(f"  {c:7s} all {s[0][0][0]:+.3f} ({s[0][1][0]:+.1f})   20-22 {s[1][0][0]:+.3f} ({s[1][1][0]:+.1f})   23-24 {s[2][0][0]:+.3f} ({s[2][1][0]:+.1f})")
    b_, tv, *_ = ols(t, ["r100", "E_f4", "f1", "f4"]); print("  together: r100, E_f4, f1, f4:", " ".join(f"{x:+.3f} ({v:+.1f})" for x, v in zip(b_, tv)))
    print("\nown fall x company (other coins that fell 1.0 in the last 4 hours, out of nine)")
    for k in (1.0, 1.25, 1.5):
        T = lab.one_at_a_time(d[up & (d.f4 >= k)])
        for nm, m in (("0", T.r100 == 0), ("1-3", T.r100.between(1, 3)), ("4+", T.r100 >= 4)):
            z = lab.trial(FAM, f"5m f4>={k}, company {nm}", T[m], dict(k=k, company=nm), quiet=True); h = ok(T[m])
            print(f"  own >= {k:<4} company {nm:3s} n {z['n']:4d} win {z['win']:.0f}% net {z['net']:+.3f} [{z['lo']:+.2f},{z['hi']:+.2f}] 20-22 {h[h.yr <= 2022].net.mean():+.2f} ({(h.yr <= 2022).sum()}) 23-24 {h[h.yr >= 2023].net.mean():+.2f} ({(h.yr >= 2023).sum()})  weeks {h.t.floordiv(lab.WEEK).nunique()}")
