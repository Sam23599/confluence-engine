"""Round 1: does fading an extreme beat a random entry in the same direction?
Ten kinds of extreme, three charts, one exit for all (stop 2.5 U, no target, close after 24 hours). Thresholds were set by
frequency (about 40-50 a year per side), not by result."""
from reversal_common import *

MED = {"1h": dict(climax=3, wick=2, stretch=3.5, bb=1.5, rsi=25, mv1=.5, mv4=.8, mv24=1, pd=2, wk=1),
       "15m": dict(climax=5, wick=3, stretch=5, bb=1.75, rsi=20, mv1=.5, mv4=.8, mv24=1, pd=2, wk=1),
       "5m": dict(climax=6, wick=5, stretch=6, bb=1.75, rsi=15, mv1=.5, mv4=.8, mv24=1, pd=2, wk=1)}
STOP, HOLD = 2.5, 24


def ex(tf, h=HOLD, **k): return lab.Exits(tp1R=0, f1=0, tp2R=0, max_bars=hours(tf, h), **k)


def random_side(d, b, ok, side, tf, n_per_year=400, stop=STOP, seed=5):
    """Random candles, one direction, same stop unit: what the market's own drift gives."""
    idx = np.flatnonzero(ok); n = int(n_per_year * len(idx) * b["step"] / (365.25 * 86_400_000))
    i = np.sort(np.random.default_rng(seed + side).choice(idx, n, replace=False))
    return pd.DataFrame(dict(i=i, dir=side, sl=b["c"][i] - side * stop * d["U"].to_numpy(float)[i]))


def job(sym):
    out = {}
    for tf in ("1h", "15m", "5m"):
        d, b, ok = load(sym, tf)
        for s, nm in ((1, "long"), (-1, "short")):
            out[f"{tf} random {nm}"] = slim(lab.simulate(b, random_side(d, b, ok, s, tf), ex(tf)))
        for nm, k in MED[tf].items():
            out[f"{tf} {nm} {k}"] = slim(lab.one_at_a_time(lab.simulate(b, events(d, b, ok, nm, k, STOP), ex(tf))))
        del d, b; gc.collect()
    return out


if __name__ == "__main__":
    R = collect(job); pd.to_pickle(R, f"{OUT}/r1.pkl")
    for k, tr in R.items():
        lab.trial("reversal", f"r1 {k}", tr, dict(stop_U=STOP, hold_h=HOLD, target=None))
        print(" " * 10, split(tr), flush=True)
