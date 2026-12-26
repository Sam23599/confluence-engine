"""Session breakouts on gold, silver and oil, step 6: how much of the break after a quiet day can be luck?

Several hundred variants were looked at before the rule of step 5 was written down, so its t-value alone proves little. Two yardsticks:
1. The same moments with a random direction (metals_lab.coin_flip).
2. The whole map of step 4 (6 lengths of the range x 5 levels of quiet = 30 rules) on invented prices, 200 times. The invented prices have the real
   volatility of every candle, day and market, only the direction is drawn by lot, the same for all four markets, so that they still move together.
       per candle    no direction at all is left: what the best of 30 rules shows by luck
       per day       whole days are turned over: moves within a day go on as in reality, but the days no longer know of each other
   Counted: how often the best t-value and the average of the whole map are as good as the real ones.

   The same later for the final version on gold and silver alone, and for the Asian range of step 9.

Came out for the finalist on gold and silver: the real prices give +0.161 R, t 3.6, which is also the best of the 30 rules, and +0.120 R on average over all 30.
Direction by lot per candle: -0.059 R, best t of the 30 below 1.6 in 95% of the 200 cases, highest 2.5. Per day: +0.007 R (+0.067 before costs, from moves that go on within the
day), best t below 3.1 in 95%, as good as the real one in 1%. None of the 400 cases was as good as the real prices for the rule itself or for the average of the 30.
The rule of step 5 on four markets and the Asian range of step 9 also beat all their cases, so the missed marks of the latter are a matter of size and costs, not of luck.

    python -m experiments.metals_sessions_luck [flip] [invented | four | metals | Asia] [real: only the maps on real prices]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M
from experiments.metals_sessions import TAG, lab, orders
from experiments.metals_sessions_detail import RULE
from experiments.metals_sessions_robust import SIMPLE

ASIA = dict(a=60, z=600, last=840, out=1200, side="with", trend="120h", quiet=(1, .8), stop=("atr", .3))                      # the rule of step 9
MAP = [(n, q) for n in (1, 2, 3, 5, 10, 20) for q in (.5, .6, .7, .8, .9)]
METALS = ["XAUUSD", "XAGUSD"]


def invented(b, seed, per):
    """The candles of b with a direction drawn by lot for every candle or every day. The draw depends on the time only, so all markets get the same."""
    p = np.append(b["o"][0], b["c"][:-1]); r = {k: np.log(b[k] / p) for k in "ohlc"}; k = b["t"] // (300_000 if per == "candle" else M.DAY); lo = int(pd.Timestamp("2009-01-01").timestamp() * 1000) // (300_000 if per == "candle" else M.DAY)
    s = np.random.default_rng(seed).choice([1., -1.], 1_100_000 if per == "candle" else 4_000)[k - lo]; c = np.cumsum(s * r["c"]); q = np.append(0, c[:-1]); x = lambda v: b["o"][0] * np.exp(q + v)
    return {**b, "o": x(s * r["o"]), "h": x(np.where(s > 0, r["h"], -r["l"])), "l": x(np.where(s > 0, r["l"], -r["h"])), "c": x(s * r["c"])}


def draw(job):
    """Averages, t-values and results before costs of the 30 rules on one set of prices. Seed -1: the real ones, logged; invented ones are a yardstick and are not."""
    seed, per, what = job; B = [M.load(s) if seed < 0 else invented(M.load(s), seed, per) for s in (M.MARKETS if what == "four" else METALS)]; out = []
    for n, q in MAP:
        k = {**ASIA, "trend": f"{ {1: 48, 2: 72, 3: 96, 5: 120, 10: 240, 20: 480}[n]}h", "quiet": (1, q)} if what == "Asia" else {**(RULE if what == "four" else {**SIMPLE, "buf": -.05}), "prev": n, "quiet": (1, q)}
        t = pd.concat([M.simulate(b, orders(b, **k)) for b in B], ignore_index=True); s = M.summary(f"{TAG}map {what}, {n} x {q}", t, show=False, log=seed < 0); out.append((s["avg"], s["t"], s["gross"], s["n"]) if s else (0, 0, 0, 0))
    return np.array(out)


if __name__ == "__main__":
    ask = sys.argv[1:] or ["flip", "invented"]
    if "flip" in ask:
        for n in (5, 10, 20): M.run(orders, name=f"{TAG}{n} days rule, next to random direction", **{**RULE, "prev": n}); M.coin_flip(orders, **{**RULE, "prev": n})
    for what, title, mid in (("four", "rule of step 5, four markets", (10, .8)), ("metals", "the finalist, gold and silver", (10, .8)), ("Asia", "rule of step 9, gold and silver (lengths of the trend instead of the range)", (5, .8))):
        if not {"invented", "real", what} & set(ask): continue
        real = draw((-1, "", what)); k = MAP.index(mid); print(f"\n{title}\nreal prices: rule {real[k, 0]:+.3f} R, t {real[k, 1]:.1f} | best t of the map {real[:, 1].max():.1f} | average of the map {real[:, 0].mean():+.3f} R, before costs {real[:, 2].mean():+.3f} | trades {real[:, 3].mean():.0f}")
        for per in () if "real" in ask else ("candle", "day"):
            a = np.array(lab.pmap(draw, [(s, per, what) for s in range(200)], 5)); best, mean = a[:, :, 1].max(1), a[:, :, 0].mean(1)
            print(f"direction by lot per {per:6s}: rule {a[:, k, 0].mean():+.3f} R (95% below {np.quantile(a[:, k, 0], .95):+.3f}), before costs {a[:, k, 2].mean():+.3f}, trades {a[:, k, 3].mean():.0f} | best t of the map: middle {np.median(best):.1f}, 95% below {np.quantile(best, .95):.1f}, highest {best.max():.1f}"
                  f" | as good as real: rule {(a[:, k, 1] >= real[k, 1]).mean():.3f}, best t {(best >= real[:, 1].max()).mean():.3f}, average of the map {(mean >= real[:, 0].mean()).mean():.3f}", flush=True)
