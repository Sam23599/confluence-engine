"""Pullback family, results on every chart.

    python pullback_final.py            full statistics (reads discovery data only, adds nothing to the registry)
    python pullback_final.py register   the same, and writes them to the registry
    python pullback_final.py check      signals must not change when later candles are removed

DEEP    the one rule that passed the bar in pullback_screen.py. Daily trend up, 4h trend turned down, then the first chart
        close back above the 1h EMA200 -> buy the next open
SWEEP   did NOT pass: no better than entering at any hour with the same filter. Kept for comparison. Strong 4h trend (last 4h
        close at least 2 ATR(4h) above the 4h EMA50), a candle takes out the low of the 20 candles before it and closes back above
Both    stop 3 x ATR(14, 1h) from the signal close; then a trailing stop 8 x ATR(1h) under the highest high since entry,
        which only takes over once it is above the first stop; no target, no time limit. Shorts are the mirror image.
"any hour" enters at every full hour while the filter is on and no trade is open: what the trend alone earns.

Higher-timeframe readings use TradingView's timing (lab.htf_pine), so the numbers differ a little from the screening steps.
"""
import sys
import numpy as np
import pandas as pd
import pullback_core as P
from pullback_core import lab
from pullback_plateau import var, sweep

DEEP = "1d, 4h against"
RULES = {tf: {"DEEP": var("reclaim200" if tf == "1h" else "reclaim200_1h", DEEP), "SWEEP": sweep(),
              "any hour, 4h trend": var("every_hour"), "any hour, strong 4h trend": dict(var("every_hour"), depth=(2, 99))}
         for tf in ("1h", "15m", "5m")}


def worst_drop(f):
    """Largest fall in running R, per coin: median and worst coin."""
    dd = []
    for _, g in f.sort_values("exit_i").groupby("sym"):
        q = np.concatenate([[0], g["net"].cumsum()]); dd.append((np.maximum.accumulate(q) - q).max())
    return round(float(np.median(dd)), 1), round(float(max(dd)), 1)


def report(tf, register=False):
    T = P.grid(tf, RULES[tf], pine=True)
    for n, tr in T.items():
        if register:
            lab.trial("pullback", f"{tf} FINAL {n} (TradingView timing)", tr, params=dict(RULES[tf][n], tf=tf, note="final"), quiet=True)
        s = lab.summary(tr); p = P.parts(tr); f = tr[tr["filled"] & (tr["why"] != "END")]
        r = np.sort(f["net"].to_numpy())[::-1]; k = max(len(r) // 100, 1)
        print(f"\n[{tf}] {n}\n  {lab.line(s)}\n  halves {p['h1']:+.3f} / {p['h2']:+.3f}   long {p['long']:+.3f} ({(f['dir'] == 1).sum()}) short {p['short']:+.3f} ({(f['dir'] == -1).sum()})   by year {s['by_year']}")
        print(f"  by coin {f.groupby('sym')['net'].mean().round(2).to_dict()}")
        print(f"  stop {100 * f['riskpct'].median():.1f}% of price, cost {s['cost']:.3f} R; net at double cost {(2 * f['net'] - f['gross']).mean():+.3f}; without the best 1% of trades "
              f"{r[k:].mean():+.3f}; median trade {np.median(r):+.2f}; worst running loss per coin (median, max) {worst_drop(f)} R; {s['net'] * s['per_year']:.1f} R a year per coin")
        ref = "any hour, strong 4h trend" if n == "SWEEP" else "any hour, 4h trend"
        if n in ("DEEP", "SWEEP"):
            print(f"  against '{ref}': {lab.diff(tr, T[ref])}")


def check(coins=("ETHUSDT", "SOLUSDT"), cuts=150):
    """Rebuild every reading from candles cut off at k and compare the signal at k with the one found on the full data."""
    bad = seen = 0
    for tf in ("1h", "15m"):
        for sym in coins:
            b, D = P.load(sym, tf, pine=True); n = len(b["c"]); rng = np.random.default_rng(5)
            for name in ("DEEP", "SWEEP"):
                v = RULES[tf][name]; full = P.signals(b, D, v)[0]
                hits = full["i"].to_numpy(); hits = hits[hits > n // 2]
                for k in np.concatenate([rng.choice(hits, min(cuts // 2, len(hits)), replace=False), rng.integers(n // 2, n - 2, cuts // 2)]):
                    c = {q: (x[:k + 1] if isinstance(x, np.ndarray) else x) for q, x in b.items()}
                    E = {q: np.zeros(k + 1) for q in D}                                            # anything not rebuilt would show up as a change
                    E["atr"] = E["atr_1h"] = lab.atr(c["h"], c["l"], c["c"]); E["ema200"] = lab.ema(c["c"], 200)
                    a = P.signals(c, P.pine_readings(c, E), v)[0]
                    a, r = a[a["i"] == k][["dir", "sl"]].to_numpy(), full[full["i"] == k][["dir", "sl"]].to_numpy()
                    seen += len(r)
                    if a.shape != r.shape or not np.allclose(a, r, rtol=1e-6):
                        bad += 1
            print(tf, sym, "checked", flush=True)
    print(f"signals compared: {seen}; candles where the answer changed: {bad}")


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check()
    else:
        for tf in RULES:
            report(tf, register=sys.argv[1:] == ["register"])
