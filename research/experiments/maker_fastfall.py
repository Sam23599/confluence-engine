"""Block 1: the fast-fall buy with a resting limit entry instead of a market order.

Signal: daily uptrend and close <= close 4 hours ago - k daily ATRs. The order rests at close - off x U (U = 1h ATR) for `life`
minutes; stop 1.5 U below the order price, out 4 hours after the fill. While the signal stays true an unfilled order is replaced by
a new one. "else market" buys at market when the order was not filled in time. The question is not only the result per filled
trade but the result per year, because the orders that never fill are the ones that bounced at once."""
from maker_sim import *

V = [dict(name="market entry", off=None)]
V += [dict(name=f"limit -{off}U {life}m", off=off, life=life) for off, life in ((0, 5), (0, 15), (.1, 5), (.1, 15), (.1, 60), (.25, 15), (.25, 60), (.5, 60))]
V += [dict(name=f"limit -{off}U {life}m else market", off=off, life=life, fallback=True) for off, life in ((0, 5), (0, 15), (.1, 15))]
V += [dict(name=f"market entry, limit target {tp}R", off=None, tp=tp) for tp in (1.0, 2.0)]
V += [dict(name="limit -0U 5m, time exit rests 15m", off=0, life=5, wait=.25)]
V += [dict(name=f"fall {k} {'market' if off is None else 'limit -0U 5m'}", off=off, life=5, k=k) for k in (.5, .7) for off in (None, 0)]
V15 = [dict(name="market entry", off=None)] + [dict(name=f"limit -{off}U {life}m", off=off, life=life) for off, life in ((0, 15), (.1, 15), (.25, 60))]


def signal(b, k=1.0, look_h=4):
    n = int(look_h * H / b["step"]); return b["ok"] & (b["day"] == 1) & (b["c"] - lab.shift(b["c"], n) <= -k * b["D"])


def orders(b, i, off, life=5, stop=1.5, **_):
    c, U = b["c"][i], b["U"][i]; px = c - (off or 0) * U
    ev = pd.DataFrame(dict(i=i, dir=1, sl=px - stop * U, exp=max(int(round(life * 60_000 / b["step"])), 1)))
    if off is not None: ev["px"] = px
    return ev


def job(sym):
    out = {}
    for tf, vs in (("5m", V), ("15m", V15)):
        b = coin(sym, tf)
        for v in vs:
            i = np.flatnonzero(signal(b, v.get("k", 1.0)))
            out[f"{tf} ff {v['name']}"] = trade(b, orders(b, i, **v), tp=v.get("tp", 0), fallback=v.get("fallback", False), wait=v.get("wait", 0))
        if tf == "5m":                                       # what the signals whose order never filled would have made at market
            i = np.flatnonzero(signal(b)); m, _ = trade(b, orders(b, i, None))
            for off, life in ((0, 5), (.1, 15), (.25, 15)):
                l, _ = trade(b, orders(b, m.i.to_numpy(), off, life)); got = m.i.isin(l.i)
                out[f"missed -{off}U {life}m"] = (m.assign(got=got), len(m))
    return out


if __name__ == "__main__":
    R = collect(job); save("fastfall", R)
    for tf, vs in (("5m", V), ("15m", V15)):
        for v in vs:
            nm = f"{tf} ff {v['name']}"; report(nm, R[nm], {k: x for k, x in v.items() if k != "name"}, more=v["name"] in ("market entry", "limit -0U 5m", "limit -0.1U 15m"))
    print("\nEach market-entry trade, split by whether a single limit order at the signal would have filled (market fees, net R)")
    for k in R:
        if k.startswith("missed"):
            t = R[k][0]; g = t.groupby("got").net.agg(["mean", "size"]); print(f"{k:20s} filled {g['mean'].get(True, np.nan):+.3f} ({g['size'].get(True, 0)})   never filled {g['mean'].get(False, np.nan):+.3f} ({g['size'].get(False, 0)})")
