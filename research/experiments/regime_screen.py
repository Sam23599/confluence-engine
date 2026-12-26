"""Regime study, part 2: do the popular "when to trade" filters help trend-following entries? Discovery data only.

    python experiments/regime_screen.py        needs the tables from regime_base.py

Each filter has ONE threshold, chosen from common usage before looking at any result, and is tried on all six base sets.
For every filter and set: trades kept, net R per trade, change against the unfiltered set (all years, 2020-22, 2023-24) and
the result of the trades it removes. Bitcoin filters are judged on the nine other coins only.

Luck check: the same keep/skip decisions are moved along the calendar by a random amount (same amount for all coins, sets
and filters), which keeps how often and how long a filter is on but cuts its link to the outcome. "p" is how often a
moved filter looks at least as good, averaged over sets and halves; "p of 1 in all" compares with the BEST moved filter.
"""
import os, sys
import numpy as np
import pandas as pd
import numba as nb
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab
import regime_base as RB

DIR = RB.OUT
NAMES = ["BO1h", "BO15m", "V1_1h", "V1_15m", "V1_5m", "EMA1h"]
MID = int(pd.Timestamp("2023-01-01", tz="UTC").timestamp() * 1000)

FILTERS = {  # name: (rule on the signal table, Bitcoin filter?)
    "volatility above its 30d median (atr_rank>.5)": (lambda d: d.atr_rank > .5, 0),
    "not extreme volatility (atr_rank<.8)":          (lambda d: d.atr_rank < .8, 0),
    "volatility rising (atr_fast_slow>1)":           (lambda d: d.atr_fast_slow > 1, 0),
    "squeeze (bbw_rank<.5)":                         (lambda d: d.bbw_rank < .5, 0),
    "ADX>25":                                        (lambda d: d.adx > 25, 0),
    "efficiency ratio>.3":                           (lambda d: d.eff > .3, 0),
    "4h EMA50 slope>.5 ATR in favour":               (lambda d: d.slope50_4h > .5, 0),
    "daily trend agrees (tr_1d>0)":                  (lambda d: d.tr_1d > 0, 0),
    "7d move agrees":                                (lambda d: d.mom_7d > 0, 0),
    "30d move agrees":                               (lambda d: d.mom_30d > 0, 0),
    "US hours (closes 13-20 UTC)":                   (lambda d: d.hour_utc.between(13, 20), 0),
    "no Asia night (closes 7-20 UTC)":               (lambda d: d.hour_utc.between(7, 20), 0),
    "no weekend":                                    (lambda d: d.dow < 5, 0),
    "BTC 4h trend agrees":                           (lambda d: d.btc_tr_4h > 0, 1),
    "BTC daily trend agrees":                        (lambda d: d.btc_tr_1d > 0, 1),
    "BTC 7d move agrees":                            (lambda d: d.btc_mom_7d > 0, 1),
    "at the 30d extreme (rngpos_30d>.9)":            (lambda d: d.rngpos_30d > .9, 0),
}


def load(name, alts=False):
    d = pd.read_parquet(os.path.join(DIR, name + ".parquet"))
    if alts:
        d = d[d.sym != "BTCUSDT"]
    return d.sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


@nb.njit(cache=True)
def oat(coin, i, x, net, half, keep):
    """One position at a time; returns sum and count of net R per half."""
    S, N, free, last = np.zeros(2), np.zeros(2), -1, -1
    for k in range(len(i)):
        if coin[k] != last:
            free, last = -1, coin[k]
        if keep[k] and i[k] >= free:
            free = x[k]
            if not np.isnan(net[k]):
                S[half[k]] += net[k]; N[half[k]] += 1
    return S, N


def arrays(d):
    net = np.where(d.filled & (d.why != "END"), d.net, np.nan)
    return d.sym.astype("category").cat.codes.to_numpy(np.int64), d.i.to_numpy(np.int64), d.exit_i.to_numpy(np.int64), net, \
        (d.t.to_numpy() >= MID).astype(np.int64)


