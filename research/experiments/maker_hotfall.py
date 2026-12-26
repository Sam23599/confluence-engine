"""Block 7: the hot-market fall bought at market, since the resting order was not what made it work.
Centre: 1h ATR at least 3% of price, first chart close in the clock hour at least 1 U below the last hourly close, buy at the next open,
stop 1.5 U, out after 4 hours, any daily trend. One setting is moved at a time.
Yardsticks: the same signals slid 1 to 5 days in time (still hot, same weeks more or less), and random hot candles; same exits, market fees."""
from maker_orders import *

BASE = dict(tf="5m", k=1.0, lim=.03, stop=1.5, hold=4, side=1)
MOVES = [("centre", {})] + [(f"k{x}", dict(k=x)) for x in (1.5, 2.0)] + [(f"ATR{100 * x:.1f}%", dict(lim=x)) for x in (.025, .04)] + [(f"hold{x}", dict(hold=x)) for x in (2, 8)] + \
        [("stop3", dict(stop=3.0)), ("rolling hour", dict(roll=True)), ("target2R", dict(tp=2.0)), ("ATR 1.5x its 30-day mean", dict(rel=1.5)), ("short mirror", dict(side=-1)), ("15m centre", dict(tf="15m"))]
V = [dict(BASE, name="hot fall " + n) | m for n, m in MOVES]


def hot_mask(b, v):
    x = b["U"] / b["c"]
    if v.get("rel"):                                         # against its own average of the last 30 days instead of a fixed level
        return x >= v["rel"] * pd.Series(x).rolling(30 * 86_400_000 // b["step"], min_periods=1000).mean().to_numpy()
    return x >= v["lim"]


def fall(b, v):
    c, U, d, step = b["c"], b["U"], v["side"], b["step"]
    if v.get("roll"):
        ref, first = lab.shift(c, H // step), None
    else:
        j = np.maximum.accumulate(np.where((b["t"] + step) % H == 0, np.arange(len(c)), 0)); j = np.concatenate([[0], j[:-1]]); ref, first = c[j], j
    i = np.flatnonzero(b["ok"] & hot_mask(b, v) & ((ref - c) * d >= v["k"] * U))
    return i if first is None else i[np.unique(first[i], return_index=True)[1]]


def go(b, i, v):
    c, d = b["c"], v["side"]
    return trade(b, pd.DataFrame(dict(i=i, dir=d, sl=c[i] - d * v["stop"] * b["U"][i])), tp=v.get("tp", 0), hold=v["hold"])


def job(sym):
    out = {}
    for tf in ("5m", "15m"):
        b = coin(sym, tf)
        for v in (x for x in V if x["tf"] == tf):
            i = fall(b, v); out[v["name"]] = go(b, i, v)
            if v["name"].split("fall ")[1] in ("centre", "15m centre", "k1.5", "ATR4.0%"):
                rng = np.random.default_rng(4 + sum(map(ord, sym))); good = b["ok"] & hot_mask(b, v); day = 86_400_000 // b["step"]; z = []
                for r in range(5):
                    s = i + rng.choice([-1, 1], len(i)) * rng.integers(day, 5 * day, len(i)); s = np.sort(s[(s > 0) & (s < len(good))]); z.append(go(b, s[good[s]], v))
                out["slid " + v["name"]] = (pd.concat([a for a, _ in z], ignore_index=True), sum(n for _, n in z))
                r = np.flatnonzero(good & (rng.random(len(good)) < 24 * b["step"] / 86_400_000)); out["random " + v["name"]] = go(b, r, v)
    return out


if __name__ == "__main__":
    R = collect(job); save("hotfall", R)
    for v in V: report(v["name"], R[v["name"]], {k: x for k, x in v.items() if k != "name"}, more=v["name"].endswith("centre"))
    for k in R:
        if k.startswith(("slid", "random")):
            report(k, R[k], {}, family="maker-yardstick"); print(" " * 8, "gap", lab.diff(R[k.split(" ", 1)[1]][0], R[k][0]))
