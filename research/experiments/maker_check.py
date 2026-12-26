"""Is the order simulator right? With the fills and the cost of lab.simulate it must give the same trades, row for row, and it must
reproduce the fast-fall buy of the registry (5m, 1,239 trades, +0.3126 R). Then the careful fills are tested on hand-made candles."""
from maker_sim import *


def same(b, ev, x, tp, hold, a=None):
    """Largest difference between the two simulators, after one order at a time."""
    p = lab.one_at_a_time(lab.simulate(b, ev, x, a)); p = p[p.filled].reset_index(drop=True)
    q, _ = trade(b, ev, tp=tp, hold=hold, compat=True)
    assert len(p) == len(q), (len(p), len(q))
    d = [np.abs(p[k].to_numpy(float) - v.to_numpy(float)).max() for k, v in (("i", q.i), ("fill_i", q.fill_i), ("exit_i", q.exit_i), ("entry", q.entry), ("gross", q.gross), ("net", flat(q)))]
    return len(p), max(d), (p.why.to_numpy() == q.why.to_numpy()).all()


def hand():
    """Five-candle stories: (candles as o h l c), order, expected fill price, exit price and reason."""
    f = lambda rows: dict({k: np.array([r[j] for r in rows], float) for j, k in enumerate("ohlc")}, t=np.arange(len(rows)) * 300_000, step=300_000, sym="X", tf="5m")
    flat5 = [(100, 100.1, 99.9, 100)] * 5; go = lambda rows, px=99.0, sl=98.0, tp=1.0, **k: trade(f(rows), pd.DataFrame(dict(i=[0], dir=[1], px=[px], sl=[sl], exp=[2])), tp=tp, hold=3 / 12, **k)
    c0 = (100, 100, 100, 100)
    t, n = go([c0, (100, 100, 99.0, 99.5)] + flat5); assert len(t) == 0 and n == 1                            # touched, not through: no fill
    t, n = go([c0, (100, 100.5, 98.9, 99.5), (99.5, 100.01, 99.4, 100)] + flat5); assert t.entry[0] == 99.0   # target 100 touched only: runs on
    assert t.why[0] == "TP2" and t.exit_i[0] == 3 and t.xp[0] == 100.0 and t.lim_in[0] and t.lim_out[0]       # next candle trades through it
    t, n = go([c0, (100, 101, 97.9, 100.5)] + flat5); assert t.why[0] == "SL" and t.xp[0] == 98.0             # stop beats target in the fill candle
    t, n = go([c0, (98.5, 99.2, 98.4, 99)] + flat5); assert t.entry[0] == 99.0 and not t.lim_in[0]            # open already through: market fee, no better price
    t, n = go([c0, c0, c0, (100, 100, 98.5, 99)] + flat5); assert len(t) == 0                                 # order had expired
    t, n = go([c0, c0, c0, (100.2, 100.3, 100, 100)] + flat5, fallback=True); assert t.entry[0] == 100.2 and t.fill_i[0] == 3   # then bought at market
    t, n = go([c0, (100, 100, 98.9, 99.2), (99.2, 99.3, 99.1, 99.2), (99.2, 99.3, 99, 99.1), (99.1, 99.2, 99, 99.15), (99.1, 99.3, 99, 99.2)] + flat5, tp=0, wait=1 / 12)
    assert t.xp[0] == 99.15 and t.lim_out[0] and t.exit_i[0] == 5, t                                          # time exit by a resting limit
    print("hand-made candles: ok")


def job(sym):
    out = {}
    for tf in ("5m", "15m"):
        b = coin(sym, tf); rng = np.random.default_rng(3); i = np.sort(rng.integers(lab.WARMUP[tf], len(b["c"]) - 400, 20000)); d = rng.choice([1, -1], len(i))
        c, U, bars = b["c"], b["U"], int(4 * H / b["step"]); U = np.where(np.isfinite(U), U, .01 * c); ev = pd.DataFrame(dict(i=i, dir=d, sl=c[i] - d * 1.5 * U[i])); lim = c[i] - d * .4 * U[i]
        el = pd.DataFrame(dict(i=i, dir=d, px=lim, sl=lim - d * U[i], exp=6))
        for nm, e, tp in (("market, time exit", ev, 0.0), ("market, target 1R", ev, 1.0), ("limit, target 1R", el, 1.0), ("limit, time exit", el, 0.0)):
            out[f"{tf} {nm}"] = same(b, e, lab.Exits(0, 0, tp, bars), tp, 4)
    b = lab.bars(sym, "5m"); ev, x, a = C.fast_fall(b, None); ev = ev[(ev.i >= lab.WARMUP["5m"]) & (b["t"][ev.i] >= lab.START)]
    t, n = trade(b, ev, hold=4, compat=True); t["net"] = flat(t)
    return sym, out, t


if __name__ == "__main__":
    hand()
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as ex: R = list(ex.map(job, lab.MAJORS))
    for k in R[0][1]:
        print(f"{k:26s} trades {sum(r[1][k][0] for r in R):7d}  largest difference {max(r[1][k][1] for r in R):.2e}  same exit reason: {all(r[1][k][2] for r in R)}")
    print("fast fall 5m:", lab.line(lab.summary(pd.concat([r[2] for r in R]))))