def means(A, keep):
    S, N = oat(*A, keep)
    return np.array([S.sum() / max(N.sum(), 1), S[0] / max(N[0], 1), S[1] / max(N[1], 1)]), N.sum()


def moved(d, deltas):
    """For each shift: which row's decision each row receives (the signal of the same coin closest to the shifted time)."""
    out = np.empty((len(deltas), len(d)), np.int32)
    for _, g in d.groupby("sym", sort=False):
        t, r = g.t.to_numpy(), g.index.to_numpy()
        span = t[-1] - t[0] + 1
        for z, dl in enumerate(deltas):
            q = t[0] + (t - t[0] + dl) % span
            j = np.clip(np.searchsorted(t, q), 1, len(t) - 1)
            j -= (q - t[j - 1]) < (t[j] - q)
            out[z, r] = r[j]
    return out


def screen(filters, names=NAMES, boots=600, seed=5, log=True, family="regime"):
    rng = np.random.default_rng(seed)
    deltas = rng.integers(8 * lab.WEEK, 250 * lab.WEEK, boots)
    rows, Z, P = [], {f: [] for f in filters}, {f: [] for f in filters}
    for nm in names:
        for alts in (False, True):
            use = {f: r for f, (r, btc) in filters.items() if bool(btc) == alts}
            if not use:
                continue
            d = load(nm, alts); A = arrays(d); base, nb_ = means(A, np.ones(len(d), bool)); B = lab.one_at_a_time(d)
            M = moved(d, deltas)
            for f, r in use.items():
                k = r(d).to_numpy(bool)
                m, n = means(A, k)
                o = lab.one_at_a_time(d[k]); gone = B[~r(B).to_numpy(bool)]; gone = gone[gone.filled & (gone.why != "END")]
                s = lab.trial(family, f"{nm} | {f}", o, dict(filter=f, set=nm, alts=alts), quiet=True) if log else lab.summary(o, boot=0)
                assert abs(s["net"] - m[0]) < 1e-3 and s["n"] == n
                fake = np.array([means(A, k[x])[0] for x in M])
                sd = fake.std(0)
                Z[f].append((m[1:] - base[1:]) / sd[1:]); P[f].append((fake[:, 1:] - base[1:]) / sd[1:])
                rows.append(dict(filter=f, set=nm, base=base[0], n=n, kept=n / nb_, net=m[0], d=m[0] - base[0], d1=m[1] - base[1],
                                 d2=m[2] - base[2], gone=gone.net.mean(), z=(m[0] - base[0]) / sd[0], t=s["t"], coins=s["coins_pos"],
                                 tot=m[0] * n / (base[0] * nb_) if base[0] > 0 else np.nan))
            del d, M
    T = pd.DataFrame(rows)
    real = {f: np.concatenate(Z[f]).mean() for f in filters}
    fk = {f: np.concatenate(P[f], axis=1).mean(1) for f in filters}          # one value per shift
    fk = {f: v - v.mean() for f, v in fk.items()}
    best = np.max([v / v.std() for v in fk.values()], axis=0)
    S = pd.DataFrame([dict(filter=f, z_all=real[f] / fk[f].std(), p=(fk[f] >= real[f]).mean(), p_opposite=(fk[f] <= real[f]).mean(),
                           p_of_1_in_all=(best >= real[f] / fk[f].std()).mean(),
                           better=f"{int((T[T['filter'] == f][['d1', 'd2']].to_numpy() > 0).sum())}/{2 * int((T['filter'] == f).sum())}") for f in filters])
    return T, S.sort_values("z_all", ascending=False)


if __name__ == "__main__":
    T, S = screen(FILTERS)
    T.to_parquet(os.path.join(DIR, "screen.parquet"))
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    for f in S["filter"]:
        print("\n" + f); print(T[T["filter"] == f].drop(columns="filter").round(3).to_string(index=False))
    print("\n", S.round(3).to_string(index=False))
