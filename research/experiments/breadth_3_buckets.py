"""Breadth 3: the same readings as trades. Own fall in three depth buckets, each cut in three equal parts by a market reading (edges come from
the reading's own distribution, never from results). Own daily trend up; Bitcoin itself is left out where the reading is Bitcoin's."""
from breadth_lib import *

d = load(); up = d["T"] == 1; alt = d.sym != "BTCUSDT"
deep = {"0.5-0.75": (d.f4 >= .5) & (d.f4 < .75), "0.75-1": (d.f4 >= .75) & (d.f4 < 1), ">=1": d.f4 >= 1}
READ = {"B_f4": ("Bitcoin's 4h fall", alt), "B_f1": ("Bitcoin's last-hour fall", alt), "share": ("share of coins down .75 in 4h", up), "ex4": ("own minus Bitcoin's 4h fall", alt)}
rows = []
for c, (txt, who) in READ.items():
    print(f"\n{txt}")
    for nm, m in deep.items():
        base = up & who & m; e1, e2 = np.nanquantile(d.loc[base, c], [1 / 3, 2 / 3])
        parts = [("low", d[c] <= e1), ("mid", (d[c] > e1) & (d[c] <= e2)), ("high", d[c] > e2)]
        tr = [take(d, base & p, f"5m own {nm} x {c} {q} ({e1:.2f}/{e2:.2f})", dict(own=nm, reading=c, part=q, e1=float(e1), e2=float(e2)), quiet=True) for q, p in parts]
        s = []
        for (q, _), t in zip(parts, tr):
            z = lab.summary(t, boot=0); h = ok(t); s.append(f"{q}: {z['net']:+.3f} win {z['win']:.0f}% n {z['n']} (20-22 {h[h.yr <= 2022].net.mean():+.2f}, 23-24 {h[h.yr >= 2023].net.mean():+.2f})")
        g = lab.diff(tr[2], tr[0]); print(f"  own {nm:9s} edges {e1:+.2f}/{e2:+.2f} | " + " | ".join(s) + f" | high-low {g['diff']:+.3f} [{g['lo']:+.3f},{g['hi']:+.3f}]")
