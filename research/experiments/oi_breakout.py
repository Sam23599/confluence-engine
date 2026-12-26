"""Question 5: do breakouts go further when open interest rises?
    python -m experiments.oi_breakout          breakouts of a 5m, 15m or 1h range
    python -m experiments.oi_breakout main     main edition 2.3 (20-day breakout, days long)

First close beyond the highest high or lowest low of the last 144 candles (5m = 12 hours), 96 (15m = 1 day) or 48 (1h = 2 days). Trade in the direction of the break at the
next open. Exits: "4h" = stop 1.5 x 1h ATR, out after 4 hours; "trail" = stop 2, trailed 3 x 1h ATR behind the best price, out after 24 hours at the latest.
OI rising = z4h >= 2 (the last 4 hours added more than twice the usual change), falling = z4h <= 0. Yardstick next to each group: the breakouts of the opposite group.
Main edition: trades of engine_v2 "v2.3" on 1h candles, one reading at the signal candle's close; the yardstick is the rest of its breakout trades."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V
from evaluate import PARTS
from experiments import oi_core as O

LOOK = {"5m": 144, "15m": 96, "1h": 48}
EXITS = {"4h": dict(stop=1.5, hold_h=4), "trail": dict(stop=2.0, hold_h=24, trail=3.0)}


def _breaks(j):
    sym, part, tf, ex = j; k = O.coin(sym, part, tf); b = k["b"]; c, n = b["c"], LOOK[tf]; hh, ll = lab.shift(lab.highest(b["h"], n), 1), lab.shift(lab.lowest(b["l"], n), 1)
    up, dn = (c > hh) & (lab.shift(c, 1) <= lab.shift(hh, 1)), (c < ll) & (lab.shift(c, 1) >= lab.shift(ll, 1)); i = np.flatnonzero(k["live"] & (up | dn) & np.isfinite(k["z4h"]) & np.isfinite(k["z1h"]))
    return O.take(k, i, np.where(up[i], 1, -1), keep=["T", "z1h", "z4h", "z24h", "d24h"], **EXITS[ex])


def _main(j):
    sym, part = j; where, _, lo, hi = PARTS[part]; k = O.coin(sym, part, "1h"); b = k["b"]; v = V.VERSIONS["v2.3"]
    t = V.backtest(v, {c: b[c] for c in "tohlc"} | dict(step=b["step"]), first=max(lab.WARMUP["1h"], int(np.searchsorted(b["t"], max(lo, lab.START))))); t = t[t.t < hi]
    for c in ("d4h", "z4h", "d24h", "z24h"): t[c] = k[c][t.i.to_numpy()]                                    # t.i = signal candle, reading of its close
    return t.assign(sym=sym, tf="1h", filled=True, T=k["T"][t.i.to_numpy()], tp1hit=t.hit1)


def sides(t): return "long {:+.2f} ({}) short {:+.2f} ({})".format(t.net[t.dir == 1].mean(), (t.dir == 1).sum(), t.net[t.dir == -1].mean(), (t.dir == -1).sum())


if __name__ == "__main__":
    if sys.argv[1:] == ["main"]:
        d = pd.concat(lab.pmap(_main, [(s, "discovery") for s in lab.MAJORS], 5), ignore_index=True); n = len(d); d = d[np.isfinite(d.d24h) & np.isfinite(d.d4h)].reset_index(drop=True); d["w"] = np.where(d.dir == 1, 1., .5)
        print(f"main 2.3 on discovery: {n} trades, {len(d)} with a reading"); O.show("oi yardstick", "main 2.3, all setups, rows with OI", d, note=sides(d)); b = d[d.setup == "B"].reset_index(drop=True); O.show("oi yardstick", "main 2.3, breakouts only", b, note=sides(b)); mid = b.d24h.median()
        for nm, m in ((f"OI 24h above its middle ({mid:.1f}%)", b.d24h > mid), ("OI 24h up 5%+", b.d24h >= 5), ("OI 24h up 10%+", b.d24h >= 10), ("OI 24h down", b.d24h < 0), ("OI 4h up 3%+", b.d4h >= 3), ("OI 24h z >= 3", b.z24h >= 3)):
            O.show("oi 5 breakout", f"main 2.3 breakout, {nm}", b[m], b[~m], dict(rule=nm), note=sides(b[m]))
        raise SystemExit
    for tf in LOOK:
        for ex in EXITS:
            d = pd.concat(lab.pmap(_breaks, [(s, "discovery", tf, ex) for s in lab.MAJORS], 5), ignore_index=True).sort_values(["sym", "i"], kind="stable").reset_index(drop=True)
            a = O.single(d); O.show("oi yardstick", f"{tf} breakout {LOOK[tf]}, {ex}, all", a, note=f"gross {a.gross.mean():+.3f} | {sides(a)}"); up, dn = O.single(d[d.z4h >= 2]), O.single(d[d.z4h <= 0])
            O.show("oi 5 breakout", f"{tf} breakout, {ex}, OI 4h rising", up, dn, dict(tf=tf, exits=ex, oi="z4h>=2"), note=f"gross {up.gross.mean():+.3f} | {sides(up)}"); O.show("oi 5 breakout", f"{tf} breakout, {ex}, OI 4h falling", dn, up, dict(tf=tf, exits=ex, oi="z4h<=0"), note=f"gross {dn.gross.mean():+.3f} | {sides(dn)}")
            if ex == "4h": h = O.single(d[d.z4h >= 6]); r = O.single(d[d.z4h < 6]); O.show("oi 5 breakout", f"{tf} breakout, {ex}, OI 4h jumping (z >= 6)", h, r, dict(tf=tf, exits=ex, oi="z4h>=6"), note=f"gross {h.gross.mean():+.3f} | {sides(h)}")
        print()
