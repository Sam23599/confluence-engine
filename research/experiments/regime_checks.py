"""Regime study, part 7: last checks on the 30-day range rule. Discovery data only.

    python experiments/regime_checks.py        needs the tables from regime_base.py

  1 the daily-candle range reading must not change when later candles are cut off (look-ahead test)
  2 yardstick: random entries with exactly the same exits and costs
  3 hour of day inside the regime: the six 4-hour blocks are shuffled within each day (same shuffle for all coins and sets),
    the largest block effect of each shuffle is compared with the real one
  4 does a big 30-day move add to the range rule? One threshold only: the rounded median of the reading, chosen without
    looking at results. The reading is (close - close 30 days ago) / (ATR(14) x square root of the candles in 30 days)
"""
import os, sys, zlib
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, feats
import regime_base as RB
import regime_screen as RS
from regime_plateau import place_daily

DAY = 86_400_000


def lookahead():
    rng, bad, n = np.random.default_rng(2), 0, 0
    for sym in ("BTCUSDT", "SOLUSDT", "XRPUSDT"):
        for tf in ("5m", "15m", "1h"):
            b = lab.bars(sym, tf); full = place_daily(b, 30); per = DAY // b["step"]
            for k in np.concatenate([rng.integers(60 * per, len(full), 15), rng.integers(60, len(full) // per - 5, 5) * per]):
                cut = {x: (y[k - 45 * per:k + 1] if isinstance(y, np.ndarray) else y) for x, y in b.items()}
                n += 1; bad += not np.isclose(place_daily(cut, 30)[-1], full[k], equal_nan=True)
    print(f"1. look-ahead test of the daily range reading: {bad} differences in {n} cuts"); assert bad == 0


def rand(j):
    sym, tf = j
    b = lab.bars(sym, tf); d = feats.load(sym, tf, columns=["atr"] + (["atr_1h"] if tf == "5m" else [])); a = d["atr_1h" if tf == "5m" else "atr"].to_numpy(float)
    rng = np.random.default_rng(zlib.crc32((sym + tf).encode())); lo = max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START)))
    i = np.sort(rng.choice(np.arange(lo, len(a) - 5), 4000, replace=False)); s = rng.choice([1, -1], len(i))
    return lab.one_at_a_time(lab.simulate(b, pd.DataFrame(dict(i=i, dir=s, sl=b["c"][i] - s * 3 * a[i])), RB.X, a))


def hours(sets, m=3000):
    rng = np.random.default_rng(6); first = min(int(o.t.min()) for o in sets.values()) // DAY
    perms = np.argsort(rng.random((m, 1840, 6)), axis=2); R, F = [], []
    for nm, o in sets.items():
        o = o[o.filled & (o.why != "END")]; t = (o.t + o.tf.map(lab.STEP)).to_numpy(); y = o.net.to_numpy(); d, q = t // DAY - first, t % DAY // (4 * 3_600_000)
        ef = lambda g: np.bincount(g, y, 6) / np.maximum(np.bincount(g, minlength=6), 1) - y.mean()
        r, f = ef(q), np.array([ef(perms[z, d, q]) for z in range(m)]); sd = f.std(0); R.append(r / sd); F.append(f / sd)
        print(f"   {nm:7s} by 4-hour block from 00 UTC {np.round(r, 2)}  chance by luck {(np.abs(f / sd).max(1) >= np.abs(r / sd).max()).mean():.2f}")
    r, f = np.mean(R, 0), np.mean(F, 0); print(f"   five sets together: chance by luck {(np.abs(f / f.std(0)).max(1) >= np.abs(r / f.std(0)).max()).mean():.2f}")


if __name__ == "__main__":
    lookahead()
    print("\n2. random entries, stop 3 ATR, trail 5 ATR (5m: ATR of the 1-hour chart)")
    for tf in ("1h", "15m", "5m"):
        lab.trial("regime", f"random entries {tf}, same exits", pd.concat(lab.pmap(rand, [(s, tf) for s in lab.MAJORS], 2)), dict(tf=tf, stop=3, trail=5))
    D = {nm: RS.load(nm).query("rngpos_30d > .9") for nm in RS.NAMES[:5]}
    print("\n3. hour of day inside the regime"); hours({k: lab.one_at_a_time(d) for k, d in D.items()})
    med = {k: round(float(lab.one_at_a_time(d).mom_30d.median()), 2) for k, d in D.items()}; thr = round(float(np.median(list(med.values()))), 1)
    print(f"\n4. size of the 30-day move on top of the range rule; medians {med} -> threshold {thr}")
    for nm, d in D.items():
        a, x = lab.one_at_a_time(d), lab.one_at_a_time(d[d.mom_30d > thr])
        s = lab.trial("regime", f"{nm} | range place + 30d move > {thr}", x, dict(set=nm, place=.9, mom_30d=thr), quiet=True); z = x[x.filled & (x.why != "END")]
        w = a[a.filled & (a.why != "END")]; w = w[w.mom_30d <= thr]
        print(f"   {nm:7s} {lab.summary(a)['net']:+.3f} -> {lab.line(s)}\n           kept {len(x) / len(a):.0%}  halves {z.net[z.t < RS.MID].mean():+.3f} {z.net[z.t >= RS.MID].mean():+.3f}   removed trades {w.net[w.t < RS.MID].mean():+.3f} {w.net[w.t >= RS.MID].mean():+.3f}  {lab.diff(x, a)}")
