"""Block 6: the neighbourhood of the one resting bid that showed life: 1h ATR at least 2% of price, a bid 1 U below the last hourly
close, alive for that hour, stop 1.5 U, out after 4 hours. One setting is moved at a time. Then the same event bought at market: the
first 5m close at least 1 U below the last hourly close."""
from maker_orders import *

BASE = dict(tf="5m", reg="none", k=1.0, every="hour", stop=1.5, hold=4, lim=.02)
MOVES = [("base", {})] + [(f"lim{x}", dict(lim=x)) for x in (.015, .03)] + [(f"k{x}", dict(k=x)) for x in (.5, 1.5, 2.0, 2.5)] + [(f"stop{x}", dict(stop=x)) for x in (1.0, 3.0)] + \
        [(f"hold{x}", dict(hold=x)) for x in (2, 8)] + [(f"reg {x}", dict(reg=x)) for x in ("day", "h4", "against")] + [("target1R", dict(tp=1.0)), ("each candle", dict(every="candle")), ("15m", dict(tf="15m"))]
V = [dict(BASE, name="hot bid " + n, **{}) | m for n, m in MOVES]


class Hot:
    """1h ATR at least `lim` of price (a class, so that it can be sent to the worker processes)."""
    def __init__(self, lim): self.lim = lim
    def __call__(self, b, d): return b["U"] / b["c"] >= self.lim


def market_event(b, v):
    """First close in the hour at least k U below the last hourly close."""
    c, step = b["c"], b["step"]; last = (b["t"] + step) % H == 0; j = np.maximum.accumulate(np.where(last, np.arange(len(c)), 0))
    j = np.concatenate([[0], j[:-1]])                        # the last hourly close before this candle
    hit = b["ok"] & regime(b, 1, v["reg"]) & (b["U"][j] / c[j] >= v["lim"]) & (c <= c[j] - v["k"] * b["U"][j])
    i = np.flatnonzero(hit); i = i[np.unique(j[i], return_index=True)[1]]
    return pd.DataFrame(dict(i=i, dir=1, sl=c[i] - v["stop"] * b["U"][i]))


def random_hot(b, v, per_day=24, seed=9):
    rng = np.random.default_rng(seed + sum(map(ord, b["sym"]))); c, U = b["c"], b["U"]
    i = np.flatnonzero(b["ok"] & regime(b, 1, v["reg"]) & (U / c >= v["lim"]) & (rng.random(len(c)) < per_day * b["step"] / 86_400_000))
    return pd.DataFrame(dict(i=i, dir=1, px=c[i], sl=c[i] - v["stop"] * U[i], exp=H // b["step"]))


def job(sym):
    out = {}
    for tf in ("5m", "15m"):
        b = coin(sym, tf)
        for v in V:
            if v["tf"] == tf: out[v["name"]] = run_one(b, dict(v, extra=Hot(v["lim"]))); out["random " + v["name"]] = trade(b, random_hot(b, v), tp=v.get("tp", 0), hold=v["hold"])
        if tf == "5m":
            for k in (1.0, 2.0): out[f"hot fall {k}U market"] = trade(b, market_event(b, dict(BASE, k=k)), hold=4)
    return out


if __name__ == "__main__":
    R = collect(job); save("hot", R)
    for v in V: report(v["name"], R[v["name"]], {k: x for k, x in v.items() if k != "name"}, more=v["name"] in ("hot bid base", "hot bid reg day"))
    for k in (1.0, 2.0): report(f"hot fall {k}U market", R[f"hot fall {k}U market"], dict(k=k, lim=.02), more=True)
    for n in ("base", "lim0.03", "stop3.0", "hold8", "reg day", "reg against", "15m"):
        k = "hot bid " + n; report("random " + k, R["random " + k], {}, family="maker-yardstick"); print(" " * 8, "gap", lab.diff(R[k][0], R["random " + k][0]))
