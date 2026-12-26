"""Round 2: falls and spikes measured in daily ATRs, with and against the daily trend (tr_1d above / below zero).
Same exit as round 1 (stop 2.5 U, no target, 24 hours)."""
from reversal_common import *
from reversal_r1_screen import ex, STOP

EV = dict(mv1=.5, mv4=.8, mv24=1)


def trend1d(sign):
    def f(d, b):
        q = d["tr_1d"].to_numpy(float) * sign
        return q > 0, q < 0
    return f


def job(sym):
    out = {}
    for tf in ("1h", "15m", "5m"):
        d, b, ok = load(sym, tf)
        for nm, k in EV.items():
            for s, w in ((1, "with"), (-1, "against")):
                out[f"{tf} {nm} {k} {w} 1d trend"] = slim(lab.one_at_a_time(lab.simulate(b, events(d, b, ok, nm, k, STOP, extra=trend1d(s)), ex(tf))))
        del d, b; gc.collect()
    return out


if __name__ == "__main__":
    R = collect(job); pd.to_pickle(R, f"{OUT}/r2.pkl")
    for k, tr in R.items():
        lab.trial("reversal", f"r2 {k}", tr, dict(stop_U=STOP, hold_h=24))
        print(" " * 10, split(tr))
        t = tr[tr.filled]; y = pd.to_datetime(t.t, unit="ms").dt.year
        for dr, nm in ((1, "long"), (-1, "short")):
            print(" " * 14, nm, " ".join(f"{yy}:{t[(y == yy) & (t.dir == dr)].net.mean():+.2f}({((y == yy) & (t.dir == dr)).sum()})" for yy in range(2020, 2025)))
