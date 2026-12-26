"""Is "buy when DVOL is at its 30-day high" only ordinary volatility, or a buy after a fall? Yardsticks for it (not variants).   python -m experiments.outside_disguise [part] [down]

All rows are closes with a DVOL reading, all trades are buys with a stop of 3 x 1h ATR, out after 24 hours, one at a time per coin, and as many trades as the DVOL rule makes:
  ATR high        the coin's own 1h ATR in % at the top of its last 30 days          market ATR high   the same for Bitcoin's ATR (Ether's for Ether), as DVOL is a market reading
  fall 1d, 3d     price fell the most over 1 or 3 days, in daily ATRs                low               close at its 30-day low
`down` = only in a full daily downtrend of the coin. That table was added after the look at the checks and was run on discovery only.
A second table: trades of the DVOL rule split by the rank of the market's ATR, and buys at a high ATR split by the rank of DVOL."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from evaluate import PARTS
from experiments import oi_core as O, outside_core as X, outside_trigger as R
from experiments.oi_crowd import cut


def state(sym, part):
    k = dict(X.coin(sym, part)); b = k["b"]; c = b["c"]; k["atr30"] = X.rank(k["atrpct"]); m = X.coin("ETHUSDT" if sym == "ETHUSDT" else "BTCUSDT", part); r = X.rank(m["atrpct"]); j = np.searchsorted(m["b"]["t"], b["t"]); j = np.minimum(j, len(r) - 1)
    k["matr30"] = np.where(m["b"]["t"][j] == b["t"], r[j], np.nan); k["f1"], k["f3"], k["low"] = (lab.shift(c, 288) - c) / k["D"], (lab.shift(c, 864) - c) / k["D"], 1 - k["prank"]; return k


def _rows(j):
    sym, part, col, least = j; k = state(sym, part); k["x"] = k[col]; i = np.flatnonzero(k["live"] & np.isfinite(k["v30"]) & np.isfinite(k[col]) & (k[col] >= least)); return O.take(k, i, 1, stop=3.0, hold_h=24, keep=["T", "x", "v30", "matr30", "atr30", "f1", "f3", "prank"])


def rows(col, least, part="discovery"): return pd.concat(lab.pmap(_rows, [(s, part, col, least) for s in PARTS[part][1]], 5), ignore_index=True).sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def table(part="discovery", down=""):
    pick = lambda d: d[d["T"] == -1].reset_index(drop=True) if down else d; tag = " (after the look, downtrend)" if down else ""; t = O.single(pick(rows("v30", .98, part))); s = lab.summary(t, boot=0); print(f"DVOL in the top 2% of 30 days, buy, 24h: n={len(t)} net {t.net.mean():+.3f} t {s['t']:+.1f} weeks {s['weeks']} | when it fires: market ATR rank (middle value) {t.matr30.median():.2f}, own ATR rank {t.atr30.median():.2f}, move of the last day {-t.f1.median():+.1f} ATR, price rank {t.prank.median():.2f}")
    for col, least, nm in (("atr30", .9, "own ATR high"), ("matr30", .9, "market ATR high"), ("f1", .5, "fall over 1 day"), ("f3", .5, "fall over 3 days"), ("low", .9, "close at its 30-day low")):
        y, L = cut(pick(rows(col, least, part)), len(t)); lab.trial("outside yardstick", f"{'' if part == 'discovery' else part + ' '}{nm}, buy 24h, as many as DVOL high{tag}", y, dict(level=float(L)), where=part, quiet=True); v = O.versus(t, y); print(f"  {nm:26s} level {L:5.2f} n={len(y):5d} net {y.net.mean():+.3f} t {lab.summary(y, boot=0)['t']:+.1f} | DVOL rule minus this {v['diff']:+.3f} (t {v['t']:+.1f})", flush=True)
    a = O.single(pick(rows("matr30", .9, part))); f = lambda g: f"{g.net.mean():+.3f} ({len(g)}, t {lab.summary(g, boot=0).get('t', 0):+.1f})" if len(g) > 4 else f"({len(g)})"
    print("  DVOL rule by the market's ATR rank: " + ", ".join(f"{nm} {f(t[m])}" for nm, m in (("below 0.9", t.matr30 < .9), ("0.9 and more", t.matr30 >= .9)))); print("  buys at a market ATR rank of 0.9 and more, by DVOL's rank: " + ", ".join(f"{nm} {f(a[m])}" for nm, m in (("below 0.9", a.v30 < .9), ("0.9 to 0.98", (a.v30 >= .9) & (a.v30 < .98)), ("0.98 and more", a.v30 >= .98))))


if __name__ == "__main__": table(*sys.argv[1:3])
