"""Breadth 1: baselines. The plain fast-fall buy at several depths over 1, 2 and 4 hours (own daily trend up), and random buys with the
same exits: anywhere, in a daily uptrend, and in a daily uptrend while Bitcoin is falling."""
from breadth_lib import *

d, r = load("falls"), load("random"); up = d["T"] == 1
for col, ks in (("f4", (.5, .65, .8, 1.0, 1.25, 1.5)), ("f2", (.5, .7, .85, 1.1)), ("f1", (.5, .65, .8, 1.0))):
    for k in ks: take(d, up & (d[col] >= k), f"5m base {col}>={k}", dict(col=col, k=k))
U = r["T"] == 1; Y = "breadth-yardstick"
take(r, U, "5m random, day up", {}, fam=Y)
take(r, U & (r.B_f4 >= .5) & (r.sym != "BTCUSDT"), "5m random, day up, BTC fell >= .5 in 4h", {}, fam=Y)
take(r, U & (r.B_f4 < .5) & (r.f4 < .5), "5m random, day up, no fall", {}, fam=Y)
