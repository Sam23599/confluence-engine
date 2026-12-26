"""Block 5: where fees could decide the sign. (a) The fast-fall buy with smaller falls, at market and with a resting limit at the last
close, (b) targets and holding times for a half-ATR fall, (c) resting fades on both sides when the 1h ATR is at least 2% of price."""
from maker_orders import *
from maker_fastfall import signal, orders


def hot(b, d): return b["U"] / b["c"] >= .02


def rnd(b, day=1, per_day=8, seed=5):
    rng = np.random.default_rng(seed + sum(map(ord, b["sym"])))
    return np.flatnonzero(b["ok"] & (b["day"] == day) & (rng.random(len(b["c"])) < per_day * b["step"] / 86_400_000))


F = [dict(name=f"5m fall {k} {'limit' if off == 0 else 'market'}", k=k, off=off) for k in (.2, .3, .4) for off in (None, 0)]
F += [dict(name=f"5m fall 0.5 market target{tp}R {h}h", k=.5, off=None, tp=tp, hold=h) for tp in (.5, 1.0, 1.5) for h in (2, 8)]
F += [dict(name="5m fall 0.5 limit target1R 4h", k=.5, off=0, tp=1.0)] + [dict(name=f"5m fall 0.5 market stop{s}", k=.5, off=None, stop=s) for s in (1.0, 3.0)]
HOT = [dict(name=f"5m hot {'bid' if s == 1 else 'offer'} {n}", tf="5m", side=s, reg="none", extra=hot, **q) for s in (1, -1) for n, q in
       (("bb3 4h", dict(ref="bb", k=3)), ("bb3 to mid", dict(ref="bb", k=3, line=True)), ("day extreme 4h", dict(ref="low1d", k=0)), ("1U/hour 4h", dict(ref="close", k=1.0, every="hour")))]
Y = [dict(name="random fall-type market 4h", off=None), dict(name="random fall-type target1R 4h", off=None, tp=1.0), dict(name="random fall-type target1R 8h", off=None, tp=1.0, hold=8)]


def job(sym):
    b, out = coin(sym, "5m"), {}
    for v in F: out[v["name"]] = trade(b, orders(b, np.flatnonzero(signal(b, v["k"])), v["off"], stop=v.get("stop", 1.5)), tp=v.get("tp", 0), hold=v.get("hold", 4))
    for v in HOT: out[v["name"]] = run_one(b, v)
    for v in Y: out[v["name"]] = trade(b, orders(b, rnd(b), v["off"]), tp=v.get("tp", 0), hold=v.get("hold", 4))
    for s in (1, -1):                                        # the same hot regime at random times, limit at the last close
        rng = np.random.default_rng(9 + sum(map(ord, sym))); c, U = b["c"], b["U"]; i = np.flatnonzero(b["ok"] & hot(b, s) & (rng.random(len(c)) < 24 * b["step"] / 86_400_000))
        out[f"random hot side{s}"] = trade(b, pd.DataFrame(dict(i=i, dir=s, px=c[i], sl=c[i] - s * 1.5 * U[i], exp=12)), hold=4)
    return out


if __name__ == "__main__":
    R = collect(job); save("scalps", R)
    for v in F + HOT: report(v["name"], R[v["name"]], {k: x for k, x in v.items() if k != "name" and not callable(x)})
    for k in [y["name"] for y in Y] + ["random hot side1", "random hot side-1"]: report(k, R[k], {}, family="maker-yardstick")
