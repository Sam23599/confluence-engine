"""A second exam, on years this project had never loaded: Bitfinex, November 2013 to December 2017.

Written on 26 December 2026 before the candles were read. Why: 2026 was a falling year, the scalp failed in it and the main edition earned
little. 2014 and early 2015 were a falling market too, and no rule here was ever looked at on them.

What is tested: main 2.3 and scalp 1.5 as they are. Comparison only: steady, two take-profits, scalp 1.0, random entries with the trend.
Data: seven coins against the dollar, each from its 201st day on. Costs as everywhere (0.14% for buying and selling), although trading
was dearer then, and candles were thin: a good result here is weaker evidence than one from Binance.

Marks, the same as for the locked box: pass = average at or above the expected value (+0.13 R main, +0.10 R scalp) and the whole 90% range
above zero; fail = average below zero and a range that does not reach the expected value; anything else = in line, not proven.
Also shown: every calendar year and every coin.

Repaired after the first run: the random entries of the main edition also fell into hours without any trading, where the stop is almost zero
and the result per unit of risk explodes (-19 R). They now need a stop of 0.4% or more, like the narrowest one of main 2.3 here (0.42%).
Added after the first run: the results at 0.4% costs, about what Bitfinex charged for two market orders then, and with winners cut at 10 R.

What may follow from it: nothing in the rules, and the scalp stays on paper whatever comes out. It only says how much to blame on the year 2026.

    python get_before_2018.py
    python -m experiments.before_2018
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import candidates as C, lab, scoreboard as S
from evaluate import MS, PARTS

COINS = [c + "USD" for c in ("BTC", "LTC", "ETH", "ETC", "ZEC", "XMR", "DSH")]
WHERE, LO, HI = "before-2018", MS("2013-04-01"), MS("2018-01-01")
PARTS["before-2018"] = (WHERE, COINS, LO, HI)
EXPECTED = {"v2.3": .13, "s1.5": .10}


def chance(j):
    """Random entries as in yardsticks.py, without the dead hours."""
    kind, s, seed = j; tf = "1h" if kind == "main" else "5m"; b = lab.bars(s, tf, WHERE); f = C.random_trend if kind == "main" else C.random_fall
    ev, x, a = f(b, None, per_day=.25, seed=seed); ev = ev[(ev.i >= lab.WARMUP[tf]) & (np.abs(ev.sl / b["c"][ev.i] - 1) >= .004)]
    if not len(ev): return seed, 0.0, 0.0, 0
    t = lab.one_at_a_time(lab.simulate(b, ev, x, a)); t = t[t.filled]; w = np.where(t.dir == 1, 1, .5) if kind == "main" else np.ones(len(t))
    return seed, float((w * t.net).sum()), float(w.sum()), len(t)


def verdict(row, want):
    if row["trade_weeks"] < 15: return "NOT PROVEN (too few weeks)"
    if row["per_risk"] >= want and row["low5"] > 0: return "PASS"
    if row["per_risk"] < 0 and row["high95"] < want: return "FAIL"
    return "in line, not proven"


if __name__ == "__main__":
    years = S.calendar_years(COINS, WHERE, LO, HI); print(f"{years:.1f} coin-years")
    for name in ("v2.3", "v2.3 steady", "s1.5", "s1.5 marks", "s1.0"):
        t = pd.concat([x for x in lab.pmap(S.v2_trades, [(name, c, WHERE, LO, HI) for c in COINS], 4) if len(x)], ignore_index=True)
        r = S.table(name, t, "before-2018", years)
        print(f"\n{name}: {r['trades']} trades, {r['trade_weeks']} weeks, won {r['win']}%, per unit of risk {r['per_risk']:+.3f} [{r['low5']:+.3f}, {r['high95']:+.3f}], long {r['long']} short {r['short']}, coins {r['coins']}"
              + (f"  ->  {verdict(r, EXPECTED[name])}" if name in EXPECTED else ""))
        w = t["size"]; k = 100 * (t.ref - t.stop).abs() / t.ref; dear = t.gross - .4 / k
        print(f"   at 0.4% costs {(w * dear).sum() / w.sum():+.3f}   winners cut at 10 R {(w * t.net.clip(upper=10)).sum() / w.sum():+.3f}")
        y = pd.to_datetime(t["t"], unit="ms").dt.year; g = pd.DataFrame(dict(y=y, w=w, r=w * t.net, s=t.sym)).groupby
        print("   by year: " + "  ".join(f"{k}: {x.r.sum() / x.w.sum():+.2f} ({len(x)})" for k, x in g("y")))
        print("   by coin: " + "  ".join(f"{k[:-3]}: {x.r.sum() / x.w.sum():+.2f} ({len(x)})" for k, x in g("s")))
    for kind in ("main", "scalp"):
        r = pd.DataFrame(lab.pmap(chance, [(kind, s, 100 + k) for s in COINS for k in range(20)], 6), columns=["seed", "sum", "w", "n"]).groupby("seed").sum(); m = r["sum"] / r.w
        print(f"\nrandom entries, {kind}: {m.mean():+.3f} ({m.min():+.2f} to {m.max():+.2f})")
