"""The two exit plans kept by this family, on every chart and entry set, with the checks that decide how far to trust them.

    python exits_final.py

Plans already counted by exits_round1.py or exits_round2.py are not registered twice; any other plan shown here is.
Stop, trail and marks use the 14-candle ATR of the last closed 1-hour candle on every chart.
Checks: t-values from resampling weeks and from 8-week blocks (trades last days, so neighbouring weeks overlap), paired
differences against faster exits and against random entries, long and short, holding the coins instead, and funding.
"""
import json
from dataclasses import asdict
import numpy as np
import pandas as pd
import exits_bench as X, lab
from exits_bench import Plan

H, T = dict(unit="1h"), 1 / 3
PLANS = {
    "MAX  stop 4, trail 10": Plan(stop=4, trail=10, **H),
    "MARKS stop 6, 1/3 at 1R, 1/3 at 3R, rest trail 10": Plan(stop=6, trail=10, tp1=1, f1=T, tp2=3, f2=T, **H),
    "stop 6, trail 10": Plan(stop=6, trail=10, **H),
    "stop 3, trail 10": Plan(stop=3, trail=10, **H),
    "fast: stop 3, trail 5 (chart ATR)": Plan(stop=3, trail=5),
    "fast: stop 3, target 2R (chart ATR)": Plan(stop=3, tp1=2, f1=1),
}
MARKS, MAX = list(PLANS)[1], list(PLANS)[0]
BLOCK = 8 * lab.WEEK


def key(d):
    """Identity of a variant; on the 1h chart the chart's own ATR and the 1-hour ATR are the same thing."""
    d = {**asdict(Plan()), **{k: v for k, v in d.items() if k in asdict(Plan())}, "tf": d["tf"], "entry": d["entry"]}
    if d["tf"] == "1h" and d["unit"] == "1h":
        d["unit"] = "chart"
    return tuple(sorted((k, round(v, 6) if isinstance(v, float) else v) for k, v in d.items()))


def register_missing(tf, kind, res):
    rows = [json.loads(x) for x in open(lab.REGISTRY)]
    seen = {key(r["params"]) for r in rows if r["family"] == X.FAMILY and "tf" in r["params"]}
    for n, p in PLANS.items():
        d = dict(tf=tf, entry=kind, **asdict(p))
        if key(d) not in seen:
            lab.trial(X.FAMILY, f"{tf} {kind} | {n}", res[n], params=d)


def ok(t): return t[t.filled & (t.why != "END")]


def t_block(t, width):
    """t-value of the mean net R when whole blocks of time are the independent units."""
    k = ok(t)["t"].to_numpy() // width; r = ok(t).net.to_numpy()
    u, inv = np.unique(k, return_inverse=True)
    e = np.bincount(inv, r) - r.mean() * np.bincount(inv)
    return r.mean() / (np.sqrt((e ** 2).sum() * len(u) / (len(u) - 1)) / len(r))


