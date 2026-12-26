"""Stage 1: do v1's entries work with wider stops and slower exits? Every setup under each rule of smartmoney_table.EXITS,
next to random entries with the same stop and exit (random direction, and direction of the 4h trend).

    python smartmoney_exits.py [1h 15m 5m]
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab, feats, EXITS, FEATS, KEEP, load, view, run

FAM = "smartmoney"


def random_table(job):
    """Random candles, random direction. Column al = +1 with the 4h trend, -1 against it, 0 when the trend is mixed."""
    sym, tf = job
    b, f = lab.bars(sym, tf), feats.load(sym, tf, columns=FEATS)
    lo = max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START)))
    rng = np.random.default_rng(17 + lab.MAJORS.index(sym))
    i = np.sort(rng.integers(lo, len(b["c"]) - 200, 6000))
    d = rng.choice([1, -1], len(i))
    a = f["atr"].to_numpy(float)[i]
    ev = pd.DataFrame(dict(i=i, t=b["t"][i], dir=d, ref=b["c"][i], atr=a, atr_1h=f["atr_1h"].to_numpy(float)[i],
                           atr_4h=f["atr_4h"].to_numpy(float)[i], tr_4h=f["tr_4h"].to_numpy(float)[i], sym=sym, tf=tf,
                           rs=rng.uniform(1, 3, len(i))))
    for k in KEEP:
        ev[k] = f[k].to_numpy(float)[i]
    ev["sl"] = ev.ref - d * ev.rs * a                                  # stands in for v1's stop (median about 2 ATRs)
    for name in EXITS:
        r = run(b, f, ev, name)
        for k in ("fill_i", "exit_i", "gross", "net", "why", "hold_h", "riskpct"):
            ev[f"{name}.{k}"] = r[k].to_numpy()
    return ev


if __name__ == "__main__":
    for tf in sys.argv[1:] or ["1h", "15m", "5m"]:
        ev = load(tf)
        ev = ev[(ev.riskATR >= 0.4) & (ev.riskATR <= 3.0)]             # v1's own limits on the stop
        rnd = pd.concat(lab.pmap(random_table, [(s, tf) for s in lab.MAJORS], 2), ignore_index=True)
        for name in EXITS:
            if tf == "1h" and name == "h3_t5h":
                continue                                              # the same as c3_t5c on this chart
            print(f"--- {tf}  {name}")
            p = dict(tf=tf, exit=name)
            r = view(rnd, name)
            lab.trial(FAM, f"{tf} {name} random", lab.one_at_a_time(r), p)
            lab.trial(FAM, f"{tf} {name} random with 4h trend", lab.one_at_a_time(r[r.dir * r.tr_4h > .9]), p)
            for k in "ABCD":
                e = ev[(ev.trig == k) & (ev.entry_as == "v1")]
                if len(e):
                    lab.trial(FAM, f"{tf} {name} setup {k}", lab.one_at_a_time(view(e, name)), p)
            if name in ("c3_t5c", "h3_t5h"):
                e = ev[ev.entry_as == "market"]
                lab.trial(FAM, f"{tf} {name} setup A at market", lab.one_at_a_time(view(e, name)), p)
