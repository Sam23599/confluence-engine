"""Regime study, part 9: is the range rule more than "be long in a bull market"? Discovery data only.

    python experiments/regime_sides.py        needs the tables from regime_base.py

Splits results that were already counted: change in net R per trade from the range rule for longs and shorts separately
(each traded one position at a time) in both halves, and for Bitcoin and Ethereum alone (large already in 2020, so not
picked with hindsight). If the rule only caught the bull market, shorts would not improve.
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab
import regime_screen as RS

net = lambda o, k=None: float((o if k is None else o[k]).net.mean())


def pair(d):
    ok = lambda o: o[o.filled & (o.why != "END")]
    return ok(lab.one_at_a_time(d)), ok(lab.one_at_a_time(d[d.rngpos_30d > .9]))


if __name__ == "__main__":
    print("net R per trade without -> with the range rule   (halves 2020-22 | 2023-24)")
    for nm in RS.NAMES[:5]:
        d = RS.load(nm)
        for t, q in (("long", d[d.dir == 1]), ("short", d[d.dir == -1]), ("BTC+ETH", d[d.sym.isin(["BTCUSDT", "ETHUSDT"])])):
            a, f = pair(q); h = [(net(a, a.t < RS.MID), net(f, f.t < RS.MID)), (net(a, a.t >= RS.MID), net(f, f.t >= RS.MID))]
            print(f"  {nm:7s}{t:8s} {net(a):+.3f} -> {net(f):+.3f}  n={len(f):5d}   " + " | ".join(f"{x:+.3f} -> {y:+.3f}" for x, y in h) + f"   {lab.diff(f, a)}")
