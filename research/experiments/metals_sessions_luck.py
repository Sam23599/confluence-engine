"""Session breakouts on gold, silver and oil, step 6: how much of the break after a quiet day can be luck?

Several hundred variants were looked at before the rule of step 5 was written down, so its t-value alone proves little. Two yardsticks:
1. The same moments with a random direction (metals_lab.coin_flip).
2. The whole map of step 4 (6 lengths of the range x 5 levels of quiet = 30 rules) on invented prices, 200 times. The invented prices have the real
   volatility of every candle, day and market, only the direction is drawn by lot, the same for all four markets, so that they still move together.
       per candle    no direction at all is left: what the best of 30 rules shows by luck
       per day       whole days are turned over: moves within a day go on as in reality, but the days no longer know of each other
   Counted: how often the best t-value and the average of the whole map are as good as the real ones.

    python -m experiments.metals_sessions_luck [flip] [invented]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import metals_lab as M
from experiments.metals_sessions import TAG, lab, orders
from experiments.metals_sessions_detail import RULE

MAP = [(n, q) for n in (1, 2, 3, 5, 10, 20) for q in (.5, .6, .7, .8, .9)]


def invented(b, seed, per):
    """The candles of b with a direction drawn by lot for every candle or every day. The draw depends on the time only, so all markets get the same."""
    p = np.append(b["o"][0], b["c"][:-1]); r = {k: np.log(b[k] / p) for k in "ohlc"}; k = b["t"] // (300_000 if per == "candle" else M.DAY); lo = int(pd.Timestamp("2009-01-01").timestamp() * 1000) // (300_000 if per == "candle" else M.DAY)
    s = np.random.default_rng(seed).choice([1., -1.], 1_100_000 if per == "candle" else 4_000)[k - lo]; c = np.cumsum(s * r["c"]); q = np.append(0, c[:-1]); x = lambda v: b["o"][0] * np.exp(q + v)
    return {**b, "o": x(s * r["o"]), "h": x(np.where(s > 0, r["h"], -r["l"])), "l": x(np.where(s > 0, r["l"], -r["h"])), "c": x(s * r["c"])}


def draw(job):
    """Averages, t-values and results before costs of the 30 rules on one set of prices (seed -1: the real ones). Yardstick, not logged."""
    seed, per = job; B = [M.load(s) if seed < 0 else invented(M.load(s), seed, per) for s in M.MARKETS]; out = []
    for n, q in MAP:
        t = pd.concat([M.simulate(b, orders(b, **{**RULE, "prev": n, "quiet": (1, q)})) for b in B], ignore_index=True); s = M.summary("", t, show=False, log=False); out.append((s["avg"], s["t"], s["gross"], s["n"]))
    return np.array(out)


if __name__ == "__main__":
    ask = sys.argv[1:] or ["flip", "invented"]
    if "flip" in ask:
        for n in (5, 10, 20): M.run(orders, name=f"{TAG}{n} days rule, next to random direction", **{**RULE, "prev": n}); M.coin_flip(orders, **{**RULE, "prev": n})
    if "invented" in ask:
        real = draw((-1, "")); k = MAP.index((10, .8)); print(f"real prices: rule {real[k, 0]:+.3f} R, t {real[k, 1]:.1f} | best t of the map {real[:, 1].max():.1f} | average of the map {real[:, 0].mean():+.3f} R, before costs {real[:, 2].mean():+.3f} | trades {real[:, 3].mean():.0f}")
        for per in ("candle", "day"):
            a = np.array(lab.pmap(draw, [(s, per) for s in range(200)], 5)); best, mean = a[:, :, 1].max(1), a[:, :, 0].mean(1)
            print(f"direction by lot per {per:6s}: rule {a[:, k, 0].mean():+.3f} R (95% below {np.quantile(a[:, k, 0], .95):+.3f}), before costs {a[:, k, 2].mean():+.3f}, trades {a[:, k, 3].mean():.0f} | best t of the map: middle {np.median(best):.1f}, 95% below {np.quantile(best, .95):.1f}, highest {best.max():.1f}"
                  f" | as good as real: rule {(a[:, k, 1] >= real[k, 1]).mean():.3f}, best t {(best >= real[:, 1].max()).mean():.3f}, average of the map {(mean >= real[:, 0].mean()).mean():.3f}", flush=True)
