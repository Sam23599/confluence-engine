"""Before the outside gauges are used: is anything seen too early, and how good are the feeds? No returns are looked at.   python -m experiments.outside_timing [feed]

1 What moment does a Coinbase candle describe? Its close against the closes of Binance candles that open 10, 5, 0, -5, -10 minutes later: the gap must be smallest at 0.
2 Bump: one stored row is changed (its close x 1.02; a DVOL hour x 1.3). No reading at a close before that row was known may move; the reading at that very close must move
  (checked on `raw` for the premium, which has no smoothing, and on v4 for DVOL). The USDT rate's row of the same moment is changed too.
3 Cut: all files (Coinbase, USDT, DVOL and the Binance candles behind the readings) end at T. Every reading at a close up to T must stay what it was. This also covers the 30- and 90-day scales.
4 Planted errors: the same tests with the readings taken one 5-minute row too early, and with a DVOL value used from the start of its hour. Both must be caught.
All on 5m and 1h closes. `feed` prints the share of closes with a reading, coin by coin, and how often it is missing after falls."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, get_outside as G
from evaluate import PARTS
from experiments import outside_core as X

END = PARTS["discovery"][3]


def moment(sym):
    s = X.source("cb_" + X.product(sym))
    if s is None: return f"{sym:9s} no pair"
    b = lab.bars(sym, "5m"); out = []
    for k in range(-2, 3):
        j = np.searchsorted(b["t"], s["t"] + k * X.GRID); ok = j < len(b["t"]); j = np.minimum(j, len(b["t"]) - 1); ok &= b["t"][j] == s["t"] + k * X.GRID; g = 1e4 * np.log(s["c"][ok] / b["c"][j[ok]]); out.append(np.median(np.abs(g - pd.Series(g).rolling(288, min_periods=50).median().to_numpy()[: len(g)])[288:]))
    return f"{sym:9s} usual gap in 0.01% when the Binance candle opens -10, -5, 0, +5, +10 minutes from the Coinbase one: {np.round(out, 1)}"


def readings(sym, tf, edit=None, ahead=0, early=False):
    b = lab.bars(sym, tf); return b, X.at_close(b, X.build(sym, "discovery", edit, early), ahead)


def differ(a, b): return ~((a == b) | (np.isnan(a) & np.isnan(b)) | (np.abs(a - b) < 1e-9))


def ahead(j):
    """Readings that moved too early and changes that were not seen on time. fault: none, `row` (one 5-minute row early) or `dvol` (used from the start of its hour)."""
    sym, fault, tries, seed = j; kw = dict(ahead=int(fault == "row"), early=fault == "dvol"); rng = np.random.default_rng(seed); early = late = tests = there = 0; first = None
    lo = max(int(X.source("cb_" + X.product(sym))["t"][0]), int(X.source("dvol_BTC")["t"][0])) + 60 * 86_400_000
    base = {tf: readings(sym, tf, **kw) for tf in ("5m", "1h")}
    for _ in range(tries):
        T = int(rng.integers(lo, END - 10 * 86_400_000)) // X.HOUR * X.HOUR                                              # a full hour: a candle closes there on both charts
        cb = X.source("cb_" + X.product(sym))
        while T - X.GRID not in set(cb["t"][np.searchsorted(cb["t"], T - 10 * X.GRID):][:12]): T += X.HOUR             # the row must exist
        name, dv = "cb_" + X.product(sym), "dvol_ETH" if sym == "ETHUSDT" else "dvol_BTC"
        def bump(nm, z):
            if nm == name: return z | dict(c=np.where(z["t"] == T - X.GRID, z["c"] * 1.02, z["c"]))
            if nm == "cb_USDT-USD": return z | dict(c=np.where(z["t"] == T - X.GRID, z["c"] * 1.02, z["c"]))
            if nm == dv: return z | dict(c=np.where(z["t"] == T - X.HOUR, z["c"] * 1.3, z["c"]))
            return z
        def cut(nm, z): m = z["t"] + (X.HOUR if nm.startswith("dvol") else X.GRID) <= T; return {k: v[m] for k, v in z.items()}
        for what, edit in (("bump", bump), ("cut", cut)):
            for tf, (b, r0) in base.items():
                r1 = readings(sym, tf, edit, **kw)[1]; X_ = b["t"] + b["step"]; there += int(np.isfinite(r0["mu"][X_ == T]).any() and np.isfinite(r0["mur"][X_ == T]).any()); before = X_ < T if what == "bump" else X_ <= T
                for c in r0:
                    m = differ(r0[c], r1[c]); bad = int(m[before].sum()); early += bad; tests += 1
                    if bad and first is None: first = f"{what} {c} {tf}: moved {(T - int(X_[before][m[before]][0])) // 60_000} min before it was known"
                    if what == "bump" and c in ("raw", "v4") and np.isfinite(r0[c][X_ == T]).any(): late += int(not m[X_ == T].any())
    return dict(coin=sym, planted=fault, tests=tests, too_early=early, not_seen_on_time=late, corrected_there=f"{there}/{4 * tries}", first=first or "")


def feed(sym):
    k = X.coin(sym); m = k["live"]; b = k["b"]; f = m & (k["fall"] >= 1.25) & (k["T"] >= 0); d = pd.Series(k["raw"][m]).dropna(); z = X.source("cb_" + X.product(sym)); hole = 0
    if z is not None: hole = np.diff(z["t"][z["t"] < END]).max() / X.HOUR
    y = pd.Series(np.isfinite(k["p"][m])).groupby(pd.to_datetime(b["t"][m], unit="ms").year).mean().round(2).to_dict()
    return (f"{sym:9s} own reading at {np.isfinite(k['p'][m]).mean():4.0%} of closes {y}, market {np.isfinite(k['mp'][m]).mean():4.0%}, corrected {np.isfinite(k['mu'][m]).mean():4.0%}, DVOL {np.isfinite(k['v30'][m]).mean():4.0%} | after falls of 1.25+: own "
            f"{np.isfinite(k['p'][f]).mean():4.0%}, market {np.isfinite(k['mp'][f]).mean():4.0%} of {f.sum()}" + (f" | raw premium 1%..99%: {np.percentile(d, 1):+.0f} to {np.percentile(d, 99):+.0f} bp, largest {d.abs().max():.0f} | longest hole {hole:.0f} h" if len(d) else ""))


if __name__ == "__main__":
    have = [s for s in lab.MAJORS if os.path.exists(os.path.join(G.OUT, f"cb_{X.product(s)}.npz"))]
    if sys.argv[1:] == ["feed"]: print("\n".join(lab.pmap(feed, lab.MAJORS, 5))); raise SystemExit
    print("1. " + "\n   ".join(lab.pmap(moment, have, 5)), flush=True); use = [s for s in ("BTCUSDT", "ETHUSDT", "LINKUSDT", "XRPUSDT") if s in have]
    r = pd.DataFrame(lab.pmap(ahead, [(s, "none", 4, 3) for s in use] + [(use[0], "row", 2, 3), (use[-1], "row", 2, 3), (use[0], "dvol", 2, 3)], 5)); print("\n2 to 4. Changed and cut files\n" + r.to_string(index=False), flush=True)
    good = r[r.planted == "none"]; assert (r.corrected_there == [f"{4 * n}/{4 * n}" for n in [4] * len(use) + [2, 2, 2]]).all(), "the corrected premium was missing in a test"; assert good.too_early.sum() == 0 and good.not_seen_on_time.sum() == 0, "a reading is used before it was known"; assert (r[r.planted != "none"].too_early > 0).all(), "a planted error was not caught"; print("\npassed: nothing is read early, and every planted error is caught")
