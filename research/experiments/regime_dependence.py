"""Regime study, part 5: does the result depend on a reading at ANY threshold? Discovery data only.

    python experiments/regime_dependence.py        needs the tables from regime_base.py

A filter can fail because its threshold was badly chosen. So here no threshold is used: every reading is ranked within the
set and the number shown is the difference in net R per trade between its highest and lowest rank along a straight line.
Hour of day and weekday are tested as a whole (do the 24 hours / 7 days differ more than they should?). The error scale
comes from moving the readings along the calendar by random amounts, as in part 2. Done for all trades and again for the
trades at the edge of the 30-day range, to see whether anything helps on top of that rule. One line per set goes to the
registry with all numbers in its parameters.
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab
import regime_screen as RS

READ = ["atr_pct", "atr_rank", "atr_fast_slow", "bbw_rank", "adx", "eff", "slope50_4h", "tr_1d", "mom_7d", "mom_30d", "rngpos_30d",
        "btc_atr_rank", "btc_tr_4h", "btc_tr_1d", "btc_mom_1d", "btc_mom_7d"]


def slopes(U, y, h):
    """U: ranks (rows = trades, columns = readings). Slope of y on each column, for all trades and each half."""
    out = []
    for k in (np.ones(len(y), bool), h == 0, h == 1):
        u = U[k] - U[k].mean(0); out.append(u.T @ (y[k] - y[k].mean()) / np.maximum((u ** 2).sum(0), 1e-9))
    return np.array(out)


def spread(g, y, n):
    c = np.bincount(g, minlength=n); m = np.bincount(g, y, n) / np.maximum(c, 1)
    return (c * (m - y.mean()) ** 2).sum()


def scan(d, boots=800, seed=9):
    o = lab.one_at_a_time(d); o = o[o.filled & (o.why != "END")].sort_values(["sym", "i"], kind="stable").reset_index(drop=True)
    y, h = o.net.to_numpy(), (o.t.to_numpy() >= RS.MID).astype(int)
    U = o[READ].rank(pct=True).fillna(.5).to_numpy(); hr, dw = o.hour_utc.to_numpy(int), o.dow.to_numpy(int)
    M = RS.moved(o, np.random.default_rng(seed).integers(8 * lab.WEEK, 250 * lab.WEEK, boots))
    real = slopes(U, y, h); fake = np.array([slopes(U[x], y, h) for x in M]); z = (real - fake.mean(0)) / fake.std(0)
    ph = np.mean([spread(hr[x], y, 24) >= spread(hr, y, 24) for x in M]); pw = np.mean([spread(dw[x], y, 7) >= spread(dw, y, 7) for x in M])
    return o, real, z, ph, pw


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    for title, sets, cut in (("ALL TRADES", RS.NAMES, None), ("ONLY AT THE EDGE OF THE 30-DAY RANGE", RS.NAMES[:5], .9)):
        A, Z, H, J = {}, {}, {}, {}
        for nm in sets:
            d = RS.load(nm); d = d if cut is None else d[d.rngpos_30d > cut].reset_index(drop=True)
            o, r, z, ph, pw = scan(d)
            A[nm], Z[nm], H[nm], J[nm] = r[0], z[0], [f"{a:+.2f}/{b:+.2f}" for a, b in r[1:].T], (ph, pw)
            lab.trial("regime", f"{nm} dependence scan{' | range place' if cut else ''}", o,
                      dict(slopes=dict(zip(READ, r[0].round(3).tolist())), z=dict(zip(READ, z[0].round(2).tolist())), p_hour=ph, p_weekday=pw), quiet=True)
        A, Z, H = (pd.DataFrame(x, index=READ) for x in (A, Z, H))
        same = pd.Series({k: max(sum(float(x) > 0 for c in H.loc[k] for x in c.split("/")), sum(float(x) < 0 for c in H.loc[k] for x in c.split("/"))) for k in READ})
        print(f"\n===== {title}\nnet R, highest rank minus lowest rank\n", A.round(2).assign(mean_z=Z.mean(axis=1).round(1), same_sign=same.astype(str) + f"/{2 * len(sets)}").to_string())
        print("\nthe same in units of its error\n", Z.round(1).to_string())
        print("\nhalves 2020-22 / 2023-24\n", H.to_string())
        print("\nhour of day and weekday, chance of such a spread by luck\n", pd.DataFrame(J, index=["hour", "weekday"]).round(2).to_string())
    print("\n===== Range condition by year and by coin: change in net R per trade")
    for nm in RS.NAMES[:5]:
        d = RS.load(nm); a, f = lab.one_at_a_time(d), lab.one_at_a_time(d[d.rngpos_30d > .9])
        a, f = (x[x.filled & (x.why != "END")] for x in (a, f)); yr = lambda x: pd.to_datetime(x.t, unit="ms").dt.year
        dy, dc = f.groupby(yr(f)).net.mean() - a.groupby(yr(a)).net.mean(), f.groupby("sym").net.mean() - a.groupby("sym").net.mean()
        print(f"{nm:7s} years", {int(k): round(v, 2) for k, v in dy.items()}, f" better in {(dy > 0).sum()}/5   coins better {(dc > 0).sum()}/10")
