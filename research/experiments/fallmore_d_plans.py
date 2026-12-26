"""Part (c), second step: the simpler trend filter (last daily close above its EMA200) with stops and targets together, then two-target
plans for a high hit rate, then a second, independent trade when the fall reaches a deeper level."""
from fallmore_core import *
from fallmore_c_exits import compare

A200, RND = "sig & a200==1 & f4>=1", "rnd & a200==1"

if __name__ == "__main__":
    # the two-target simulator must agree with the bench wherever both can run the same plan
    chk, _ = run("check", [dict(name="bench half at .75R, rest 1.5R", q=A200, tp1=.75, f1=.5, tp=1.5), dict(name="own half at .75R, rest 1.5R", q=A200, R1=.75, f1=.5, R2=1.5)], family="fallmore-yardstick", show=False)
    a, z = chk["bench half at .75R, rest 1.5R"], chk["own half at .75R, rest 1.5R"]
    print("simulator check: trades", len(a), len(z), "largest difference in net R", f"{np.abs(a.net.to_numpy() - z.net.to_numpy()).max():.1e}\n")
    grid = {f"stop {s} target {x if x else 'none'}": dict(stop=s) | (dict(share=x) if x else {}) for s in (1, 1.5, 2) for x in (.25, .38, .5, .75, 0)}
    A, S, _ = compare("a200", grid, q=A200, yard=RND)
    print()
    two = {f"stop {s}, half at .25, rest at {x}{' then entry stop' if be else ''}": dict(stop=s, share1=.25, f1=.5, share=x, be=be) for s, x, be in ((1.5, .5, 0), (1.5, .75, 0), (2, .5, 0), (2, .75, 0), (1.5, .75, 1), (2, .75, 1))}
    compare("a200", two, q=A200, yard="sig & T==9")
    print("\nweekly consistency (Sharpe of weekly R over all coins), deepest fall of the running total and worst week, in R")
    for k, s in S.items(): print(f"   {k:34s} sharpe {s['sharpe']:4.2f}  deepest fall {s['dd']:6.1f}  worst week {s['worst_week']:5.1f}")
