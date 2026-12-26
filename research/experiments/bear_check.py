"""Bear family, step 0: does the bench of this family give the same trades as candidates.fast_fall, and how much time does each daily
regime cover? The spike sold at once in a downtrend is the control for every later short idea."""
from bear_core import *
import candidates as K


def same(sym, tf="15m"):
    x = Ctx(sym, tf); out = []
    for side, d in (("long", 1), ("short", -1)):
        ev, e, a = K.fast_fall(lab.bars(sym, tf), None, side=side)
        ev = ev[(ev.i >= lab.WARMUP[tf]) & (x.t[ev.i] >= lab.START) & (x.t[ev.i] < END)]
        ref = lab.one_at_a_time(lab.simulate(x.b, ev, e, a)); me = trade(x, fall(x, 4, 1.0, "up") if d == 1 else rise(x, 4, 1.0, "down"), d, "X4")
        m = me.merge(ref, on="i", suffixes=("", "_r")); out.append((sym, side, len(me), len(ref), len(m), float((m.net - m.net_r).abs().max())))
    y = pd.to_datetime(x.t[x.ok], unit="ms").year; r = pd.Series(x.T[x.ok]).groupby(np.asarray(y)).value_counts(normalize=True).unstack().rename(columns={-1.0: "down", 0.0: "mixed", 1.0: "up"})
    r["U_pct"] = pd.Series(100 * x.U[x.ok] / x.c[x.ok]).groupby(np.asarray(y)).median(); r["D_in_U"] = pd.Series(x.D[x.ok] / x.U[x.ok]).groupby(np.asarray(y)).median()
    return out, r.assign(sym=sym)


if __name__ == "__main__":
    P = lab.pmap(same, lab.MAJORS, 2)
    for o, _ in P:
        print(*[f"{s} {sd}: mine {a} reference {b} same candle {m} largest difference {z:.1e} |" for s, sd, a, b, m, z in o])
    print(pd.concat([r for _, r in P]).groupby(level=0)[["down", "mixed", "up", "U_pct", "D_in_U"]].mean().round(2).to_string())
    V = [dict(name="CONTROL fast-fall buy in an uptrend", rule="fall", p=dict(look=4, k=1.0, reg="up"), dir=1, ex="X4"),
         dict(name="CONTROL spike sold at once in a downtrend", rule="rise", p=dict(look=4, k=1.0, reg="down"), dir=-1, ex="X4")]
    run("check", "15m", V, family="bear-yardstick")
