"""Regime study, part 6: is there a real weekday effect inside the 30-day range regime? Discovery data only.

    python experiments/regime_weekday.py        needs the tables from regime_base.py

"No weekend" was fixed in advance and failed. Looking at all seven days afterwards, Sunday entries looked worst and Friday
entries best. Because that was found by looking, the test has to allow for picking the best of seven days: the day labels
are shuffled inside every calendar week (same shuffle for all coins and sets), and the largest weekday effect of each
shuffle is compared with the real one. The last sample uses every 1h candle in the regime as an entry, each traded on its
own, which gives far more entries than the one-at-a-time sets.
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, feats
import regime_base as RB
import regime_screen as RS
from regime_plateau import place_daily

DAY, DAYS = 86_400_000, ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def every_candle(sym):
    b = lab.bars(sym, "1h"); d = feats.load(sym, "1h", columns=["atr", "tr_4h"]); a, tr, p = d.atr.to_numpy(float), d.tr_4h.to_numpy(float), place_daily(b, 30)
    lo = max(lab.WARMUP["1h"], int(np.searchsorted(b["t"], lab.START)))
    i = np.flatnonzero(((p > .9) & (tr > .9)) | ((p < .1) & (tr < -.9))); i = i[i >= lo]; s = np.where(p[i] > .5, 1, -1)
    return lab.simulate(b, pd.DataFrame(dict(i=i, dir=s, sl=b["c"][i] - s * 3 * a[i])), RB.X, a)


def day_index(o):
    """Days since a Monday, by the UTC time at which the signal candle closed."""
    return ((o.t + o.tf.map(lab.STEP)) // DAY + 3).to_numpy()                 # 1 Jan 1970 was a Thursday


def effect(lab7, y, h):
    """Mean result per weekday minus the overall mean, for all trades and each half: 3 x 7."""
    r = []
    for k in (np.ones(len(y), bool), h == 0, h == 1):
        n = np.bincount(lab7[k], minlength=7); r.append(np.bincount(lab7[k], y[k], 7) / np.maximum(n, 1) - y[k].mean())
    return np.array(r)


def shuffled(dayno, perms):
    w = dayno // 7 - (dayno // 7).min(); return perms[:, w, dayno % 7]


if __name__ == "__main__":
    sets = {nm: lab.one_at_a_time(RS.load(nm).query("rngpos_30d > .9")) for nm in RS.NAMES[:5]}
    sets["every 1h candle"] = pd.concat(lab.pmap(every_candle, lab.MAJORS, 2))
    rng = np.random.default_rng(4); base_week = min(day_index(o).min() for o in sets.values()) // 7
    perms = np.argsort(rng.random((3000, 270, 7)), axis=2)
    Zr, Zf = {}, {}
    for nm, o in sets.items():
        o = o[o.filled & (o.why != "END")]; y, h, dn = o.net.to_numpy(), (o.t.to_numpy() >= RS.MID).astype(int), day_index(o)
        assert (dn % 7 == pd.to_datetime(o.t + o.tf.map(lab.STEP), unit="ms").dt.dayofweek).all()
        w = dn // 7 - base_week; real = effect(dn % 7, y, h); m = 3000 if len(o) < 20000 else 600
        fake = np.array([effect(perms[z, w, dn % 7], y, h) for z in range(m)]); sd = fake.std(0)
        Zr[nm], Zf[nm] = real / sd, fake / sd
        p = (np.abs(fake[:, 0] / sd[0]).max(1) >= np.abs(real[0] / sd[0]).max()).mean()
        print(f"\n{nm}  n={len(o)}  mean {y.mean():+.3f}   chance of a weekday this extreme by luck {p:.3f}")
        print(pd.DataFrame(np.vstack([real, real[0] / sd[0]]), index=["all", "2020-22", "2023-24", "all, in errors"], columns=DAYS).round(2).to_string())
    five = RS.NAMES[:5]; r = np.mean([Zr[k][1:] for k in five], axis=(0, 1)); f = np.mean([Zf[k][:, 1:] for k in five], axis=(0, 2))
    r, f = r / f.std(0), f / f.std(0)
    print("\nfive sets together, in errors", dict(zip(DAYS, r.round(1))), "  chance that the most extreme of seven days looks like this by luck", (np.abs(f).max(1) >= np.abs(r).max()).mean())
    print("\nSkipping Sunday entries inside the regime (one position at a time)")
    for nm in five:
        d = RS.load(nm).query("rngpos_30d > .9"); a, x = lab.one_at_a_time(d), lab.one_at_a_time(d[d.dow != 6])
        s = lab.trial("regime", f"{nm} | range place + no Sunday entries", x, dict(set=nm, place=.9, skip="Sunday"), quiet=True)
        z = x[x.filled & (x.why != "END")]; print(f"  {nm:7s} {lab.summary(a)['net']:+.3f} -> {s['net']:+.3f}  kept {len(x) / len(a):.0%}  halves {z.net[z.t < RS.MID].mean():+.3f} {z.net[z.t >= RS.MID].mean():+.3f}  {lab.diff(x, a)}")
