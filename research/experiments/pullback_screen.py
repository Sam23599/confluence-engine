"""Pullback family, step 1: which dip-buying trigger adds anything to simply being in the trend?

    python pullback_screen.py 1h|15m|5m

Running a step again adds its rows to the registry again. The numbers to use are in pullback_final.py.

Same exit everywhere: stop 3 x ATR(1h), trailing stop 5 x ATR(1h) from the best price, no target, no time stop.
Yardstick: "every_hour" enters at any full hour while the same trend filter is on (one position at a time).

Bar, written before the first run. A trigger counts as an edge of its own only if
  1. net R per trade is positive in 2020-2022 and in 2023-2024,
  2. at least 7 of 10 coins are positive,
  3. neighbouring settings are positive too,
  4. it beats the yardstick with the same trend filter and exits in about 90% of week resamples (lab.diff).
Failing only number 4 means: the profit is the trend, not the dip.
"""
import os, sys, tempfile
import pandas as pd
import pullback_core as P
from pullback_core import lab

TRIGS = {"1h": ["ema21", "ema50", "ema200", "rsi2_10", "rsi14_40", "macd", "down3", "sweep20", "dipbreak"],
         "15m": ["ema50", "ema200", "rsi2_10", "rsi14_40", "macd", "sweep20", "dipbreak"],
         "5m": ["ema200", "rsi14_40", "sweep20", "dipbreak"]}
TRENDS = {"1h": ["4h", "1d", "4h+1d"], "15m": ["4h", "4h+1d"], "5m": ["4h", "4h+1d"]}
OUT = os.environ.get("PULLBACK_OUT", os.path.join(tempfile.gettempdir(), "pullback"))      # trades of each step; step 3 reads step 2's
os.makedirs(OUT, exist_ok=True)


def show(tf, V, T, base=None, tag=""):
    """Register and print every variant; `base` maps a variant name to the name of its yardstick."""
    rows = []
    for n, tr in T.items():
        s = lab.trial("pullback", f"{tf} {n}", tr, params=dict(V[n], tf=tf, note=tag), quiet=True)
        p = P.parts(tr)
        d = lab.diff(tr, T[base[n]]) if base and base.get(n) in T and base[n] != n else {}
        fill = tr["filled"].mean()
        rows.append(dict(variant=n, n=s["n"], yr=s.get("per_year"), win=s.get("win"), gross=s.get("gross"), net=s.get("net"), t=s.get("t"),
                         pf=s.get("pf"), R_yr=s.get("net", 0) * s.get("per_year", 0), coins=s.get("coins_pos"), **p, fill=fill,
                         vs_base=d.get("diff"), p_better=d.get("p_better"), hold=s.get("hold_h")))
    r = pd.DataFrame(rows)
    print(r.round(3).to_string(index=False), flush=True)
    return r


if __name__ == "__main__":
    tf = sys.argv[1]
    V, base = {}, {}
    for tr in TRENDS[tf]:
        for g in ["every_hour"] + TRIGS[tf]:
            n = f"{g} | trend {tr} | stop3 trail5"
            V[n] = dict(trig=g, trend=tr, stop=3, ex=P.TRAIL5)
            base[n] = f"every_hour | trend {tr} | stop3 trail5"
    T = P.grid(tf, V)
    r = show(tf, V, T, base, "screen")
    pd.concat([t.assign(variant=n) for n, t in T.items()]).to_parquet(os.path.join(OUT, f"pullback_screen_{tf}.parquet"))
    r["trig"], r["trend"] = r.variant.str.split(" | ", regex=False).str[0], r.variant.str.split(" | ", regex=False).str[1]
    print(r.groupby("trig")[["gross", "net", "h1", "h2", "long", "short", "vs_base"]].mean().round(3).sort_values("net").to_string())
    print(r.groupby("trend")[["gross", "net", "h1", "h2", "long", "short"]].mean().round(3).to_string())