def boot_diff(a, b, width, col="net", n=4000):
    a, b = ok(a), ok(b)
    u = np.unique(np.concatenate([a.t // width, b.t // width])); k = len(u)
    f = lambda t: (np.bincount(np.searchsorted(u, t.t // width), t[col], k), np.bincount(np.searchsorted(u, t.t // width), minlength=k))
    (sa, na), (sb, nb_) = f(a), f(b)
    w = np.random.default_rng(3).multinomial(k, np.full(k, 1 / k), n)
    d = (w @ sa) / np.maximum(w @ na, 1) - (w @ sb) / np.maximum(w @ nb_, 1)
    return f"{a[col].mean() - b[col].mean():+.3f} [{np.percentile(d, 5):+.3f},{np.percentile(d, 95):+.3f}] better in {100 * (d > 0).mean():.0f}%"


def weekly(t):
    t = ok(t); w0, w1 = lab.START // lab.WEEK, 1735689600000 // lab.WEEK
    W = np.bincount((t.xt.to_numpy() // lab.WEEK - w0).astype(int), t.net, w1 - w0 + 1)
    c = np.concatenate([[0], np.cumsum(W)]); under = c < np.maximum.accumulate(c); run = best = 0
    for x in under:
        run = run + 1 if x else 0; best = max(best, run)
    return W.mean() / W.std() * np.sqrt(52), (np.maximum.accumulate(c) - c).max(), best


def hold_benchmark():
    """Equal money in every listed coin, rebalanced weekly: what simply holding did."""
    R = {}
    for s in lab.MAJORS:
        b = lab.bars(s, "4h"); k = b["t"] >= lab.START
        p = pd.Series(b["c"][k], index=b["t"][k] // lab.WEEK).groupby(level=0).last(); R[s] = p.pct_change()
    m = pd.DataFrame(R).mean(axis=1).dropna(); eq = (1 + m).cumprod()
    return m.mean() / m.std() * np.sqrt(52), 100 * (1 - eq / eq.cummax()).max()


def candidate(t):
    """Everything asked for in the hand-over, from the registry's own summary plus the bench's extras."""
    s, e = lab.summary(t), X.extras(t)
    o = ok(t); L = o[o.dir == 1]
    fund = lambda rate: (L.hold_h / 24 * rate / L.riskpct).mean()
    btc = o[o.sym == "BTCUSDT"]
    print(f"      n={s['n']} per_year={s['per_year']} win={s['win']:.1f} gross={s['gross']:+.3f} net={s['net']:+.3f} [{s['lo']:+.3f},{s['hi']:+.3f}] t={s['t']:.1f} pf={s['pf']:.2f} coins+={s['coins_pos']}/{s['coins']} by_year={s['by_year']}")
    print(f"      halves {e['h1']:+.3f} / {e['h2']:+.3f}  long {e['long']:+.3f} short {e['short']:+.3f}  R per year and coin {e['R_yr']:.1f}  worst fall per coin (median) {e['dd_coin']:.1f}R (worst coin {e['dd_worst']:.1f}R), all ten together {e['dd_pool']:.0f}R  "
          f"longest losing run {e['streak']:.0f}  stop {e['stop_pct']:.2f}% of price  median hold {o.hold_h.median():.0f}h mean {o.hold_h.mean():.0f}h")
    print(f"      reached 1R {100 * (o.mfe >= 1).mean():.0f}%  3R {100 * (o.mfe >= 3).mean():.0f}% | funding paid by longs, in R per long trade: {fund(.0003):.3f} at 0.01%/8h, {fund(.0009):.3f} at 0.03%/8h"
          f" | BTC only: n={len(btc)} win={100 * (btc.net > 0).mean():.0f}% net={btc.net.mean():+.3f} stop {100 * btc.riskpct.median():.1f}%")


if __name__ == "__main__":
    sh, dd = hold_benchmark()
    print(f"holding all ten coins, 2020-2024: Sharpe {sh:.2f}, deepest fall {dd:.0f}%")
    book = {}
    for tf in ("1h", "15m", "5m"):
        R = {k: X.run(tf, k, PLANS) for k in ("trend", "random", "v1")}
        book[tf] = R["trend"][MAX]
        print(f"\n================ {tf}")
        for k in R:
            register_missing(tf, k, R[k])
        for n in (MAX, MARKS):
            print(f"   CANDIDATE {tf} {n}"); candidate(R["trend"][n])
        for k in R:
            for n, t in R[k].items():
                o = ok(t); s, d, uw = weekly(t); r = np.sort(o.net.to_numpy())[::-1]
                print(f"{k:6s} {n:50s} n={len(o):5d} win={100 * (o.net > 0).mean():4.1f} net={o.net.mean():+.3f} t_wk={t_block(t, lab.WEEK):5.1f} t_8wk={t_block(t, BLOCK):5.1f} "
                      f"Sharpe={s:5.2f} (long {weekly(t[t.dir == 1])[0]:5.2f} short {weekly(t[t.dir == -1])[0]:5.2f}) all-coin fall={d:5.0f}R under water {uw:3d} wk"
                      f" | winners capped at 10R {np.minimum(r, 10).mean():+.3f} without best 1% {r[int(len(r) * .01):].mean():+.3f}")
        t = R["trend"]
        for a in (MAX, MARKS):
            for b in list(PLANS)[2:]:
                print(f"   trend: {a[:5]} minus {b:38s} {boot_diff(t[a], t[b], BLOCK)}")
        print(f"   trend: MARKS minus MAX {boot_diff(t[MARKS], t[MAX], BLOCK)}")
        for a in (MAX, MARKS):
            print(f"   {a[:5]}: trend minus random {boot_diff(t[a], R['random'][a], BLOCK)} | v1 minus random {boot_diff(R['v1'][a], R['random'][a], BLOCK)} | trend minus v1 {boot_diff(t[a], R['v1'][a], BLOCK)}")
            for d, nm in ((1, "long"), (-1, "short")):
                f = lambda z: z[z.dir == d]
                print(f"         {nm:5s} trend minus random {boot_diff(f(t[a]), f(R['random'][a]), BLOCK)}")
    W = pd.DataFrame({k: ok(t).groupby(ok(t).xt // (4 * lab.WEEK)).net.sum() for k, t in book.items()}).fillna(0)
    print("\nMAX plan, 4-weekly result, correlation between the three charts:"); print(W.corr().round(2).to_string())
