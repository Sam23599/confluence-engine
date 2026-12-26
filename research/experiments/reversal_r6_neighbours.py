"""Round 6: is 'fell one daily ATR within 4 hours, daily trend up' a lucky cell or a region? Other windows and ways to measure the
fall (matched by frequency), other trend filters, extra filters, and a resting limit order at the level instead of a market
order after the close. All: buy, stop 1.5 U, close after 4 hours."""
from reversal_run import *
from reversal_freq2 import fall


def daily(d, b):
    x = lab.htf(b, "1d"); m, c = x["map"], x["c"]
    e20, e50, e200 = lab.ema(c, 20), lab.ema(c, 50), lab.ema(c, 200)
    return {k: lab.up(q, m) for k, q in dict(above50=c > e50, above200=c > e200, cross=e20 > e50).items()}


def trend_ok(d, b, mode):
    if mode in ("above50", "above200", "cross"): return daily(d, b)[mode] > .5
    if mode == "all3": return d["tr_1d"].to_numpy(float) > .9
    if mode == "4h_before": return lab.shift(d["tr_4h"].to_numpy(float), hours(b["tf"], 4)) > 0
    if mode == "none": return np.ones(len(d), bool)
    return trend_mask(d, 1, mode)


EXTRA = dict(FILTERS, btc_fell=lambda d, b: (d["btc_mom_4h"].to_numpy(float) < -1.5,) * 2, btc_calm=lambda d, b: (d["btc_mom_4h"].to_numpy(float) >= -1.5,) * 2)


def signals(d, b, ok, v):
    """Row per signal: market entry after the close, or (limit) an order resting at the level during the next candle only."""
    kind, hrs, k = v["fall"]; U, c, tf = d["U"].to_numpy(float), b["c"], b["tf"]
    m = ok & trend_ok(d, b, v.get("trend", "up1d")); s = v.get("stop", 1.5)
    if v.get("filt"): m = m & EXTRA[v["filt"]](d, b)[0]
    if not v.get("limit"):
        i = np.flatnonzero(m & (fall(d, b, kind, hrs) >= k))
        ev = pd.DataFrame(dict(i=i + v.get("delay", 0), dir=1, sl=c[i] - s * U[i]))
    else:                                          # level for candle i+1, known at the close of candle i
        n = hours(tf, hrs); D1 = d["atr_1d"].to_numpy(float); U = d["atr_1h"].to_numpy(float)
        refp = lab.shift(c, n - 1) if kind == "chg" else lab.highest(b["h"], n)
        L = refp - k * D1; lo = np.append(b["l"][1:], np.nan)
        i = np.flatnonzero(m & (lo <= L))          # orders that would not fill never block anything, so they are left out
        ev = pd.DataFrame(dict(i=i, dir=1, px=np.minimum(L[i], c[i]), sl=np.minimum(L[i], c[i]) - s * U[i], exp=1))
    for q in CTX: ev[q] = d[q].to_numpy(float)[np.minimum(ev.i, len(d) - 1)]
    return ev


def _job6(sym, variants):
    out = {}
    for tf in sorted({v["tf"] for v in variants}):
        d, b, ok = load(sym, tf); U = d["U"].to_numpy(float)
        for v in (x for x in variants if x["tf"] == tf):
            ev = signals(d, b, ok, v)
            out[v["name"]] = slim(lab.one_at_a_time(lab.simulate(b, ev, exits(v), atr_series=U)))
        del d, b; gc.collect()
    return out


def run6(tag, variants, years=True):
    R = collect(partial(_job6, variants=variants)); pd.to_pickle(R, f"{OUT}/{tag}.pkl")
    for v in variants:
        tr = R[v["name"]]; lab.trial("reversal", f"{tag} {v['name']}", tr, {x: y for x, y in v.items() if x != "name"})
        t = tr[tr.filled]; y = pd.to_datetime(t.t, unit="ms").dt.year
        print(" " * 6, split(tr), "|", " ".join(f"{yy}:{t[y == yy].net.mean():+.2f}" for yy in range(2020, 2025)) if years else "")
    return R


if __name__ == "__main__":
    B = dict(tf="5m", fall=("chg", 4, 1.0), stop=1.5, hold=4)
    v = lambda name, **k: dict(B, name=name, **k)
    V = [v("5m chg1h .75", fall=("chg", 1, .75)), v("5m chg2h .85", fall=("chg", 2, .85)), v("5m chg8h 1.1", fall=("chg", 8, 1.1)),
         v("5m chg24h 1.4", fall=("chg", 24, 1.4)), v("5m dd4h 1.15", fall=("dd", 4, 1.15)), v("5m dd8h 1.35", fall=("dd", 8, 1.35)), v("5m dd24h 1.75", fall=("dd", 24, 1.75)),
         v("5m trend above50", trend="above50"), v("5m trend above200", trend="above200"), v("5m trend all3", trend="all3"), v("5m trend 4h_before", trend="4h_before"), v("5m trend none", trend="none"),
         v("5m filt close_strong", filt="close_strong"), v("5m filt vol3", filt="vol3"), v("5m filt btc_fell", filt="btc_fell"), v("5m filt btc_calm", filt="btc_calm"), v("5m filt btc_up", filt="btc_up"),
         v("5m limit", limit=True), v("15m limit", tf="15m", limit=True), v("1h limit", tf="1h", limit=True)]
    run6("r6", V)
