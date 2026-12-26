"""Could the model rescue the v1 setups?   python experiments/ceiling_v1filter.py

Every v1 setup keeps its own entry, stop and exits (half at 2R, rest at its target, 96 candles). Setups are sorted by how
strongly the walk-forward prediction made on the signal candle agrees with the setup's direction.
"""
from ceiling_trades import *

if __name__ == "__main__":
    for tf in ("1h", "15m"):
        Z = load(tf); ev0 = pd.read_parquet(f"{lab.CACHE}/v1_discovery_{tf}.parquet", columns=["sym", "i", "t", "dir", "px", "ref", "sl", "exp", "tp2R", "riskATR"]); out = []
        for s in lab.MAJORS:
            e = ev0[(ev0.sym == s) & (ev0.t >= lab.START) & ev0.riskATR.between(.4, 3) & (lab.COST * ev0.ref / (ev0.ref - ev0.sl).abs() <= .35)].drop(columns=["sym", "t"])
            for c in ("trees_4h", "trees_1d"):
                e["agree_" + c] = Z[s][c][e.i.to_numpy()] * e.dir.to_numpy()
            out.append(lab.simulate(lab.bars(s, tf), e))
        T = pd.concat(out)
        for c in ("trees_4h", "trees_1d"):
            q = T["agree_" + c].rank(pct=True); f = T[T.filled]
            print(tf, c, "gross R by fifth, disagree -> agree:", " ".join(f"{v:+.3f}" for v in f.groupby(pd.cut(q[T.filled], 5)).gross.mean()))
            tr = lab.one_at_a_time(T[q > .9]); r = lab.trial("ceiling", f"{tf} v1 setups, best 10% by {c}", tr, dict(tf=tf, filter=c, keep=.1)); print("      ", sides(tr), r["by_year"], flush=True)
