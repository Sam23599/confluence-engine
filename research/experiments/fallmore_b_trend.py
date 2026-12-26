"""Part (b): which market lets the fast-fall buy work. Exclusive cells of the daily trend x size of the fall, each next to random buys
in the same cell, then other trend readings, alone and as a split inside the uptrend. 5m chart, stop 1.5 ATR of 1h, out after 4 hours."""
from fallmore_core import *

CELL = dict(up="T==1", mixed_above200="T==0 & a200==1", mixed_below200="T==0 & a200==-1", down="T==-1")

if __name__ == "__main__":
    print("random buys in the same cell"); RN, SN = run("b yard", [dict(name=f"random {k}", q=f"rnd & {x}") for k, x in CELL.items()], family="fallmore-yardstick")
    print("\ncells of the daily trend x size of the 4h fall")
    V = [dict(name=f"{k} {s}", q=f"sig & {x} & f4>={s}") for k, x in CELL.items() for s in (1.0, 1.25, 1.5, 2.0)]
    R, S = run("b cell", V)
    for v in V:
        k = v["name"].split()[0]; q = lab.diff(R[v["name"]], RN[f"random {k}"]); print(f"   {v['name']:22s} better than random buys by {q['diff']:+.3f} [{q['lo']:+.3f},{q['hi']:+.3f}]")
    print("\none trend reading instead of the daily trend (size 1.0)")
    A = dict(only_above200="a200==1", only_above50="a50==1", cross_only="cr==1", week_up="wk>0", month_up="mo>0", upper_half_30d="p30b>=.5", t4_up_before="t4b>.9", month_up_above200="mo>0 & a200==1")
    run("b alone", [dict(name=k, q=f"sig & {x} & f4>=1") for k, x in A.items()])
    print("\nsplits inside the strict daily uptrend (size 0.8)")
    P = dict(week_up="wk>0", week_down="wk<=0", month_up="mo>0", month_down="mo<=0", p30_top="p30b>=.8", p30_mid="p30b>=.5 & p30b<.8", p30_low="p30b<.5", t4_up="t4b>.9", t4_not_up="t4b<=.9")
    run("b inside up", [dict(name=k, q=f"sig & T==1 & {x} & f4>=.8") for k, x in P.items()])
    print("\nfall measured in 1h ATRs instead of daily ATRs, strict uptrend")
    run("b unit", [dict(name=f"fall in U {x}", q=f"sig & T==1 & f4*D/U>={x}") for x in (4, 5, 6, 7)])
