"""Every setup v1 finds, with its 18 pointer readings, as one table per chart timeframe.

    python v1_events.py [discovery|open]      writes data/research/cache/v1_<where>_<tf>.parquet
"""
import os, sys
import numpy as np
import pandas as pd
import lab
import engine as E

P = E.Params()


def table(job):
    sym, tf, where = job
    b = lab.bars(sym, tf, where)
    F = E.build_features(lab.frame(b))
    rows = []
    for s in E.detect(F, P, lab.WARMUP[tf]):
        lim, d = s["kind"] == "limit", s["dir"]
        ref = s["px"] if lim else F["c"][s["i"]]
        risk = (ref - s["sl"]) * d
        if risk <= 0:
            continue
        rows.append(dict(sym=sym, tf=tf, i=s["i"], t=int(b["t"][s["i"]]), dir=d, trig=s["trig"], px=s["px"] if lim else np.nan,
                         ref=ref, sl=s["sl"], exp=s["exp"] - s["i"], tp2R=(E.calc_tp2(s["tpv"], d, ref, risk, P) - ref) * d / risk,
                         score=s["score"], vol_ok=s["vol_ok"], gate_ok=s["gate_ok"], atr=s["atr"], riskATR=risk / s["atr"],
                         sweep=s["sw"], **{"c_" + k: v for k, v in s["comp"].items()}))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    where = sys.argv[1] if len(sys.argv) > 1 else "discovery"
    os.makedirs(lab.CACHE, exist_ok=True)
    syms = sorted(f.split("_")[0] for f in os.listdir(os.path.join(lab.ROOT, where)) if f.endswith("_5m.npz"))
    for tf in ("15m", "1h", "5m"):
        d = pd.concat(lab.pmap(table, [(s, tf, where) for s in syms]), ignore_index=True)
        d.to_parquet(os.path.join(lab.CACHE, f"v1_{where}_{tf}.parquet"))
        print(tf, len(syms), "coins", len(d), "setups", flush=True)
