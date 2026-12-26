"""How much do the results depend on the fill rule? Eight limit-order rules, filled at touch (what most backtests assume), at 0.02%
trade-through (the standard here, taken from the earlier blocks) and at 0.05%. The target, where there is one, uses the same rule.
Also the yardstick of the fast-fall limit: the same order at random candles of a daily uptrend."""
from maker_orders import *
from maker_fastfall import signal, orders
from maker_scalps import rnd
from maker_hot import Hot

RULES = {
    "ff limit -0U 5m": dict(ff=1.0, off=0, life=5), "ff limit -0.1U 15m": dict(ff=1.0, off=.1, life=15), "fall 0.5 limit target1R": dict(ff=.5, off=0, life=5, tp=1.0),
    "bid -1U/hour": dict(k=1.0, every="hour"), "bid at 4h fall 1.0D": dict(ref="fall", k=1.0), "bb3 to mid": dict(ref="bb", k=3, line=True),
    "hot2% bid -1U/hour": dict(k=1.0, every="hour", reg="none", extra=Hot(.02)), "hot3% bid -1U/hour": dict(k=1.0, every="hour", reg="none", extra=Hot(.03)),
}


def go(b, v, thr):
    if "ff" in v: return trade(b, orders(b, np.flatnonzero(signal(b, v["ff"])), v["off"], v["life"]), tp=v.get("tp", 0), thr=thr)
    return run_one(b, v, thr=thr)


def job(sym):
    b = coin(sym, "5m"); out = {f"{n} | through {100 * h:.2f}%": go(b, v, h) for n, v in RULES.items() for h in (0, .0002, .0005)}
    for n in ("ff limit -0U 5m", "ff limit -0.1U 15m"): out["random " + n] = trade(b, orders(b, rnd(b), RULES[n]["off"], RULES[n]["life"]))
    return out


if __name__ == "__main__":
    R = collect(job); save("through", R)
    for n, v in RULES.items():
        for h in (0, .0002, .0005):
            k = f"{n} | through {100 * h:.2f}%"
            if h == .0002:
                t, p = R[k]; t = t[t.why != "END"]; print(f"{k:44s} n={len(t):6d}  fill={100 * len(t) / p:5.1f}%  net={t.net.mean():+.3f}   (logged before)")
            else: report(k, R[k], dict({a: x for a, x in v.items() if not callable(x)}, thr=h))
    for n in ("ff limit -0U 5m", "ff limit -0.1U 15m"):
        report("random " + n, R["random " + n], {}, family="maker-yardstick"); print(" " * 8, "gap", lab.diff(R[n + " | through 0.02%"][0], R["random " + n][0]))
