"""Breadth 9: company as a rule that can be traded. The filter is applied before the trades are picked, so a coin that falls first can still be
bought later, when others have joined and its own fall is still deep enough. Every version is compared with the plain rule (own fall >= k) cut
to the same number of trades. q100 needs four symbols (Bitcoin, Ethereum, BNB, XRP; the chart's own coin does not count)."""
from breadth_lib import *
from breadth_8_company import add_company
from breadth_7_crowding import capped, show

if __name__ == "__main__":
    d = add_company(load()); up = d["T"] == 1; keep = {}
    V = [("5m f4>=1, any of nine others in company", 1.0, d.r100 >= 1), ("5m f4>=1, 2+ of nine others", 1.0, d.r100 >= 2), ("5m f4>=1, 4+ of nine others", 1.0, d.r100 >= 4),
         ("5m f4>=1, 1+ of the four references", 1.0, d.q100 >= 1), ("5m f4>=1, 2+ of the four references", 1.0, d.q100 >= 2), ("5m f4>=1, Bitcoin or Ethereum", 1.0, d.two >= 1),
         ("5m f4>=1.25, 1+ of the four references", 1.25, d.q100 >= 1), ("5m f4>=0.8, 1+ of the four references", .8, d.q100 >= 1)]
    for nm, k, m in V:
        t = keep[nm] = take(d, up & (d.f4 >= k) & m, nm, dict(k=k, rule=nm))
        y, ky = matched(d, len(t), name=nm, quiet=True); print(f"        plain rule with k {ky:.2f}: {ok(y).net.mean():+.3f} R on {len(y)} trades, {ok(y).net.sum() / 5:+.0f} R a year; worst day {ok(y).groupby(ok(y).t // 86_400_000).net.sum().min():+.1f}")
        versus(t, y, "over the plain rule")
    lone = take(d, up & (d.f4 >= 1) & (d.q100 == 0), "5m f4>=1, none of the four references", dict(k=1, rule="alone"))
    versus(keep["5m f4>=1, 1+ of the four references"], lone, "in company over alone")
    print("\nwith a cap of three open trades, deepest fall first")
    show("5m f4>=1, 1+ of four references, cap 3", capped(d, up & (d.f4 >= 1) & (d.q100 >= 1), 3), dict(k=1, q100=1, cap=3))
