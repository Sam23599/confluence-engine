"""A second exam, on years this project had never loaded: Bitfinex, November 2013 to December 2017.

Written on 26 December 2026 before the candles were read. Why: 2026 was a falling year, the scalp failed in it and the main edition earned
little. 2014 and early 2015 were a falling market too, and no rule here was ever looked at on them.

What is tested: main 2.3 and scalp 1.5 as they are. Comparison only: steady, two take-profits, scalp 1.0, random entries with the trend.
Data: seven coins against the dollar, each from its 201st day on. Costs as everywhere (0.14% for buying and selling), although trading
was dearer then, and candles were thin: a good result here is weaker evidence than one from Binance.

Marks, the same as for the locked box: pass = average at or above the expected value (+0.13 R main, +0.10 R scalp) and the whole 90% range
above zero; fail = average below zero and a range that does not reach the expected value; anything else = in line, not proven.
Also shown: every calendar year and every coin.

What may follow from it: nothing in the rules, and the scalp stays on paper whatever comes out. It only says how much to blame on the year 2026.

    python get_before_2018.py
    python -m experiments.before_2018
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import lab, scoreboard as S, yardsticks as Y
from evaluate import MS, PARTS

COINS = [c + "USD" for c in ("BTC", "LTC", "ETH", "ETC", "ZEC", "XMR", "DSH")]
WHERE, LO, HI = "before-2018", MS("2013-04-01"), MS("2018-01-01")
PARTS["before-2018"] = (WHERE, COINS, LO, HI)
EXPECTED = {"v2.3": .13, "s1.5": .10}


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
        w = t["size"]; y = pd.to_datetime(t["t"], unit="ms").dt.year; g = pd.DataFrame(dict(y=y, w=w, r=w * t.net, s=t.sym)).groupby
        print("   by year: " + "  ".join(f"{k}: {x.r.sum() / x.w.sum():+.2f} ({len(x)})" for k, x in g("y")))
        print("   by coin: " + "  ".join(f"{k[:-3]}: {x.r.sum() / x.w.sum():+.2f} ({len(x)})" for k, x in g("s")))
    for kind in ("main", "scalp"):
        r = pd.DataFrame(lab.pmap(Y.job, [(kind, s, "before-2018", 100 + k) for s in COINS for k in range(20)], 6), columns=["seed", "sum", "w", "n"]).groupby("seed").sum(); m = r["sum"] / r.w
        print(f"\nrandom entries, {kind}: {m.mean():+.3f} ({m.min():+.2f} to {m.max():+.2f})")
