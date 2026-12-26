"""Where the risk table in the README comes from.      python risk_simulation.py      (about two minutes, needs get_history.py and get_commodities.py)

Draws one and three years of trading from the real weeks 2020 to 2025: blocks of 4 weeks in random order, all coins kept together, quiet weeks
included, open trades valued at every 5-minute close. The backtest's profit is not believed: winning trades are made smaller until the average is
the careful estimate from VERSIONS.md (itself drawn anew for each run from a wide range). Losing trades stay as they were.
"2.4" are the sets with gold, or gold and silver, at 0.06% costs instead of 0.14%; their profit is believed even less (+0.12 R), because funding is not in the prices.
Scalp stops are filled `slip` of the way from the stop price down to the candle's low.
"""
import os
import numpy as np, pandas as pd, numba as nb
import lab, engine_v2 as V
from evaluate import MS

ST, WEEK = 300_000, lab.WEEK; K = WEEK // ST; W0 = MS("2020-01-06"); NW = int((MS("2025-12-29") - W0) // WEEK); N = NW * K
COINS = {1: ["BTCUSDT"], 3: lab.MAJORS[:3], 5: lab.MAJORS[:5], 8: [c + "USDT" for c in "BTC ETH SOL XRP BNB DOGE ADA LINK".split()], 10: lab.MAJORS}
METALS, WHERE = ("XAUUSD", "XAGUSD"), os.path.join(os.environ.get("METALS_OUT", ""), "commodities")
MIXED = {3: ["SOLUSDT", "BNBUSDT", "XAUUSD"], 5: ["BTCUSDT", "ETHUSDT", "SOLUSDT", *METALS], 8: [c + "USDT" for c in "BTC ETH SOL XRP BNB DOGE".split()] + [*METALS]}
CAREFUL = {"v2.3": (.13, .09), "s1.5": (.10, .07), "2.4": (.12, .08)}      # average per unit of risk, and how unsure that is. Main: +0.15 before the locked box, +0.07 in 2026, weighed together
                                                        # by their uncertainty. Scalp: as planned before it failed the locked box; it is not traded with money any more
README = {"v2.3": {1: .5, 3: .3, 5: .2, 8: .1, 10: .1}, "s1.5": {1: 1., 3: .6, 5: .4, 8: .2, 10: .2}}     # % of the account per trade
LEVELS = np.r_[np.arange(.02, .5, .02), np.arange(.5, 1.5, .05), np.arange(1.5, 4.01, .1)]


