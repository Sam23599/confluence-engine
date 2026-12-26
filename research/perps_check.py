"""Do the versions hold on perpetual-futures prices, with real funding included? Same dates and coins on both markets, 2020 to 2025.
python perps_check.py      (needs get_futures.py and "funding.py get")"""
import os
import numpy as np, pandas as pd
import lab, funding
import engine_v2 as V

LO, HI = lab.START, int(pd.Timestamp("2026-01-01", tz="UTC").timestamp() * 1000)


def job(j):
    nm, s = j; v = V.VERSIONS[nm]; out = []
    f = lab.bars(s, v.chart, "futures"); first_t = f["t"][lab.WARMUP[v.chart]] + 200 * lab.STEP["1d"]        # daily EMA200 needs its history on both
    for where in ("open", "futures"):
        b = f if where == "futures" else lab.bars(s, v.chart, "open")
        t = V.backtest(v, {k: b[k] for k in "tohlc"} | dict(step=b["step"]), first=int(np.searchsorted(b["t"], max(LO, first_t))))
        t = t[t.t < HI].assign(sym=s, tf=v.chart, filled=True, mfe=np.nan, market=where); t["fund"] = funding.paid(s, t); out.append(t)
    return pd.concat(out)


if __name__ == "__main__":
    coins = [s for s in lab.MAJORS if os.path.exists(os.path.join(lab.ROOT, "futures", f"{s}_5m.npz"))]
    print(len(coins), "coins:", ", ".join(coins))
    for nm in ("v2.3", "v2.3 steady", "s1.5", "s1.5 marks"):
        d = pd.concat(lab.pmap(job, [(nm, s) for s in coins], 4))
        a, b = d[d.market == "open"], d[d.market == "futures"]; r, q = lab.summary(a), lab.summary(b)
        both = a.merge(b, on=["sym", "t", "dir"])
        print(f"{nm:12s} spot {r['n']:5d} trades {r['net']:+.3f} R win {r['win']:.0f}% PF {r['pf']:.2f} | futures {q['n']:5d} trades {q['net']:+.3f} R win {q['win']:.0f}% PF {q['pf']:.2f}"
              f" | funding {b.fund.mean():+.3f} R -> {(b.net + b.fund).mean():+.3f} R | same signal candle on both: {len(both)}")
