"""Does main 2.3 do better when it buys the strongest coins and sells the weakest? Coins are ranked against the other majors at the signal.
Decided before the first run (26 December 2026, 07:30): horizons 7, 30 and 90 days; "with the rank" = longs in the upper half, shorts in the lower
half of the coins that trade at that hour. Nothing changes in 2.3 today; a good result is a note for later.
    python -m experiments.rank_main"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V

DAYS = (7, 30, 90)


def job(sym):
    b = lab.bars(sym, "1h"); ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"])
    t = V.backtest(V.VERSIONS["v2.3"], ch, first=lab.WARMUP["1h"]); t = t[t.t >= lab.START].assign(sym=sym, tf="1h", filled=True, mfe=np.nan)
    return t, pd.DataFrame({d: b["c"] / lab.shift(b["c"], 24 * d) - 1 for d in DAYS}, index=b["t"])


if __name__ == "__main__":
    r = dict(zip(lab.MAJORS, lab.pmap(job, lab.MAJORS, 5))); d = pd.concat([x[0] for x in r.values()], ignore_index=True)
    for n in DAYS:
        M = pd.DataFrame({s: x[1][n] for s, x in r.items()}).rank(axis=1, pct=True)          # 1 = strongest of the coins trading then
        d[f"r{n}"] = [M.at[t, s] for t, s in zip(d.t, d.sym)]
    print("all trades"); lab.trial("rank main", "v2.3 all", d)
    for n in DAYS:
        x = np.where(d.dir == 1, d[f"r{n}"] > .5, d[f"r{n}"] <= .5)
        for nm, m in (("with the rank", x), ("against it", ~x)):
            lab.trial("rank main", f"{n:2d} days, {nm}", d[m]); 
            for side, sn in ((1, "longs"), (-1, "shorts")): lab.trial("rank main", f"{n:2d} days, {nm}, {sn}", d[m & (d.dir == side)])
        q = lab.diff(d[x], d[~x]); print(f"   difference {q['diff']:+.3f} [{q['lo']:+.3f}, {q['hi']:+.3f}] better in {100 * q['p_better']:.0f}% of resamples")
