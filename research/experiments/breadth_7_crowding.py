"""Breadth 7: crowding of the fast-fall buy over ten coins. How many trades are open together, do crowded trades do worse, the worst day, and what
a cap on the number of open trades does. The cap is played through candle by candle: at each 5m close the free places go to the signals with the
deepest fall first (or another order), and a coin that was left out may still be bought later while its signal is on."""
from breadth_lib import *

STEP, HOUR, DAY = 300_000, 3_600_000, 86_400_000


def capped(d, m, cap=99, order="f4", seed=0):
    """Trades taken with at most `cap` open at once over all coins and one per coin."""
    s = d[np.asarray(m, bool) & d.filled.to_numpy()].copy()
    s["pri"] = np.random.default_rng(seed).random(len(s)) if order == "random" else s[order]
    s = s.sort_values(["t", "pri"], ascending=[True, False]); keep, open_ = [], {}
    for ix, t, sym, out in zip(s.index, s.t, s.sym, s.t_out):
        now = t + STEP                                                     # the candle closes, the order goes in at the next open
        open_ = {k: v for k, v in open_.items() if v > now}
        if sym not in open_ and len(open_) < cap: keep.append(ix); open_[sym] = out
    return d.loc[keep]


def curve(t):
    """Worst day and week (sum of R by exit date), deepest drawdown of the running total, yearly Sharpe ratio of daily R."""
    t = ok(t).sort_values("t_out"); r = t.net.groupby(t.t_out // DAY).sum(); eq = t.net.cumsum(); wk = t.net.groupby(t.t_out // lab.WEEK).sum()
    days = np.zeros(1827); days[:len(r)] = r.values
    return dict(per_year=t.net.sum() / 5, worst_day=r.min(), worst_week=wk.min(), dd=(eq - eq.cummax().clip(lower=0)).min(), sharpe=days.mean() / days.std() * np.sqrt(365.25))


def show(nm, t, params, quiet=False):
    z = lab.trial(FAM, nm, t, params, quiet=True); c = curve(t); h = ok(t)
    print(f"{nm:44s} n {z['n']:5d} ({z['n'] / 5:.0f} a year in all) win {z['win']:.0f}% net {z['net']:+.3f} [{z['lo']:+.2f},{z['hi']:+.2f}] 20-22 {h[h.yr <= 2022].net.mean():+.2f} 23-24 {h[h.yr >= 2023].net.mean():+.2f} | R a year {c['per_year']:+.0f} "
          f"worst day {c['worst_day']:+.1f} week {c['worst_week']:+.1f} drawdown {c['dd']:.1f} R, a year over drawdown {c['per_year'] / -c['dd']:.1f}, Sharpe {c['sharpe']:.2f}")
    return t


if __name__ == "__main__":
    d = load(); up = d["T"] == 1; base = up & (d.f4 >= 1)
    t = ok(lab.one_at_a_time(d[base])).sort_values("t_in").reset_index(drop=True); a = ok(capped(d, base))
    print("check: capped() without a cap gives the same trades as one_at_a_time:", len(a) == len(t), round(a.net.sum(), 6) == round(t.net.sum(), 6))
    tin, tout = t.t_in.to_numpy(), t.t_out.to_numpy()
    t["open_others"] = [int(((tin < x) & (tout > x)).sum() + ((tin == x).sum() - 1)) for x in tin]
    ev = np.sort(np.unique(np.concatenate([tin, tout]))); n_open = np.array([((tin <= x) & (tout > x)).sum() for x in ev[:-1]]); w = np.diff(ev)
    busy = n_open > 0; print("\nshare of the time with a trade open: %.1f%%" % (100 * w[busy].sum() / (5 * 365.25 * DAY)))
    print("while at least one is open, time with k open:", {k: f"{100 * w[(n_open == k)].sum() / w[busy].sum():.0f}%" for k in range(1, 11)})
    print("other trades open or opened at the same moment, share of entries:", (100 * t.open_others.value_counts(normalize=True).sort_index()).round(0).to_dict())
    g = t.t_in // (4 * HOUR); mu, var = t.net.mean(), t.net.var(); num = den = 0
    for _, x in t.net.groupby(g):
        x = x.to_numpy() - mu; num += x.sum() ** 2 - (x ** 2).sum(); den += len(x) * (len(x) - 1)
    print(f"trades opened in the same 4-hour block on different coins: result correlation {num / den / var:.2f}; blocks {g.nunique()}, trades {len(t)}")
    day = t.net.groupby(t.t_out // DAY).agg(["sum", "size"]); print("worst days:"); print(day.sort_values("sum").head(6).assign(date=lambda x: pd.to_datetime(x.index * DAY, unit="ms").date).to_string(index=False)); print("best days:"); print(day.sort_values("sum").tail(4).assign(date=lambda x: pd.to_datetime(x.index * DAY, unit="ms").date).to_string(index=False))
    print("\nresult by the number of other trades already open or opening")
    for nm, m in (("0", t.open_others == 0), ("1-2", t.open_others.between(1, 2)), ("3-5", t.open_others.between(3, 5)), ("6+", t.open_others >= 6)):
        z = lab.trial(FAM, f"5m f4>=1, other trades open {nm}", t[m], dict(open_others=nm), quiet=True); print(f"  {nm:4s} n {z['n']:4d} win {z['win']:.0f}% net {z['net']:+.3f} [{z['lo']:+.2f},{z['hi']:+.2f}]")
    print("\nby coin:", " ".join(f"{s[:-4]} {x.net.mean():+.2f} ({len(x)})" for s, x in t.groupby("sym")))
    fl = (t.E_f4 >= .7) & (t.B_f4 >= .7); print(f"\nwhen Bitcoin and Ethereum are both down .7 at the signal ({100 * fl.mean():.0f}% of trades): {t[fl].open_others.mean():.1f} other trades open; otherwise {t[~fl].open_others.mean():.1f}")
    print("\ncaps, deepest fall first")
    for k in (1.0, .8, 1.25):
        for cap in ((99, 1, 2, 3, 4, 5) if k == 1 else (99, 2, 3)):
            show(f"5m f4>={k} cap {cap if cap < 99 else 'none'}", capped(d, up & (d.f4 >= k), cap), dict(k=k, cap=cap, order="deepest fall"))
    d["fpct"], d["small"] = d.f4 * d.dp, -d.f4
    for order in ("fpct", "small"): show(f"5m f4>=1 cap 2, order {order}", capped(d, base, 2, order), dict(k=1, cap=2, order=order))
    show("5m f4>=1 cap 2, Bitcoin left out", capped(d, base & (d.sym != "BTCUSDT"), 2), dict(k=1, cap=2, order="deepest fall", without="BTCUSDT"))
