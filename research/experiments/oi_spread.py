"""Top traders against the crowd, discovery only.   python -m experiments.oi_spread [fit | sum]

oi_last showed that the long/short account ratio of the top traders points the right way where the ratio of all accounts points the wrong way. Reading: rank in 30 days of
log(ratio of top traders by accounts / ratio of all accounts). High = the big accounts are longer than the crowd: buy. Low: short. Highest and lowest 2% or 5%, out after 24 (or 4) hours,
stop 3 x 1h ATR. fit: only the regressions. sum: both ratios added up, with as many trades as the crowd rule. The top-trader ratio is missing from February to mid December 2022, so this leaves out most of the bear market. Next to it: the plain crowd rule on the same rows."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from evaluate import PARTS
from experiments import oi_core as O
from experiments.oi_crowd import state, cut, fit, BACK
from experiments.oi_crowd2 import split


def _load(sym, part="discovery"):
    k = state(sym, part); t0, z = O.rows(sym); x = np.log(pd.Series(z["topn"]).ffill(limit=2) / pd.Series(z["acc"]).ffill(limit=2)); k["spread"] = O.at_close(k["b"], t0, dict(a=O.rank(x).to_numpy()))["a"]; k["ok"] = k["live"] & np.isfinite(k["spread"]) & np.isfinite(k["acc"]); return k


def _sig(j):
    sym, part, kind, lim, hold = j; k = _load(sym, part); a = 1 - k["spread"] if kind == "spread" else k["acc"]; i = np.flatnonzero(k["ok"] & ((a <= lim) | (a >= 1 - lim))); return O.single(O.take(k, i, np.where(a[i] <= lim, 1, -1), stop=3.0, hold_h=hold, keep=["T"]))


def rule(kind, lim, hold, part="discovery"): return pd.concat(lab.pmap(_sig, [(s, part, kind, lim, hold) for s in PARTS[part][1]], 5), ignore_index=True)


def _sum(j):
    sym, part, least = j; k = _load(sym, part); x = k["spread"] - k["acc"]; k["x"] = np.abs(x); i = np.flatnonzero(k["ok"] & (k["x"] >= least)); return O.take(k, i, np.where(x[i] > 0, 1, -1), stop=3.0, hold_h=24, keep=["T", "x"])


def both(n, part="discovery", least=.75):
    """Buy when rank of the spread minus rank of the crowd passes a level, short below minus the level; the level gives n trades."""
    return cut(pd.concat(lab.pmap(_sum, [(s, part, least) for s in PARTS[part][1]], 5), ignore_index=True).sort_values(["sym", "i"], kind="stable").reset_index(drop=True), n)


def _hours(sym):
    k = _load(sym); c = k["b"]["c"]; m = k["ok"] & np.isfinite(k["m30d"]) & np.isfinite(k["place"]) & ((k["b"]["t"] + 300_000) % 3_600_000 == 0); i = np.flatnonzero(m); i = i[i + 288 < len(c)]
    return pd.DataFrame(dict(sym=sym, t=k["b"]["t"][i], spread=k["spread"][i], acc=k["acc"][i], place=k["place"][i], f4=(c[i + 48] - c[i]) / k["D"][i], f24=(c[i + 288] - c[i]) / k["D"][i]) | {"m" + n: k["m" + n][i] for n in BACK})


def _years(sym): return _load(sym)["ok"].sum() * O.GRID / O.YEAR


if __name__ == "__main__":
    if "sum" in sys.argv:
        y = sum(lab.pmap(_years, lab.MAJORS, 5)); q = rule("crowd", .02, 24); t, L = both(len(q)); O.show("oi 6 crowd", "top traders and crowd together, 24h", t, q, dict(kind="sum", level=float(L)), years=y, note=f"level {L:.3f}, yard = plain crowd rule 2%, same rows"); print(split(t)); raise SystemExit
    y = sum(lab.pmap(_years, lab.MAJORS, 5)); h = pd.concat(lab.pmap(_hours, lab.MAJORS, 5), ignore_index=True); price = ["m" + n for n in BACK] + ["place"]; print(f"{y:.1f} coin-years with both ratios")
    for f in ("f4", "f24"): a, b, c = fit(h, f, ["spread"])["spread"], fit(h, f, ["spread"] + price)["spread"], fit(h, f, ["spread", "acc"] + price); print(f"next {f[1:]}h, spread rank 0 to 1: alone {a[0]:+.3f} (t {a[1]:+.1f}), with price {b[0]:+.3f} (t {b[1]:+.1f}), with price and crowd {c['spread'][0]:+.3f} (t {c['spread'][1]:+.1f}); crowd then {c['acc'][0]:+.3f} (t {c['acc'][1]:+.1f})")
    lab.trial("oi regression", "top traders minus crowd on the next 24h", rule("crowd", .02, 24), dict(alone=a, with_price=b, with_price_and_crowd=c["spread"]), quiet=True)
    if "fit" in sys.argv: raise SystemExit
    for lim, hold in ((.02, 24), (.05, 24), (.02, 4)):
        t, q = rule("spread", lim, hold), rule("crowd", lim, hold); O.show("oi 6 crowd", f"top traders minus crowd, {lim:.0%} each side, {hold}h", t, q, dict(kind="spread", lim=lim, hold=hold), years=y, note="yard = plain crowd rule, same rows"); print(split(t))
