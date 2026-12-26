"""Before any open interest row is used: what moment does it describe, is anything seen too early, how good is the feed?   python -m experiments.oi_timing

1 A row stamped T against the futures candles around T (majors, discovery years): value / open interest is the price at the snapshot, the taker ratio is a volume
  ratio of one candle. The offset with the smallest price gap and the highest correlation tells what the row describes.
2 No look-ahead: change one raw row at a random T. No reading at a candle close before T may move, the reading at the close at T must. On 5m, 15m and 1h.
3 No look-ahead: cut the file at T. Every reading at a close up to T must stay what it was (this includes the 30-day scales, ranks and the feed check).
4 Holes, broken stretches and units for all 17 coins (feed quality only, no returns)."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, get_metrics
from experiments import oi_core as O

END = int(pd.Timestamp("2025-01-01", tz="UTC").timestamp() * 1000)
day = lambda t: str(np.datetime64(int(t), "ms"))[:16]


def moment(sym):
    z = get_metrics.load(sym); f = lab.bars(sym, "5m", "futures"); m = (z["t"] < END) & (z["oi"] > 0); t, p, r = z["t"][m], (z["oiv"][m] / z["oi"][m]), z["tak"][m]; a, q = [], []
    for k in range(-2, 3):
        j = np.searchsorted(f["t"], t + k * O.GRID); ok = j < len(f["t"]); j = np.minimum(j, len(f["t"]) - 1); ok &= f["t"][j] == t + k * O.GRID; a.append(1e4 * np.median(np.abs(p[ok] / f["o"][j[ok]] - 1)))
        with np.errstate(all="ignore"): x = np.log(f["tb"][j] / (f["v"][j] - f["tb"][j]))
        g = ok & np.isfinite(x) & (r > 0); q.append(np.corrcoef(x[g], np.log(r[g]))[0, 1])
    return f"{sym:9s} price gap in 0.01%: {np.round(a, 1)}   taker ratio correlation: {np.round(q, 3)}"


def readings(sym, tf, edit=None):
    b = lab.bars(sym, tf); t0, g = O.grid(sym, edit); return b, O.at_close(b, t0, g)


def ahead(sym, tries=4, seed=3):
    """Number of readings that moved too early, and of tests in which the changed row was not noticed on time."""
    rng = np.random.default_rng(seed); early = unseen = tests = 0; t = get_metrics.load(sym)["t"]; t = t[(t < END) & (t > t[0] + 60 * 86_400_000)]
    base = {tf: readings(sym, tf) for tf in ("5m", "15m", "1h")}
    for _ in range(tries):
        T = int(t[rng.integers(len(t) - 5000)]) // 3_600_000 * 3_600_000                            # a full hour, so that all three charts have a close there
        def bump(z): z = {k: v.copy() for k, v in z.items()}; k = z["t"] == T; [z.__setitem__(c, np.where(k, z[c] * 1.5, z[c])) for c in ("oi", "acc", "topv", "tak")]; return z
        def cut(z): k = z["t"] <= T; return {c: (v[k] if c in get_metrics.COLS else v) for c, v in z.items()}
        for tf, (b, r0) in base.items():
            X = b["t"] + b["step"]
            for what, edit in (("bump", bump), ("cut", cut)):
                r1 = readings(sym, tf, edit)[1]; before = X < T if what == "bump" else X <= T
                for c in r0:
                    same = (r0[c] == r1[c]) | (np.isnan(r0[c]) & np.isnan(r1[c])) | (np.abs(r0[c] - r1[c]) < 1e-9); early += int((~same[before]).sum()); tests += 1
                    if what == "bump" and c in ("d1h", "d4h"): unseen += int(same[X == T].all() and np.isfinite(r0[c][X == T]).any())
    return sym, tests, early, unseen


def feed(sym):
    t0, z = O.rows(sym); bad = O.broken(z["oi"]); m = np.flatnonzero(np.isnan(z["oi"])); b = lab.bars(sym, "5m", "open"); k = (b["t"] - t0) // O.GRID; ok = (k >= 0) & (k < len(z["oi"])); p = (z["oiv"] / z["oi"])[k[ok]] / b["o"][ok]
    s = pd.Series(p).groupby(pd.to_datetime(b["t"][ok], unit="ms").strftime("%Y-%m")).median(); e = np.flatnonzero(np.diff(np.r_[0, bad.astype(int), 0])); runs = sorted(zip(e[1::2] - e[::2], e[::2]), reverse=True)[:3]
    return (f"{sym:9s} from {day(t0)[:10]}, rows missing or zero {len(m) / len(bad):.2%}, feed broken {bad.mean():.2%} of the time, longest: " + ", ".join(f"{day(t0 + a * O.GRID)} {n / 12:.0f}h" for n, a in runs)
            + f"; price in the row / spot price, monthly medians {s.min():.4f} to {s.max():.4f}; top-trader ratio missing {np.isnan(z['topv']).mean():.0%}, taker {np.isnan(z['tak']).mean():.0%}")


if __name__ == "__main__":
    print("1. Offsets of the futures candle's open: -10, -5, 0, +5, +10 minutes from the stamp"); print("\n".join(lab.pmap(moment, lab.MAJORS, 5)), flush=True)
    r = pd.DataFrame(lab.pmap(ahead, ["BTCUSDT", "SOLUSDT", "DOGEUSDT"], 3), columns=["coin", "tests", "moved too early", "change not seen on time"]); print("\n2 and 3. Changed and cut files\n" + r.to_string(index=False), flush=True)
    print("\n4. The feed"); print("\n".join(lab.pmap(feed, lab.MAJORS + lab.VALID_COINS, 5)))