def trades(j):
    name, sym = j; v = V.VERSIONS[name]; b = lab.bars(sym, v.chart, WHERE if sym in METALS else "open"); T, C, L = b["t"], b["c"], b["l"]
    t = V.backtest(v, {k: b[k] for k in "tohlc"} | dict(step=b["step"]), first=lab.WARMUP[v.chart]); t["net"] = t.gross - .0006 * t.entry / (t.ref - t.stop).abs() if sym in METALS else t.net; t = t[(t.t_in >= W0) & (t.t_in < W0 + NW * WEEK)]; out = []
    for q in t.itertuples():                                                              # change of value at each close while the trade is open
        a, z = np.searchsorted(T, q.t_in), np.searchsorted(T, q.t_out); rk = abs(q.ref - q.stop)
        inc = np.diff(np.r_[0.0, (C[a:z] - q.entry) * q.dir / rk, q.gross]); inc[0] -= q.gross - q.net
        h = ((np.r_[T[a:z], q.t_out] - W0) // ST).astype(int); ok = h < N
        out.append((q.t_in, q.t_out, q.net, q.size, max((q.exit - L[z]) / rk, 0) if q.why == "SL" and name[0] == "s" else 0.0, h[ok], q.size * inc[ok]))
    return out


@nb.njit(cache=True)
def play(W, L, k, f, weeks, reps, seed):
    """Total in R and the deepest fall of the account at each risk level f (share of the account)."""
    np.random.seed(seed); n, m, F = len(W), W.shape[1], len(f); tot, worst = np.zeros(reps), np.zeros((reps, F))
    for r in range(reps):
        eq, top = np.ones(F), np.ones(F); w = 0
        while w < weeks:
            s = np.random.randint(n)
            for b in range(4):
                if w >= weeks: break
                i = (s + b) % n; w += 1
                for j in range(m):
                    x = k[r] * W[i, j] + L[i, j]
                    if x != 0:
                        tot[r] += x
                        for q in range(F):
                            eq[q] = max(eq[q] * (1 + f[q] * x), 1e-9); top[q] = max(top[q], eq[q]); worst[r, q] = max(worst[r, q], 1 - eq[q] / top[q])
    return tot, worst


def account(name, coins, all_, slip=0.0, most=999):
    """Winning and losing 5-minute steps of the account. most: trades open at once, first come first served."""
    t = sorted((x for c in coins for x in all_[name, c]), key=lambda x: x[0]); W, L, open_, used = np.zeros(N), np.zeros(N), [], []
    for q in t:
        open_ = [e for e in open_ if e > q[0]]
        if len(open_) >= most: continue
        open_.append(q[1]); used.append(q); np.add.at(W if q[2] > 0 else L, q[5], q[6])
        if len(q[5]) and q[4]: L[q[5][-1]] -= slip * q[4] * q[3]
    u = sum(q[3] for q in used); return W.reshape(NW, K), L.reshape(NW, K), sum(q[2] * q[3] for q in used if q[2] > 0) / u, sum(q[2] * q[3] for q in used if q[2] <= 0) / u, len(used) / (NW / 52.18)


if __name__ == "__main__":
    jobs = [(n, c) for n in ("v2.3", "s1.5") for c in lab.MAJORS] + [("v2.3", c) for c in METALS]; all_ = dict(zip(jobs, lab.pmap(trades, jobs, 5))); P = np.percentile; reps = 2000
    print("limit = risk per trade at which the deepest fall in three years stays under 20% of the account in 19 of 20 runs\n")
    for name, slip, most, sets in (("2.4", 0, 999, (3, 5, 8)), ("v2.3", 0, 999, (1, 3, 5, 8, 10)), ("v2.3", 0, 3, (8, 10)), ("s1.5", .25, 999, (1, 3, 5, 8, 10)), ("s1.5", 0, 999, (1, 3, 5, 8, 10))):
        for n in sets:
            rules, coins = ("v2.3", MIXED[n]) if name == "2.4" else (name, COINS[n]); W, L, win, loss, per_year = account(rules, coins, all_, slip, most); mu, sd = CAREFUL[name]; k = np.maximum((np.random.default_rng(3).normal(mu, sd, reps) - loss) / win, 0)
            use = README[rules][n] * (2 if most == 3 else 1); tot3, w3 = play(W, L, k, LEVELS / 100, 156, reps, 7); tot1, w1 = play(W, L, k, np.array([use / 100]), 52, reps, 7); _, wu = play(W, L, k, np.array([use / 100]), 156, reps, 7)
            print(f"{name}{', at most 3 open' if most == 3 else ''}{f', stops slip {slip:.0%}' if name[0] == 's' else ''}: {n:2d} {'markets' if name == '2.4' else 'coins'}, {per_year:3.0f} trades a year | limit {np.interp(.2, P(w3, 95, axis=0), LEVELS):.2f}% | at {use}%: "
                  f"{P(tot1, 50) * use:+.1f}% a year, {100 * (tot1 < 0).mean():.0f}% of years lose, deepest fall in 3 years {100 * P(wu, 50):.0f}% (1 in 20: {100 * P(wu, 95):.0f}%)", flush=True)
    print("\nhow long until a loss is unlikely? share of runs in the red, and the typical result")
    for n in (8, 3):
        W, L, win, loss, _ = account("v2.3", MIXED[n], all_); mu, sd = CAREFUL["2.4"]; k = np.maximum((np.random.default_rng(3).normal(mu, sd, reps) - loss) / win, 0); use = README["v2.3"][n]
        print(f"2.4, {n} markets at {use}%: " + ", ".join(f"{t} {100 * (x < 0).mean():.0f}% ({P(x, 50) * use:+.1f}%)" for t, w in (("1 month", 4), ("3 months", 13), ("6 months", 26), ("1 year", 52), ("2 years", 104)) for x in [play(W, L, k, np.array([use / 100]), w, reps, 7)[0]]))
    print("\nthe same after funding and with four looks a day, about 0.05 R less per trade (experiments/what_is_left.py)")
    for label, coins, use in (("eight markets", MIXED[8], .1), ("the six coins alone", MIXED[8][:6], .1), ("BTC, ETH, SOL", COINS[3], .3), ("SOL, BNB, XRP", ["SOLUSDT", "BNBUSDT", "XRPUSDT"], .3), ("SOL, BNB, XRP", ["SOLUSDT", "BNBUSDT", "XRPUSDT"], .5)):
        W, L, win, loss, per_year = account("v2.3", coins, all_); mu, sd = CAREFUL["2.4"]; k = np.maximum((np.random.default_rng(3).normal(mu - .05, sd, reps) - loss) / win, 0)
        one, _ = play(W, L, k, np.array([use / 100]), 52, reps, 7); _, deep = play(W, L, k, np.array([use / 100]), 156, reps, 7)
        print(f"{label} at {use}%: {per_year:.0f} trades a year, {P(one, 50) * use:+.1f}% a year, {100 * (one < 0).mean():.0f}% of years lose, deepest fall in 3 years {100 * P(deep, 50):.0f}% (1 in 20: {100 * P(deep, 95):.0f}%)")
    W, L, win, loss, _ = account("v2.3", COINS[10], all_); mu, sd = CAREFUL["v2.3"]; k = np.maximum((np.random.default_rng(3).normal(mu, sd, reps) - loss) / win, 0)
    print("main, ten coins, 2% per trade: typical deepest fall within one year", f"{100 * P(play(W, L, k, np.array([.02]), 52, reps, 7)[1], 50):.0f}%")
