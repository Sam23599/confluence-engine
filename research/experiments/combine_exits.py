"""Main edition, step 5: one exit plan for all modules. Stop 3/4/6 x trail 6/8/10 ATR(1h), or leaving when the trend score reaches the
opposite 30, with and without a first take-profit (a third or half at 1, 1.5 or 2 R). R is the distance to the first stop, so R per
trade is not comparable between stops: compare R per year, the largest fall, their ratio and the weekly Sharpe.

    python experiments/combine_exits.py plain | targets | score | longer

longer: is the score a good exit, or does it only hold longer? Wider trails that stay in the market about as long.
"""
import sys
from combine_core import *

BD = ["BO20", "DEEP"]
TP = [(f, x) for x in (1.0, 1.5, 2.0) for f in (1 / 3, 1 / 2)]
done = {(3, 8, None), (5, 8, None), (3, 0, 30), (5, 0, 30)}                                                   # counted in earlier steps
nm = lambda p: f"stop {p['stop']} " + (f"trail {p['trail']}" if p["trail"] else "score exit") + (f", {'half' if p.get('f1') == .5 else 'third'} at {p['tp1']}R" if p.get("tp1") else "") + (" then even" if p.get("be") else "")


def go(names, tag, p, log=True):
    return show(f"{tag} {nm(p)}", *run(names, **p), dict(modules=names, **p), log=log)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "plain":
        for s in (3, 4, 6):
            for t in (6, 8, 10): go(BD, "BO20+DEEP", dict(stop=s, trail=t), (s, t, None) not in done)
            go(BD, "BO20+DEEP", dict(stop=s, trail=0, leave=30), (s, 0, 30) not in done)
    if what == "targets":
        for base in (dict(stop=3, trail=8), dict(stop=6, trail=10), dict(stop=4, trail=0, leave=30), dict(stop=6, trail=0, leave=30)):
            for f, x in TP: go(BD, "BO20+DEEP", dict(base, tp1=x, f1=f))
    if what == "score":
        for s in (4, 6, 8): go(["SCORE"], "SCORE", dict(stop=s, trail=0, leave=30))
        for f, x in TP: go(["SCORE"], "SCORE", dict(stop=5, trail=0, leave=30, tp1=x, f1=f))
    if what == "longer":
        from combine_second_signal import block_boot
        a = go(BD, "BO20+DEEP", dict(stop=5, trail=0, leave=30), False); base = run(BD, stop=5, trail=0, leave=30)
        go(BD, "BO20+DEEP", dict(stop=5, trail=8), False); print("      score exit minus this:", block_boot(base[1], run(BD, stop=5, trail=8)[1]))
        for t in (12, 16):
            p = dict(stop=5, trail=t); go(BD, "BO20+DEEP", p); r = run(BD, **p); print("      score exit minus this:", block_boot(base[1], r[1]), lab.diff(base[0], r[0]))
        for m in (["BO20"], ["DEEP"]): r = run(m, stop=5, trail=0, leave=30); print(f"breakout + pullback minus {m[0]} alone, same stop and score exit:", block_boot(base[1], r[1]), lab.diff(base[0], r[0]))
