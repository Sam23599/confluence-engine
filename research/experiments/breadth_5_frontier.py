"""Breadth 5: does a market reading beat simply asking for a deeper own fall? Each idea is written as one number, and its threshold is set so
that it gives the same number of trades as the plain rule (own 4h fall >= k). Three trade counts: about 14, 27 and 46 a year per coin.
Then the filters found in the buckets, each against the plain rule cut to the same number of trades."""
from breadth_lib import *

d = load(); up = d["T"] == 1
d["mean4"] = (d.B_f4 + d.E_f4) / 2
IDEAS = {"own 4h alone": d.f4,
         "own + ETH, 4h": (d.f4 + d.E_f4) / 2,
         "own + BTC, 4h": (d.f4 + d.B_f4) / 2,
         "own 4h + own 1h": (d.f4 + d.f1) / 2,
         "own 4h + own 1h + ETH 4h + ETH 1h": (d.f4 + d.f1 + d.E_f4 + d.E_f1) / 4,
         "own 4h + half of ETH 1h": (d.f4 + .5 * d.E_f1) / 1.5,
         "smaller of own and ETH, 4h": np.minimum(d.f4, d.E_f4)}


def threshold(col, n, lo=.1, hi=3.0):
    for _ in range(14):
        k = (lo + hi) / 2; m = up & (d[col] >= k) & (d.f4 >= .5)
        lo, hi = (k, hi) if len(lab.one_at_a_time(d[m])) > n else (lo, k)
    return k


for n in (655, 1239, 2162):
    print(f"\nabout {n} trades"); ref = None
    for nm, x in IDEAS.items():
        d["x"] = x; k = threshold("x", n)
        t = take(d, up & (d.x >= k) & (d.f4 >= .5), f"5m {nm} >= {k:.2f}", dict(idea=nm, k=round(k, 3), n_target=n), quiet=(nm == "own 4h alone" and False), more=True)
        if ref is None: ref = t
        else: versus(t, ref, "over own 4h alone")
print("\nfilters on own fall >= 1.0, against the plain rule with the same number of trades")
for nm, m in {"ETH 4h fall >= 1.0": d.E_f4 >= 1, "ETH 4h fall >= 0.7": d.E_f4 >= .7, "80% of coins down .75": d.share >= .8, "BTC daily trend up": d.B_T == 1}.items():
    t = take(d, up & (d.f4 >= 1) & m, f"5m f4>=1 & {nm}", dict(filter=nm)); y, k = matched(d, len(t), name=nm, quiet=True)
    print(f"        plain rule with k {k:.2f}: {ok(y).net.mean():+.3f} R on {len(y)} trades"); versus(t, y, "over the plain rule")
