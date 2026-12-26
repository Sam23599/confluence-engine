"""Generic runner used from round 3 on. A variant is a dict:
  name, tf, ev (list of (event, strength)), side, trend ('up1d', 'dn1d', 'with1d', None), stop / ext (in U), hold (hours),
  tp (R, 0 = none), trail (U, 0 = none), trail_from (R), be (R), delay (candles), filt (name of an extra filter), base (True = also run
  random entries under the same trend filter, side and exits, as the yardstick)."""
import hashlib
from functools import partial
from reversal_common import *


def trend_mask(d, side, mode):
    if not mode:
        return np.ones(len(d), bool)
    q = d["tr_1d"].to_numpy(float)
    return {"up1d": q > 0, "dn1d": q < 0, "with1d": q * side > 0}[mode]



def masks(d, b, ok, v):
    L = np.zeros(len(d), bool); S = L.copy()
    for e, k in v["ev"]:
        a, z = sides(d, b, e, k); L |= a; S |= z
    if v.get("filt"):
        fL, fS = FILTERS[v["filt"]](d, b); L &= fL; S &= fS
    side = v.get("side", 0)
    return (L & ok & trend_mask(d, 1, v.get("trend")) if side >= 0 else L & False), (S & ok & trend_mask(d, -1, v.get("trend")) if side <= 0 else S & False)


def quiet(x): return pd.Series(x).fillna(0).to_numpy()


FILTERS = {
    # rejection: closes in the top (buy) / bottom (sell) 40% of its own range
    "close_strong": lambda d, b: ((b["c"] - b["l"]) >= .6 * (b["h"] - b["l"]), (b["h"] - b["c"]) >= .6 * (b["h"] - b["l"])),
    "green": lambda d, b: (b["c"] > b["o"], b["c"] < b["o"]),
    # turn: closes above the previous candle's high (buy) / below its low (sell)
    "turn": lambda d, b: (b["c"] > lab.shift(b["h"], 1), b["c"] < lab.shift(b["l"], 1)),
    "vol3": lambda d, b: (quiet(d["vol_ratio_1d"]) >= 3,) * 2,
    "btc_up": lambda d, b: (d["btc_tr_1d"].to_numpy(float) > 0, d["btc_tr_1d"].to_numpy(float) < 0),
    "btc_dn": lambda d, b: (d["btc_tr_1d"].to_numpy(float) < 0, d["btc_tr_1d"].to_numpy(float) > 0),
}


def table(d, b, L, S, v):
    i = np.flatnonzero(L ^ S); dr = np.where(L[i], 1, -1); U = d["U"].to_numpy(float)[i]; c = b["c"]
    sl = c[i] - dr * v.get("stop", 2.5) * U
    if v.get("ext") is not None:
        x = np.where(dr == 1, b["l"][i] - v["ext"] * U, b["h"][i] + v["ext"] * U)
        sl = np.where(dr == 1, np.minimum(sl, x), np.maximum(sl, x))
    ev = pd.DataFrame(dict(i=i + v.get("delay", 0), dir=dr, sl=sl))
    for q in CTX:
        ev[q] = d[q].to_numpy(float)[i]
    if v.get("mean"):                                # target at an average, read at the signal candle; skipped if closer than minR
        m = d[v["mean"]].to_numpy(float)[i] if v["mean"] in d else v["mean"]
        risk = (c[ev.i] - sl) * dr
        ev["tp2R"] = (m - c[ev.i]) * dr / risk
        ev = ev[ev.tp2R > v.get("minR", .3)]
    return ev


def exits(v):
    return lab.Exits(tp1R=v.get("tp1", 0), f1=v.get("f1", 0), tp2R=v.get("tp", 0), max_bars=hours(v["tf"], v["hold"]) if v.get("hold") else 0,
                     beR=v.get("be", 0), trailR=v.get("trail_from", 0) if v.get("trail") else -1, trail_atr=v.get("trail", 0), cost=v.get("cost", lab.COST))


def _job(sym, variants):
    out = {}
    for tf in sorted({v["tf"] for v in variants}):
        d, b, ok = load(sym, tf); U = d["U"].to_numpy(float)
        for v in (x for x in variants if x["tf"] == tf):
            L, S = masks(d, b, ok, v)
            out[v["name"]] = slim(lab.one_at_a_time(lab.simulate(b, table(d, b, L, S, v), exits(v), atr_series=U)))
            if v.get("base"):
                rng, yr = np.random.default_rng(int(hashlib.md5((sym + v["name"]).encode()).hexdigest()[:8], 16)), len(d) * b["step"] / (365.25 * 86_400_000)
                q = {}
                for s in ((1, -1) if v.get("side", 0) == 0 else (v["side"],)):
                    m = np.flatnonzero(ok & trend_mask(d, s, v.get("trend")))
                    pick = np.zeros(len(d), bool); pick[rng.choice(m, min(len(m), int(400 * yr)), replace=False)] = True
                    q[s] = pick
                z = np.zeros(len(d), bool)
                w = {k: x for k, x in v.items() if k not in ("mean", "ext", "delay")}
                parts = [lab.simulate(b, table(d, b, q[s] if s == 1 else z, q[s] if s == -1 else z, w), exits(v), atr_series=U) for s in q]
                out["yardstick " + v["name"]] = slim(pd.concat(parts, ignore_index=True))
        del d, b; gc.collect()
    return out


def run(tag, variants, show=True, years=False):
    R = collect(partial(_job, variants=variants)); pd.to_pickle(R, f"{OUT}/{tag}.pkl")
    for v in variants:
        k = v["name"]; tr = R[k]
        lab.trial("reversal", f"{tag} {k}", tr, {x: y for x, y in v.items() if x not in ("name", "base")})
        if show:
            print(" " * 6, split(tr))
        if years:
            t = tr[tr.filled]; y = pd.to_datetime(t.t, unit="ms").dt.year
            print(" " * 6, " ".join(f"{yy}:{t[y == yy].net.mean():+.2f}({(y == yy).sum()})" for yy in range(2020, 2025)))
        if v.get("base"):
            z = R["yardstick " + k]; lab.trial("reversal-yardstick", f"{tag} {k}", z, {}, quiet=True)
            zz = z[z.filled]; t = tr[tr.filled]
            if v.get("side", 0) == 0:                # same mix of buys and sells as the variant
                w = {s: (t.dir == s).mean() for s in (1, -1)}; ref = sum(w[s] * zz[zz.dir == s].net.mean() for s in w)
                print(" " * 6, f"random with the same exits {ref:+.3f}  -> better by {t.net.mean() - ref:+.3f}")
            else:
                q = lab.diff(tr, z); print(" " * 6, f"random with the same exits {zz.net.mean():+.3f} gross {zz.gross.mean():+.3f} -> better by {q['diff']:+.3f} [{q['lo']:+.3f},{q['hi']:+.3f}] p={q['p_better']}")
    return R
