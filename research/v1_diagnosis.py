"""Where does v1 lose? Discovery data only.   python v1_diagnosis.py"""
import os
import numpy as np
import pandas as pd
import lab

V1 = lab.Exits()                                            # v1's exits: half at 2R, rest at the liquidity target, 96 candles
P = dict(minR=0.4, maxR=3.0, maxcost=0.35)


def sim(job):
    sym, tf, x, where = job
    ev = pd.read_parquet(os.path.join(lab.CACHE, f"v1_{where}_{tf}.parquet"), filters=[("sym", "==", sym)])
    ev = ev[(ev.riskATR >= P["minR"]) & (ev.riskATR <= P["maxR"])]
    b = lab.bars(sym, tf, where)
    ev = ev[ev["t"] >= lab.START]
    tr = lab.simulate(b, ev, x)
    n = 3000
    r = lab.random_signals(b, n, max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START))), seed=abs(hash(sym)) % 1000)
    return tr, lab.simulate(b, r, x)


if __name__ == "__main__":
    for tf in ("5m", "15m", "1h"):
        syms = sorted(pd.read_parquet(os.path.join(lab.CACHE, f"v1_discovery_{tf}.parquet"), columns=["sym"]).sym.unique())
        out = lab.pmap(sim, [(s, tf, V1, "discovery") for s in syms])
        tr, rnd = pd.concat([a for a, _ in out]), pd.concat([a for _, a in out])
        ok = tr[tr.ref.notna() & (lab.COST / tr.riskpct <= P["maxcost"])]
        rnd_ok = rnd[lab.COST / rnd.riskpct <= P["maxcost"]]
        print(f"\n===== {tf}   coins {len(syms)}   skipped for cost: {100 * (1 - len(ok) / len(tr)):.0f}%")
        lab.trial("v1", f"{tf} random entries", rnd_ok)
        lab.trial("v1", f"{tf} every setup", ok)
        for k in "ABCD":
            lab.trial("v1", f"{tf} setup {k}", ok[ok.trig == k])
        for thr in (35, 55):
            lab.trial("v1", f"{tf} score>={thr} one at a time", lab.one_at_a_time(ok[(ok.score >= thr) & ok.vol_ok]))
        f = ok[ok.filled]
        q = pd.cut(f.score, [-100, 0, 10, 20, 30, 40, 50, 100])
        g = f.groupby(q, observed=True).agg(n=("net", "size"), gross=("gross", "mean"), net=("net", "mean"), win=("net", lambda x: 100 * (x > 0).mean()))
        print(g.round(3).to_string())
        print("cost per trade in R: mean %.3f  median %.3f | stop distance: median %.2f%% of price" % ((f.gross - f.net).mean(), (f.gross - f.net).median(), 100 * f.riskpct.median()))
        print("best move in favour before exit (R): share reaching 1R %.0f%%  2R %.0f%%  3R %.0f%%" % tuple(100 * (f.mfe >= z).mean() for z in (1, 2, 3)))
