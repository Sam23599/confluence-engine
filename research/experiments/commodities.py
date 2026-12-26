"""Do the two editions work on gold, silver and oil?

Written on 26 December 2026 before any of these candles were read. Why: all coins move together, so eight coins are hardly more than one or two
separate bets, and what a trend follower needs most is markets that move on their own. CoinDCX lists futures on gold (XAU), silver (XAG), US oil
(CL) and Brent (BZ) next to the coins, and takes 0.0118% per order for them instead of 0.059%.

Data:   5-minute candles from 2009 (oil from 2010) to 2025, closed hours left out, as on a TradingView chart of OANDA:XAUUSD (get_commodities.py).
Rules:  main 2.3 and scalp 1.5 exactly as they are for coins.
Costs:  0.06% for buying and selling together. Measured on CoinDCX for 500 USDT, fees and spread together: gold 0.02%, oil 0.04%, silver 0.05%.
Marks:  pass = average of +0.10 R or more and the whole 90% range above zero; fail = average below zero and a range that does not reach +0.10 R;
        anything else = not proven. Random entries with the trend and the same exits stand next to it.
Then:   if main passes, does it help next to the coins? Correlation of the months, and yearly result and deepest fall of both together.
What may follow: more markets on the watchlist. The rules stay as they are.
Added after the first run and before 2026 was read, for comparison with the coins only: the year 2026, same marks (`... commodities 2026`).
Repaired after both runs: the source's clock follows summer time, so the first candles were an hour late from March to November and Friday's last
hour was missing. First results, on the wrong clock: main +0.124 R [+0.029, +0.223], 2026 +0.83 R. The numbers in VERSIONS.md are the repaired ones.
Also found afterwards: the oil candles jump when the source changes to the next contract month. `... commodities clean` takes those jumps out first.

    python get_commodities.py
    python -m experiments.commodities [2026] [clean]
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import candidates as C, lab, scoreboard as S
from evaluate import MS

WHERE, MARKETS, LO, HI, COST = os.path.join(os.environ.get("METALS_OUT", ""), "commodities"), ["XAUUSD", "XAGUSD", "WTIUSD", "BCOUSD"], MS("2009-01-01"), MS("2026-01-01"), .06
if "2026" in sys.argv: WHERE, MARKETS, LO, HI = WHERE + "-2026", ["XAUUSD", "XAGUSD", "BCOUSD"], MS("2026-01-01"), MS("2027-01-01")         # the source has no US oil after 2023


def without_switches(where):
    """Copies of the candles with the jumps between contract months taken out of the two oils; returns the folder."""
    from experiments.metals_momentum import without_rolls
    out = where + "-clean"; os.makedirs(os.path.join(lab.ROOT, out), exist_ok=True); b = {s: lab.bars(s, "5m", where) for s in ("XAUUSD", "XAGUSD", "WTIUSD", "BCOUSD")}; b["WTIUSD"], b["BCOUSD"], table = without_rolls(b["WTIUSD"], b["BCOUSD"])
    for s, x in b.items(): np.savez_compressed(os.path.join(lab.ROOT, out, s + "_5m.npz"), **{k: x[k] for k in ("t", "o", "h", "l", "c", "v", "qv", "n", "tb")})
    d = pd.DataFrame(table); print(len(d), "contract switches taken out:", d.iloc[:, 0].value_counts().to_dict()); return out


def after_costs(t, cost=COST): return t.gross - cost / (100 * (t.ref - t.stop).abs() / t.ref)


def stats(t, net):
    w = t["size"].to_numpy(); k = np.unique(t.t.to_numpy() // lab.WEEK, return_inverse=True)[1]; a, b = np.bincount(k, w * net), np.bincount(k, w)
    m = np.random.default_rng(1).multinomial(len(a), np.full(len(a), 1 / len(a)), 4000); r = (m @ a) / np.maximum(m @ b, 1e-9)
    return a.sum() / b.sum(), *np.percentile(r, [5, 95]), len(a)


def verdict(avg, lo, hi, weeks):
    if weeks < 15: return "NOT PROVEN (too few weeks)"
    return "PASS" if avg >= .10 and lo > 0 else "FAIL" if avg < 0 and hi < .10 else "not proven"


def chance(j):
    kind, s, seed, where = j; tf = "1h" if kind == "main" else "5m"; b = lab.bars(s, tf, where); f = C.random_trend if kind == "main" else C.random_fall
    ev, x, a = f(b, None, per_day=.25, seed=seed); ev = ev[ev.i >= lab.WARMUP[tf]]
    t = lab.one_at_a_time(lab.simulate(b, ev, x, a)); t = t[t.filled]; w = np.where(t.dir == 1, 1, .5) if kind == "main" else np.ones(len(t))
    return seed, float((w * (t.net + (lab.COST - COST / 100) / t.riskpct)).sum()), float(w.sum())


if __name__ == "__main__":
    if "clean" in sys.argv: WHERE = without_switches(WHERE)
    for name in ("v2.3", "v2.3 steady", "s1.5", "s1.5 marks"):
        t = pd.concat([x for x in lab.pmap(S.v2_trades, [(name, c, WHERE, LO, HI) for c in MARKETS], 4) if len(x)], ignore_index=True); net = after_costs(t); r = stats(t, net); w = t["size"]
        lab.trial("commodities", f"{name} {os.path.basename(WHERE)}", t.assign(net=net), where=os.path.basename(WHERE), quiet=True)
        print(f"\n{name}: {len(t)} trades, {r[3]} weeks, won {100 * (net > 0).mean():.0f}%, per unit of risk {r[0]:+.3f} [{r[1]:+.3f}, {r[2]:+.3f}]  ->  {verdict(*r)}")
        print(f"   before costs {(w * t.gross).sum() / w.sum():+.3f}   at 0.10% {(w * after_costs(t, .10)).sum() / w.sum():+.3f}   at 0.14% {(w * after_costs(t, .14)).sum() / w.sum():+.3f}   median stop {100 * ((t.ref - t.stop).abs() / t.ref).median():.2f}% away")
        d = pd.DataFrame(dict(y=pd.to_datetime(t.t, unit="ms").dt.year, s=t.sym, side=np.where(t.dir == 1, "long", "short"), setup=t.setup, w=w, r=w * net)); line = lambda k: "  ".join(f"{a}: {x.r.sum() / x.w.sum():+.2f} ({len(x)})" for a, x in d.groupby(k))
        for k in ("s", "side", "setup", "y"): print("  ", line(k))
    for kind in ("main", "scalp"):
        r = pd.DataFrame(lab.pmap(chance, [(kind, s, 100 + k, WHERE) for s in MARKETS for k in range(20)], 6), columns=["seed", "sum", "w"]).groupby("seed").sum(); m = r["sum"] / r.w
        print(f"\nrandom entries, {kind}: {m.mean():+.3f} ({m.min():+.2f} to {m.max():+.2f})")
