"""Session breakouts on gold, silver and oil, step 10: do the oil results come from the changes of the contract month?

The two oils change to the next contract without adjustment: US oil with the first candle of a day around the 19th to 22nd, Brent between minutes 1290 and 1305 around the
9th to 15th or the 26th to 30th. Nobody could earn these jumps, but they move levels, ranges and "normal days". Gold and silver have none, so they are judged first.
A jump is found by comparing the two oils: the price of one against the other moves by more than 0.3% and stays there, at that time of the day and month.

Came out: 66 changes of US oil and 84 of Brent, half of them larger than 0.7 to 0.8%. The rule of step 7 makes +0.064 R on oil as it is, +0.088 R without the trades near a change and
+0.077 R with the jumps removed, t 1.1 to 1.7. The jumps are not the reason for the result, but oil alone proves nothing.

    raw         the candles as they are
    without     no trade if one of the two oils changed its contract on that day or on one of the days that make the levels
    adjusted    all older prices shifted by the size of the jump, as if it had never happened

    python -m experiments.metals_sessions_oil [find] [rule]"""
import functools, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M
from experiments.metals_sessions import TAG, orders
from experiments.metals_sessions_filters import part
from experiments.metals_sessions_robust import SIMPLE

OILS = ["WTIUSD", "BCOUSD"]


@functools.lru_cache(None)
def jumps(limit=.3):
    """For each oil a table of its contract changes (at most one a month): day, first candle at the new price, size in log; and the change of the spread at that hour on all days."""
    w, b = (pd.DataFrame(dict(c=np.log(x["c"]), live=x["h"] > x["l"], t=x["t"])).set_index("t") for x in map(M.load, OILS)); k = w.index.intersection(b.index); k = k[w.live[k].to_numpy() & b.live[k].to_numpy()]
    s = w.c[k] - b.c[k]; day, mi = s.index // M.DAY, (s.index % M.DAY) // 60_000; days = np.unique(M.load(OILS[0])["day"])
    med = lambda a, z: s[(mi >= a) & (mi < z)].groupby(day[(mi >= a) & (mi < z)]).median().reindex(days); date = pd.to_datetime(days * M.DAY, unit="ms"); dom = date.day; out = {}
    over, eve = med(180, 240) - med(1310, 1440).shift(1), -(med(1310, 1340) - med(1260, 1290))
    for o, x, ok in ((OILS[0], over, (dom >= 18) & (dom <= 23)), (OILS[1], eve, ((dom >= 9) & (dom <= 16)) | (dom >= 25))):
        c = M.load(o); at = []; y = x[(x.abs() > limit / 100).to_numpy() & ok]
        for d in y.abs().groupby(pd.to_datetime(y.index * M.DAY, unit="ms").to_period("M")).idxmax():
            if o == OILS[0]: i = np.searchsorted(c["t"], d * M.DAY + 60 * 60_000)                                                                    # US oil: the first candle after the closed hour
            else: q = s.diff()[(day == d) & (mi >= 1290) & (mi <= 1310)] * -np.sign(x[d]); i = np.searchsorted(c["t"], q.idxmax()) if len(q) else -1   # Brent: the candle in which the spread moves most
            if i > 0: at.append((int(d), int(i), float(x[d])))
        out[o] = (pd.DataFrame(at, columns=["day", "i", "size"]), x)
    return out


def adjusted(o, limit=.3):
    """The candles of one oil without its jumps. The candle that carries a jump keeps its close and starts at the close before it."""
    b = M.load(o); j = jumps(limit)[o][0]; f = np.zeros(len(b["c"])); [np.add.at(f, slice(0, int(r.i)), r["size"]) for _, r in j.iterrows()]; a = {k: b[k] * np.exp(f) for k in "ohlc"}
    i = j.i.to_numpy(int); a["o"][i] = a["c"][i - 1]; a["h"][i], a["l"][i] = np.maximum(a["o"][i], a["c"][i]), np.minimum(a["o"][i], a["c"][i]); return {**b, **a}


def clean(t, back, limit=.3):
    """True for trades with no contract change of either oil on their day or the `back` days before."""
    d = np.unique(M.load(OILS[0])["day"]); bad = np.unique(np.concatenate([jumps(limit)[o][0].day for o in OILS])); n = pd.Series(np.isin(d, bad).astype(int), d).rolling(back + 1, min_periods=1).sum(); return (n.reindex(t.t // M.DAY).fillna(9) == 0).to_numpy()


if __name__ == "__main__":
    ask = sys.argv[1:] or ["find", "rule"]
    if "find" in ask:
        for o in OILS:
            j, x = jumps()[o]; dom = pd.to_datetime(x.index * M.DAY, unit="ms").day; big = x.abs() > .003
            print(f"\n{o}: change against the other oil at that hour, usual size {100 * x.abs().median():.2f}%; above 0.3% on {int(big.sum())} days, by day of the month {pd.Series(dom[big]).value_counts().sort_index().to_dict()}"); print(f"   taken as contract changes: {len(j)}, median size {100 * j['size'].abs().median():.2f}%, largest {100 * j['size'].abs().max():.1f}%, up {int((j['size'] > 0).sum())}; minutes {pd.Series(M.load(o)['minute'][j.i]).value_counts().head(4).to_dict()}")
            a, b = adjusted(o), M.load(o); g = lambda q: np.abs(np.log(q["c"][j.i] / q["c"][j.i - 1])).mean() * 100; print(f"   mean move of the candle with the jump: raw {g(b):.2f}%, adjusted {g(a):.2f}%")
    if "rule" in ask:
        for n, k in {"10 days, quiet .8": SIMPLE, "5 days, quiet .8": {**SIMPLE, "prev": 5}, "20 days, quiet .8": {**SIMPLE, "prev": 20}, "10 days, quiet .9": {**SIMPLE, "quiet": (1, .9)}, "10 days, quiet .7": {**SIMPLE, "quiet": (1, .7)}, "10 days, any day": {**SIMPLE, "quiet": None}}.items():
            raw = pd.concat([M.simulate(M.load(o), orders(M.load(o), **k)) for o in OILS], ignore_index=True); adj = pd.concat([M.simulate(adjusted(o), orders(adjusted(o), **k)) for o in OILS], ignore_index=True); c = clean(raw, k["prev"]); print()
            part(f"oil, {n}, raw", raw, slice(None)); part(f"oil, {n}, without", raw, c); part(f"oil, {n}, with a change near", raw, ~c); part(f"oil, {n}, adjusted", adj, slice(None))
