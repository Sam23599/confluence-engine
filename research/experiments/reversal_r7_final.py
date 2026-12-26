"""Round 7: final design of the fast-fall buy. Strict daily uptrend (close above EMA 50 and 200, EMA 20 above EMA 50, all from the
last closed day), strength and hold on each chart, entry 1-6 candles late, a target at the mean, the mirrored short, and a slower
version for the 1h chart."""
from reversal_r6_neighbours import *


def _short(sym, variants):
    out = {}
    for tf in sorted({v["tf"] for v in variants}):
        d, b, ok = load(sym, tf); U, c = d["U"].to_numpy(float), b["c"]
        for v in (x for x in variants if x["tf"] == tf):
            _, hrs, k = v["fall"]
            q = lab.shift(d["tr_1d"].to_numpy(float), 1); m = ok & ((q < -.9) if v["trend"] == "all3_down" else True)
            i = np.flatnonzero(m & (fall(d, b, "chg", hrs) <= -k))
            ev = pd.DataFrame(dict(i=i, dir=-1, sl=c[i] + v["stop"] * U[i]))
            for z in CTX: ev[z] = d[z].to_numpy(float)[i]
            out[v["name"]] = slim(lab.one_at_a_time(lab.simulate(b, ev, exits(v), atr_series=U)))
        del d, b; gc.collect()
    return out


def _mean(sym, v):
    d, b, ok = load(sym, v["tf"]); U = d["U"].to_numpy(float); ev = signals(d, b, ok, v); i = ev.i.to_numpy(int)
    ev["tp2R"] = (b_ema(d, v["mean"])[i] - b["c"][i]) / (b["c"][i] - ev.sl); ev = ev[ev.tp2R > .3]
    return {v["name"]: slim(lab.one_at_a_time(lab.simulate(b, ev, exits(v), atr_series=U)))}


def b_ema(d, name): return d[name].to_numpy(float)


def show(tag, V, R):
    for v in V:
        tr = R[v["name"]]; lab.trial("reversal", f"{tag} {v['name']}", tr, {x: y for x, y in v.items() if x != "name"})
        t = tr[tr.filled]; y = pd.to_datetime(t.t, unit="ms").dt.year
        print(" " * 6, split(tr), "|", " ".join(f"{yy}:{t[y == yy].net.mean():+.2f}" for yy in range(2020, 2025)))


if __name__ == "__main__":
    B = dict(tf="5m", fall=("chg", 4, 1.0), stop=1.5, hold=4, trend="all3")
    v = lambda name, **k: dict(B, name=name, **k)
    V = [v("5m all3 k.8 hold4", fall=("chg", 4, .8)), v("5m all3 k1 hold12", hold=12), v("5m all3 k1 hold24", hold=24), v("5m all3 k.8 hold24", fall=("chg", 4, .8), hold=24),
         v("15m all3 k1 hold4", tf="15m"), v("15m all3 k.8 hold4", tf="15m", fall=("chg", 4, .8)), v("15m all3 k1 hold24", tf="15m", hold=24),
         v("1h all3 k1 hold4", tf="1h"), v("1h all3 k.8 hold24", tf="1h", fall=("chg", 4, .8), hold=24),
         v("5m all3 k1 hold4 delay1", delay=1), v("5m all3 k1 hold4 delay3", delay=3), v("5m all3 k1 hold4 delay6", delay=6), v("15m all3 k1 hold4 delay1", tf="15m", delay=1),
         v("1h all3 chg72h 2 hold48", tf="1h", fall=("chg", 72, 2), hold=48, stop=2.5), v("1h all3 dd72h 2.5 hold48", tf="1h", fall=("dd", 72, 2.5), hold=48, stop=2.5)]
    run6("r7", V)
    S = [v("5m SHORT spike k1 down hold1", trend="all3_down", hold=1), v("5m SHORT spike k1 down hold4", trend="all3_down"), v("5m SHORT spike k1.25 any trend hold4", trend="any", fall=("chg", 4, 1.25))]
    show("r7", S, collect(partial(_short, variants=S)))
    M = v("5m all3 k1 target ema200 hold24", mean="ema200", hold=24)
    show("r7", [M], collect(partial(_mean, v=M)))
